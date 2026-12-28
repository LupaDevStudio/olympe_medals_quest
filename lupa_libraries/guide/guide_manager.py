"""
Module to find the widgets to use at each step of the guides.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager
from kivy.uix.widget import Widget

### Local imports ###

from lupa_libraries.custom_widgets.olympe_popups import (
    OlympePlanificationPopup
)
from lupa_libraries.custom_widgets.pressed_buttons import (
    PressedDropDown
)
from lupa_libraries.guide.guide_overlay import (
    Box,
    GuideOverlay
)
from tools.constants import (
    SHARED_DATA,
    TEXT,
    USER_DATA
)
from tools.guides import (
    MENU_GUIDES,
    PLANNING_GUIDES,
    STATE_GUIDES,
    get_current_guide,
    get_guided_activity,
    get_guided_athlete,
    is_planning_ready
)
from tools.navigation import get_navigation_menus

#################
### Constants ###
#################

# Character explaining each guide, Hector by default
GUIDE_CHARACTERS = {"talk": "olympe", "sport": "narcisse", "templates": "simon",
                    "sports_complex": "ariane", "objectives": "olympe", "sponsors": "narcisse"}
SCREENS_WITH_GUIDES = [
    "game", "planification", "schedule", "team", "recruit", "sports_menu", "sports_complex",
    "competition_inscriptions", "objectives", "sponsors"]

# Explanations about the rooms, with the card to show
EXPLANATIONS_ROOMS = {
    "sports_complex_room": "conference_room",
    "sports_complex_extension": "sports_complex"
}
# Minimum duration in seconds of an explanation, which must not be closed by a double touch
EXPLANATION_DURATION = 0.6

#################
### Functions ###
#################


def get_box(widget: Widget) -> Box | None:
    """
    Get the visible part of a widget in the window, None if it is hidden.
    """
    if widget.get_parent_window() is None or widget.opacity == 0:
        return None
    left, bottom = widget.to_window(widget.x, widget.y)
    right, top = widget.to_window(widget.right, widget.top)
    left, bottom = max(left, 0), max(bottom, 0)
    right, top = min(right, Window.width), min(top, Window.height)
    return (left, bottom, right, top) if right > left and top > bottom else None


def find_child(container: Widget | None, index: int) -> list[Widget]:
    """
    Get an element of a row of buttons, whose children are in the opposite order.
    """
    children = container.children[::-1] if container is not None else []
    return children[index:index + 1]

#############
### Class ###
#############


class GuideManager:
    """
    Class to display the current guide, and to block everything else.

    Nothing is blocked if the widgets to use are not found, to never prevent the user from playing.
    """

    def __init__(self) -> None:
        self.overlay = GuideOverlay()
        self.guide_id: str | None = None
        self.GAME = None
        self.last_scrolled_widget: Widget | None = None
        # Explanation closed by touching the screen anywhere, contrary to the other steps
        self.is_explanation = False
        self.explanation_start = 0
        self.explained_messages = set()
        self.message_id = ""
        # Name of the activity to choose, empty if the user is free
        self.activity_name = ""

    def start(self) -> None:
        Window.bind(on_touch_down=self.filter_touch)
        Clock.schedule_interval(self.update, 1 / 20)

    def filter_touch(self, _window, touch) -> bool:
        """
        Block the touches outside the widgets to use.
        """
        # The screen may have changed since the last update
        self.update()
        # A second touch must not reach the screen below a popup being closed
        top_widget = Window.children[0] if Window.children else None
        if self.guide_id is not None and not getattr(top_widget, "_is_open", True):
            return True
        if self.overlay.is_displayed and self.is_explanation:
            if Clock.get_time() - self.explanation_start >= EXPLANATION_DURATION:
                self.explained_messages.add(self.message_id)
                self.update()
            return True
        return self.overlay.is_displayed and not self.overlay.is_allowed(x=touch.x, y=touch.y)

    def update(self, *_) -> None:
        was_explanation, self.is_explanation = self.is_explanation, False
        previous_message_id = self.message_id
        widgets, message_id = self.get_step()
        self.message_id = message_id
        if self.is_explanation and not (was_explanation and message_id == previous_message_id):
            self.explanation_start = Clock.get_time()
        holes = [box for box in map(get_box, widgets) if box is not None]
        if holes == []:
            self.overlay.hide()
            return
        character_id = GUIDE_CHARACTERS.get(self.guide_id, "hector")
        self.overlay.show(
            holes=holes, message=TEXT.guides[message_id].replace("@", self.activity_name),
            character_id=character_id,
            font_ratio=self.screen.font_ratio,
            help_text=TEXT.general["touch_to_continue"] if self.is_explanation else "")

    ### State ###

    def update_guide(self) -> None:
        """
        Find the current guide, and save the previous one if it is finished.
        """
        GAME = SHARED_DATA.GAME
        previous_guide_id = self.guide_id if GAME is self.GAME else None
        if GAME is not self.GAME:
            self.explained_messages = set()
        self.GAME = GAME
        self.guide_id = get_current_guide(
            GAME=GAME, finished_guides=self.finished_guides) if GAME is not None else None
        if previous_guide_id in STATE_GUIDES and previous_guide_id != self.guide_id:
            self.finish_guide(guide_id=previous_guide_id)

    @property
    def finished_guides(self) -> list[str]:
        return USER_DATA.tutorial.setdefault("guides", [])

    def finish_guide(self, guide_id: str) -> None:
        if guide_id not in self.finished_guides:
            self.finished_guides.append(guide_id)
            USER_DATA.save_changes()
        self.guide_id = None

    ### Steps ###

    def get_step(self) -> tuple[list[Widget], str]:
        """
        Get the widgets to use now, and the id of the message to display.
        """
        # The last popup is always the first child of the window
        top_widget = Window.children[0] if Window.children else None
        manager = next(
            (widget for widget in Window.children if isinstance(widget, ScreenManager)), None)
        if manager is None or manager.current not in SCREENS_WITH_GUIDES:
            return [], ""
        self.screen = manager.current_screen
        self.update_guide()
        if self.guide_id is None:
            return [], ""

        if isinstance(top_widget, PressedDropDown):
            return self.get_step_dropdown(top_widget)
        if isinstance(top_widget, OlympePlanificationPopup) and top_widget._is_open:
            return self.get_step_popup(top_widget)
        if top_widget is not manager:
            if self.guide_id == "templates" and manager.current == "planification":
                # The popup of the templates has just been opened
                self.finish_guide(guide_id=self.guide_id)
            # The other popups have to be read
            return [], ""
        if manager.current == "game":
            return self.get_step_game()
        if self.guide_id == "sponsors":
            return self.get_step_sponsors(screen_name=manager.current)
        if self.guide_id in PLANNING_GUIDES:
            return self.get_step_planning(screen_name=manager.current)
        if self.guide_id in MENU_GUIDES:
            return self.get_step_menu(screen_name=manager.current)
        if self.guide_id == "sport" and manager.current == "sports_menu":
            return [self.screen.ids.scrollview_layout], "sport_choice"
        if self.guide_id == "inscription" and manager.current == "competition_inscriptions":
            return self.get_step_inscription()
        return [], ""

    def get_step_sponsors(self, screen_name: str) -> tuple[list[Widget], str]:
        """
        Show the offers of the sponsors, from the screen where their room has been bought.
        """
        if screen_name == "sponsors":
            for message_id, card in (
                    ("sponsors_offer", next(iter(self.screen.offer_cards), None)),
                    ("sponsors_number", self.screen.offers_card)):
                if card is not None and self.must_explain(message_id):
                    self.scroll_to(card)
                    return [card], message_id
            self.finish_guide(guide_id=self.guide_id)
            return [], ""
        if screen_name == "objectives":
            return self.find_tab(tab="sponsors"), "sponsors_tab"
        return self.find_menu(menu="objectives"), "sponsors_menu"

    def get_step_game(self) -> tuple[list[Widget], str]:
        if self.guide_id == "sponsors":
            return self.get_step_sponsors(screen_name="game")
        menu = MENU_GUIDES.get(self.guide_id, {}).get("menu")
        if menu is not None:
            return self.find_menu(menu=menu), f"{self.guide_id}_menu"
        return [self.screen.ids.main_button], f"{self.guide_id}_begin"

    def find_menu(self, menu: str) -> list[Widget]:
        index = list(get_navigation_menus(GAME=self.GAME)).index(menu)
        return find_child(self.screen.navigation_bar, index=index)

    def find_tab(self, tab: str) -> list[Widget]:
        if self.screen.tabs is None:
            return []
        list_tabs = [option_id for option_id, _ in self.screen.tabs.options]
        return find_child(self.screen.tabs, index=list_tabs.index(tab)) \
            if tab in list_tabs else []

    def scroll_to(self, card: Widget) -> None:
        """
        Make a card visible, only once to let the user scroll.
        """
        ids = self.screen.ids
        # A short list is already entirely visible
        if card is not self.last_scrolled_widget and \
                ids.scrollview_layout.height > ids.scrollview.height:
            self.last_scrolled_widget = card
            ids.scrollview.scroll_to(card, animate=False)

    def find_room(self, card_id: str) -> list[Widget]:
        """
        Get the card of a room and make it visible. The cards are progressively created.
        """
        card = self.screen.room_cards.get(card_id)
        if card is None:
            return []
        self.scroll_to(card)
        return [card]

    def must_explain(self, message_id: str) -> bool:
        """
        Check whether an explanation has to be displayed, until the user touches the screen.
        """
        self.is_explanation = message_id not in self.explained_messages
        return self.is_explanation

    def get_step_menu(self, screen_name: str) -> tuple[list[Widget], str]:
        guide = MENU_GUIDES[self.guide_id]
        if self.guide_id == "templates" and screen_name == "planification":
            return [self.screen.ids.templates_button], "templates_button"
        if screen_name == guide.get("tab", guide.get("menu")):
            if self.guide_id == "objectives":
                if self.must_explain("objectives_missions"):
                    # The first widget added is at the end
                    return self.screen.ids.scrollview_layout.children[-1:], "objectives_missions"
                if self.must_explain("objectives_rewards"):
                    return self.find_menu(menu="objectives"), "objectives_rewards"
            if self.guide_id == "sports_complex":
                for message_id, card_id in EXPLANATIONS_ROOMS.items():
                    if self.must_explain(message_id):
                        return self.find_room(card_id=card_id), message_id
            self.finish_guide(guide_id=self.guide_id)
        elif screen_name == guide.get("menu") and self.screen.tabs is not None:
            tab = self.find_tab(tab=guide["tab"])
            if tab != []:
                return tab, f"{self.guide_id}_tab"
        return [], ""

    def get_step_planning(self, screen_name: str) -> tuple[list[Widget], str]:
        athlete = get_guided_athlete(GAME=self.GAME)
        is_ready = is_planning_ready(guide_id=self.guide_id, athlete=athlete)
        ids = self.screen.ids
        if screen_name == "planification":
            _, card = self.screen.folded_dict.get(athlete.id, (False, None))
            # Show the planning already filled, or the money after the salary
            if self.guide_id == "training" and card is not None and \
                    self.must_explain("training_planning"):
                return [card], "training_planning"
            if self.guide_id == "job" and is_ready and self.must_explain("job_budget"):
                return [ids.money_frame], "job_budget"
            if is_ready:
                return [ids.validate_button], f"{self.guide_id}_end"
            if card is None:
                return [], ""
            # The button is hidden if the card is folded
            return [card if card.is_folded else
                    card.complete_planification_card.ids.planning_button], "schedule"
        if screen_name == "schedule":
            if is_ready:
                return [ids.validate_button], "schedule_validate"
            position = PLANNING_GUIDES[self.guide_id]["position"] or 0
            return [ids[("first", "second", "third")[position] + "_activity_button"]], \
                f"{self.guide_id}_month"
        return [], ""

    def get_step_popup(self, popup: OlympePlanificationPopup) -> tuple[list[Widget], str]:
        """
        Choose the category of the activity, then the activity and its duration.
        """
        guide = PLANNING_GUIDES.get(self.guide_id)
        if guide is None or guide["category"] not in popup.code_values_category:
            return [], ""
        if popup.code_default_category != guide["category"]:
            return [popup.ids.category_spinner], f"{self.guide_id}_category"
        self.activity_name = self.get_activity_name(popup=popup)
        if self.activity_name not in ("", popup.get_group()["name"]):
            return [popup.ids.activity_spinner], "skills_activity"
        if guide["position"] is None:
            return [popup.ids.confirm_all_button], f"{self.guide_id}_confirm"
        return [
            popup.ids.activity_spinner, popup.ids.confirm_button
        ], f"{self.guide_id}_confirm"

    def get_activity_name(self, popup: OlympePlanificationPopup) -> str:
        """
        Get the name of the exact activity to choose, empty if the user is free.
        """
        guided_activity = get_guided_activity(guide_id=self.guide_id, athlete=popup.athlete)
        return next(
            (group["name"] for group in popup.activity_groups
             if guided_activity in [option[0] for option in group["options"]]), "")

    def get_step_dropdown(self, dropdown: PressedDropDown) -> tuple[list[Widget], str]:
        guide = PLANNING_GUIDES.get(self.guide_id)
        popup = next(
            (widget for widget in Window.children
             if isinstance(widget, OlympePlanificationPopup)), None)
        if guide is None or guide["category"] is None or popup is None:
            return [], ""
        # The ids only contain weak references
        category_spinner = popup.ids.category_spinner.__self__
        if dropdown.attach_to is category_spinner:
            name = TEXT.activity_categories[guide["category"]]["name"]
            return [
                option for option in dropdown.container.children if option.text == name
            ], f"{self.guide_id}_category"
        self.activity_name = self.get_activity_name(popup=popup)
        if self.activity_name != "":
            return [
                option for option in dropdown.container.children
                if option.text == self.activity_name
            ], "skills_activity"
        return [dropdown], f"{self.guide_id}_confirm"

    def get_step_inscription(self) -> tuple[list[Widget], str]:
        sport_id = self.GAME.first_sport
        if self.GAME.get_number_athletes_selected_for_sport(sport_id=sport_id) > 0:
            return [self.screen.ids.validate_button], "inscription_validate"
        for _, card in self.screen.athlete_folded_dict.values():
            if card is None or "select_button" not in card.ids or card.disable_button:
                continue
            button = card.ids.select_button
            # The button can be below the visible part of the list
            if button is not self.last_scrolled_widget:
                self.last_scrolled_widget = button
                self.screen.ids.scrollview.scroll_to(button, animate=False)
            return [button], "inscription_athlete"
        return [], ""
