"""
Module to create the tree of sports.
"""

###############
### Imports ###
###############

# Kivy imports #

from kivy.graphics import (
    Color,
    Line,
    Rectangle
)
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ColorProperty,
    BooleanProperty,
    ObjectProperty
)

# Local imports #

from tools.path import (
    PATH_TITLE_FONT,
    PATH_SPORTS_ICONS
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    BUTTON_LINE_WIDTH
)
from tools.data_structures import (
    PRICE_FIGHT_SELECTION,
    SPORTS,
    START_LOBBYING,
    Sport,
    clamp
)
from tools.constants import (
    TEXT,
    SHARED_DATA,
    USER_DATA
)
from tools.olympe import (
    format_money,
    get_rewards_text,
    unlock_official_sport
)
from .custom_progress_bar import CustomProgressBar
from .custom_scrollview import ExactScrollEffect
from .olympe_panels import AutoLabel
from .pictogram import Pictogram
from .pressed_buttons import (
    IconPressedButton,
    PressedButton
)

#################
### Constants ###
#################

X_SPACING_SPORT_CARDS = 25
Y_SPACING_SPORT_CARDS = 30
X_SIZE_SPORT_CARD = 200
Y_SIZE_SPORT_CARD = 120
PICTOGRAM_HEIGHT = 200
# Height of the colors of the skills, compared to the card
SKILLS_HEIGHT_HINT = 0.12
# The user begins in the middle, and never reaches the ends
NUMBER_LOOPS = 41

#################
### Functions ###
#################


def compute_sport_card_position(sport_class_id: int, sport_id_in_class: int, font_ratio: float):
    x = sport_class_id * (X_SIZE_SPORT_CARD + X_SPACING_SPORT_CARDS) / \
        2 + sport_id_in_class * (X_SIZE_SPORT_CARD +
                                 X_SPACING_SPORT_CARDS) + X_SPACING_SPORT_CARDS
    y = sport_class_id * (Y_SPACING_SPORT_CARDS +
                          Y_SIZE_SPORT_CARD) + Y_SPACING_SPORT_CARDS
    return x * font_ratio, y * font_ratio


def get_sports_by_level() -> list[list[str]]:
    """
    Get the sports of each level of the tree, in the order in which they are displayed.
    """
    levels = [[], [], []]
    for sport_id, sport in SPORTS.items():
        levels[sport.category - 1].append(sport_id)
    return levels


def get_sport_state(sport_id):
    if sport_id not in SHARED_DATA.GAME.sports_unlocking_progress:
        unlocking_progress = 0
    else:
        unlocking_progress = SHARED_DATA.GAME.sports_unlocking_progress[sport_id]
    if unlocking_progress == 1:
        return "unlocked"
    elif unlocking_progress > 0:
        return "in_research"
    else:
        return "locked" if SHARED_DATA.GAME.is_sport_available(sport_id=sport_id) else "unknown"

###############
### Classes ###
###############


class SportCardPart:
    """
    Part of a sport card, whose properties come from the card.
    """

    card = ObjectProperty()


class SportIcon(SportCardPart, Image):
    pass


class SportInfoButton(SportCardPart, IconPressedButton):
    pass


class SportUnlockButton(SportCardPart, PressedButton):
    pass


class SportStateLabel(SportCardPart, Label):
    pass


class SportProgressBar(SportCardPart, CustomProgressBar):
    pass


class SportTimeLabel(SportCardPart, Label):
    pass


# Widgets displayed for each state of a sport
PARTS_STATES = {
    "locked": [SportIcon, SportInfoButton, SportUnlockButton],
    "unlocked": [SportIcon, SportInfoButton, SportStateLabel],
    "in_research": [SportIcon, SportInfoButton, SportStateLabel, SportProgressBar, SportTimeLabel]
}


class SportCard(RelativeLayout):
    """
    Sport card for the sport tree.
    """

    sport_id: str
    state = StringProperty()
    sport_skills: list
    # The name of the most advanced sports is hidden
    is_known = BooleanProperty(False)
    sport_icon_source = StringProperty()
    research_progress = NumericProperty()
    unlock_sport_mode = BooleanProperty(True)
    # The official sports need a room, whose name is given in the information
    can_be_unlocked = BooleanProperty(True)

    # Text
    unlock_button_text = StringProperty()
    sport_name_text = StringProperty()
    unlocked_text = StringProperty()
    unlocking_text = StringProperty()
    # Time before the end of the negotiation
    time_left_text = StringProperty()

    # Font
    font_size = FONTS_SIZES.button
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)
    font_ratio = NumericProperty(1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)

    def __init__(
            self,
            sport_id: str,
            sport_skills: list[str],
            **kwargs):
        super().__init__(**kwargs)

        # Store the parameters
        self.sport_id = sport_id
        self.sport_skills = sport_skills
        self.parts: list[Widget] = []
        self.draw_skills()

        # The official sports do not need any negotiation
        self.unlock_button_text = TEXT.general["unlock"] if SPORTS[sport_id].category == 3 \
            else TEXT.sports_menu["negotiate"]
        self.unlocked_text = TEXT.general["unlocked"]
        self.unlocking_text = TEXT.general["unlocking"]
        self.sport_icon_source = PATH_SPORTS_ICONS + sport_id + ".png"

        self.update_display()

    def draw_skills(self) -> None:
        """
        Draw the colors of the skills at the bottom of the card.
        """
        width = self.width / len(self.sport_skills)
        height = self.height * SKILLS_HEIGHT_HINT
        with self.canvas:
            for index, skill in enumerate(self.sport_skills):
                Color(rgba=COLORS.stats[skill])
                Rectangle(pos=(index * width, 0), size=(width, height))
                Color(rgba=COLORS.dark_blue)
                Line(
                    rectangle=(index * width, 0, width, height),
                    width=self.line_width * self.font_ratio)

    def get_current_screen(self):
        screen_manager = self.get_root_window().children[0]
        return screen_manager.get_screen(screen_manager.current)

    def start_researching(self):
        GAME = SHARED_DATA.GAME

        # The official sports do not need any lobbying
        if SPORTS[self.sport_id].category == 3:
            unlock_official_sport(GAME=GAME, sport_id=self.sport_id)
            self.refresh_screen()
            return

        # Check if a sport is already in research
        current_sport_id = GAME.get_current_unlocking_sport()
        if current_sport_id is not None:
            progress = GAME.sports_unlocking_progress[current_sport_id]
            self.get_current_screen().create_yes_no_popup(
                title=TEXT.sports_menu["cancel_research_title"],
                text=TEXT.sports_menu["cancel_research_text"].replace(
                    "@", TEXT.sports[self.sport_id]["the_name"]).replace(
                    "[SPORT]", TEXT.sports[current_sport_id]["name"]).replace(
                    "[PROGRESS]", str(int(100 * progress))),
                confirm_function=self.research
            )
        else:
            self.research()

    def research(self):
        # Reset the progress of the current research
        sport_in_research = SHARED_DATA.GAME.get_current_unlocking_sport()
        # Delete the progress in the current sport
        if sport_in_research is not None:
            del SHARED_DATA.GAME.sports_unlocking_progress[sport_in_research]
        SHARED_DATA.GAME.sports_unlocking_progress[self.sport_id] = START_LOBBYING
        self.refresh_screen()
        USER_DATA.save_changes()

    def refresh_screen(self) -> None:
        """
        Update the cards, and the number of things to do in the navigation bar.
        """
        self.parent.update_all_sports_cards()
        self.get_current_screen().update_navigation()

    def update_display(self):
        self.update_state()
        self.update_research_progress()
        self.sport_name_text = TEXT.sports[self.sport_id]["name"] if self.is_known else "???"
        self.update_parts()

    def update_research_progress(self):
        if self.sport_id in SHARED_DATA.GAME.sports_unlocking_progress:
            self.research_progress = SHARED_DATA.GAME.sports_unlocking_progress[self.sport_id]
        else:
            self.research_progress = 0

        if self.state == "in_research":
            time_left = SHARED_DATA.GAME.get_lobbying_time(sport_id=self.sport_id)
            self.time_left_text = TEXT.sports_menu[
                "time_left_one" if time_left == 1 else "time_left"].replace(
                "[TIME]", str(time_left))

    def update_state(self):
        self.state = get_sport_state(self.sport_id)
        self.can_be_unlocked = SPORTS[self.sport_id].category != 3 or \
            SHARED_DATA.GAME.can_unlock_official_sports()
        self.is_known = self.state == "unlocked" or \
            (self.state != "unknown" and self.unlock_sport_mode)

    def update_parts(self) -> None:
        """
        Replace the widgets if the state of the sport has changed.
        """
        list_classes = PARTS_STATES[self.state] if self.is_known else []
        if [type(part) for part in self.parts] == list_classes:
            return
        for part in self.parts:
            self.remove_widget(part)
        self.parts = [part_class(card=self) for part_class in list_classes]
        for part in self.parts:
            self.add_widget(part)

    def open_info(self):
        sport: Sport = SPORTS[self.sport_id]
        list_stats = [TEXT.stats[stat] for stat in sport.stats]
        list_lines = [
            TEXT.sports[self.sport_id]["description"],
            TEXT.sports_menu["stats"].replace("[STATS]", ", ".join(list_stats))
        ]

        if sport.requirements != []:
            list_requirements = [
                TEXT.sports[sport_id]["name"] for sport_id in sport.requirements]
            list_lines.append(TEXT.sports_menu["requirements"].replace(
                "[SPORTS]", ", ".join(list_requirements)))

        if self.state == "locked" and not self.can_be_unlocked:
            list_lines.append(TEXT.sports_menu["official_locked"])

        price = PRICE_FIGHT_SELECTION[sport.category]
        if price > 0:
            list_lines.append(TEXT.sports_menu["price_inscription"].replace(
                "[PRICE]", format_money(price)))
        list_lines.append(get_rewards_text(category_sport=sport.category))

        if self.state == "in_research":
            list_lines.append(TEXT.sports_menu["progress"].replace(
                "[PROGRESS]", str(int(self.research_progress * 100))))
        # The user knows the duration before choosing a sport
        if self.state in ("locked", "in_research") and sport.category != 3:
            list_lines.append(TEXT.sports_menu[
                "time_left_help" if self.state == "in_research" else "time_needed"].replace(
                "[TIME]", str(SHARED_DATA.GAME.get_lobbying_time(sport_id=self.sport_id))))

        self.get_current_screen().create_content_popup(
            title=TEXT.sports[self.sport_id]["name"],
            list_widgets=[
                Pictogram(
                    sport_id=self.sport_id,
                    size_hint=(1, None),
                    height=PICTOGRAM_HEIGHT * self.font_ratio,
                    font_ratio=self.font_ratio),
                AutoLabel(text="\n\n".join(list_lines), font_ratio=self.font_ratio)],
            popup_height=0.75,
            confirm_button_text=TEXT.popup["close"])


class SportCardLink(Widget):
    font_ratio = NumericProperty(1)
    mode = StringProperty("right")


class SportsScrollView(ScrollView):
    """
    Class to scroll over the tree of sports in both directions.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("effect_cls", ExactScrollEffect)
        super().__init__(**kwargs)

    def reset_scrollview(self):
        self.clear_widgets()


class SportsTreeContent(Widget):
    """
    Tree of the sports, which forms a loop.

    There is only one card per sport: the cards leaving one side of the screen come back on the
    other side. The widget is therefore much wider than the tree.
    """

    font_ratio = NumericProperty(1)
    unlock_sport_mode = BooleanProperty(True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.sport_cards_dict: dict[str, SportCard] = {}
        # Cards with their links, and their position in the first loop
        self.columns: list[dict] = []
        self.loop_width = 1.

    def build_tree(self) -> None:
        """
        Create the cards of all the sports, and their links with the sports of the next level.
        """
        self.clear_widgets()
        self.sport_cards_dict = {}
        self.columns = []
        step = (X_SIZE_SPORT_CARD + X_SPACING_SPORT_CARDS) * self.font_ratio
        card_size = (X_SIZE_SPORT_CARD * self.font_ratio, Y_SIZE_SPORT_CARD * self.font_ratio)

        levels = get_sports_by_level()
        self.loop_width = step * len(levels[0])
        for level, list_sports in enumerate(levels):
            for index, sport_id in enumerate(list_sports):
                x, y = compute_sport_card_position(
                    sport_class_id=level, sport_id_in_class=index, font_ratio=self.font_ratio)
                card = SportCard(
                    sport_skills=SPORTS[sport_id].stats,
                    pos=(x, y),
                    size=card_size,
                    font_ratio=self.font_ratio,
                    sport_id=sport_id,
                    unlock_sport_mode=self.unlock_sport_mode)
                self.sport_cards_dict[sport_id] = card
                widgets = [card]
                if level < len(levels) - 1:
                    widgets += [
                        SportCardLink(
                            font_ratio=self.font_ratio,
                            mode=mode,
                            pos=(link_x, y + card_size[1]),
                            size=(step / 2, Y_SPACING_SPORT_CARDS * self.font_ratio))
                        for mode, link_x in (
                            ("right", card.center_x), ("left", card.center_x - step / 2))]
                self.columns.append({
                    "loop": 0,
                    "center_x": card.center_x,
                    "widgets": [(widget, widget.x) for widget in widgets]})
                for widget in widgets:
                    self.add_widget(widget)

        _, height = compute_sport_card_position(
            sport_class_id=len(levels), sport_id_in_class=0, font_ratio=self.font_ratio)
        self.size = (NUMBER_LOOPS * self.loop_width, height)

    def on_parent(self, _, scrollview: ScrollView | None) -> None:
        if scrollview is not None:
            scrollview.bind(scroll_x=self.update_loop, width=self.update_loop)

    def update_loop(self, *_) -> None:
        """
        Put each card in the loop which is the closest to the middle of the screen.
        """
        if self.parent is None:
            return
        middle = self.parent.scroll_x * (self.width - self.parent.width) + self.parent.width / 2
        for column in self.columns:
            loop = round((middle - column["center_x"]) / self.loop_width)
            if loop != column["loop"]:
                column["loop"] = loop
                for widget, x in column["widgets"]:
                    widget.x = x + loop * self.loop_width

    def show_sport(self, sport_id: str) -> None:
        """
        Scroll to put a sport in the middle of the screen.
        """
        if self.parent is None or sport_id not in self.sport_cards_dict:
            return
        card = self.sport_cards_dict[sport_id]
        column = next(
            column for column in self.columns if column["widgets"][0][0] is card)
        x = column["center_x"] + NUMBER_LOOPS // 2 * self.loop_width
        self.parent.scroll_x = (x - self.parent.width / 2) / (self.width - self.parent.width)
        hidden_height = self.height - self.parent.height
        if hidden_height > 0:
            self.parent.scroll_y = clamp(
                (card.center_y - self.parent.height / 2) / hidden_height)
        self.update_loop()

    def update_all_sports_cards(self):
        for card in self.sport_cards_dict.values():
            card.update_display()
