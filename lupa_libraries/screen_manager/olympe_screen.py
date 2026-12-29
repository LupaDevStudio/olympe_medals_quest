"""
Module to create an improved Kivy screen for Lemon Energy application.
"""

###############
### Imports ###
###############

### Python imports ###

from collections.abc import Callable
from functools import partial

### Kivy imports ###

from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ObjectProperty
)

### Local imports ###

from lupa_libraries.screen_manager import (
    ImprovedScreen
)
from lupa_libraries.custom_widgets import (
    NavigationBar,
    OlympeContentPopup,
    OlympeMessagePopup,
    OlympeYesNoPopup,
    OlympeSpinnerPopup,
    SegmentedControl
)
from tools.constants import (
    SCREEN_MONEY_RIGHT,
    SCREEN_SPEND_MONEY_RIGHT,
    SCREEN_TITLE_YEAR,
    SCREEN_TITLE_ICON,
    SCREEN_BACK_ARROW,
    SCREEN_CUSTOM_TITLE,
    TEXT,
    USER_DATA,
    SHARED_DATA
)
from tools.graphics import (
    BUTTON_HEIGHT,
    FONTS_SIZES,
    HEADER_HEIGHT,
    MARGIN,
    MAX_POPUP_HEIGHT,
    NAVIGATION_BAR_HEIGHT,
    SCROLLVIEW_WIDTH,
    TABS_HEIGHT,
    TOP_BAR_HEIGHT
)
from tools.path import (
    PATH_ICONS,
    PATH_TEXT_FONT
)
from tools.data_structures import (
    Game
)
from tools.memory import (
    TIME_BEFORE_CHECK,
    delete_old_objects
)
from tools.navigation import (
    NAVIGATION_ICONS,
    get_character_name,
    get_navigation_menus,
    get_tab_badges,
    get_waiting_character,
    is_menu_unlocked
)
from tools.olympe import add_immediate_notifications

#################
### Constants ###
#################

# Widgets of the long lists created before the screen is displayed
NUMBER_FIRST_WIDGETS = 3

#############
### Class ###
#############


class OlympeScreen(ImprovedScreen):
    """
    Improved screen class for Olympe's Medals Quest.
    """

    # Configuration of the main widgets
    dict_type_screen: dict = {}
    title_screen = StringProperty()
    title_icon_source = StringProperty()
    money_amount = NumericProperty()

    # Item of the navigation bar selected on this screen, without any bar if it is empty
    navigation_id: str = ""
    # Other screens of the same part of the game, available with the tabs below the top bar
    list_tabs: list[str] = []
    navigation_bar = None
    tabs = None

    # Space available for the content, between the bars
    # Widgets of a long list which are still to create
    filling_event = None
    # Deletion of the widgets of the previous menus
    memory_event = None
    content_y = NumericProperty(0.025)
    content_height = NumericProperty(0.95 - TOP_BAR_HEIGHT)
    GAME = Game()

    def __init__(self, back_image_path=None, **kw):
        # Without any specific background, the one of the sports complex is used
        self.has_sports_complex_background = back_image_path is None
        if back_image_path is None:
            path_sports_complex = self.GAME.get_background_image()
            super().__init__(
                back_image_path=path_sports_complex,
                **kw)
        else:
            super().__init__(
                back_image_path=back_image_path,
                **kw)

        # Display the top bar
        if self.dict_type_screen != {}:

            top_bar = self.ids.top_bar

            # Display the title or not
            if SCREEN_TITLE_YEAR in self.dict_type_screen:
                self.title_screen = self.get_title_year()
            elif SCREEN_CUSTOM_TITLE in self.dict_type_screen:
                code = self.dict_type_screen[SCREEN_CUSTOM_TITLE]
                if code == "edition":
                    self.title_screen = TEXT.general["edition"].replace(
                        "@", str(self.GAME.current_edition))
                else:
                    self.title_screen = TEXT.general[code]
            else:
                top_bar.remove_widget(self.ids.title)

            # Display the title in shape of icon or not
            if SCREEN_TITLE_ICON in self.dict_type_screen:
                self.title_icon_source = PATH_ICONS + self.dict_type_screen[
                    SCREEN_TITLE_ICON] + ".png"
            else:
                top_bar.remove_widget(self.ids.title_icon)
                
            self.ids.back_arrow.effect = "back"

            # Display the back arrow or not
            if not SCREEN_BACK_ARROW in self.dict_type_screen:
                top_bar.remove_widget(self.ids.back_arrow)
            else:
                if self.dict_type_screen[SCREEN_BACK_ARROW] != "backwards":
                    self.ids.back_arrow.release_function = partial(
                        self.go_to_next_screen,
                        self.dict_type_screen[SCREEN_BACK_ARROW])
                else:
                    self.ids.back_arrow.release_function = self.go_backwards

            # Display the money frame or not
            if SCREEN_MONEY_RIGHT in self.dict_type_screen:
                self.money_amount = self.GAME.money
                self.ids.money_frame.spend_mode = False
                self.ids.money_frame.size_hint = (0.25, 0.65)
            elif SCREEN_SPEND_MONEY_RIGHT in self.dict_type_screen:
                self.money_amount = self.GAME.money
                self.ids.money_frame.spend_mode = True
                self.ids.money_frame.size_hint = (0.35, 0.65)
                self.ids.money_frame.spent_coins_count = self.spent_coins
                self.bind(spent_coins=self.update_money_frame)

                if SCREEN_CUSTOM_TITLE or SCREEN_TITLE_YEAR in self.dict_type_screen:
                    self.ids.title.pos_hint = {"center_x":0.375, "center_y":0.5}
                elif SCREEN_TITLE_ICON in self.dict_type_screen:
                    self.ids.title_icon.pos_hint = {"center_x":0.375, "center_y":0.5}
            else:
                top_bar.remove_widget(self.ids.money_frame)

        else:
            self.remove_widget(self.ids.top_bar)

        self.reload_language()

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        if self.name not in ["home", "settings", "save"]:
            self.set_game()
            if self.has_sports_complex_background:
                self.set_back_image_path(self.GAME.get_background_image())
        self.reload_language()
        if SCREEN_MONEY_RIGHT in self.dict_type_screen or SCREEN_SPEND_MONEY_RIGHT in self.dict_type_screen:
            self.money_amount = self.GAME.money

        self.update_navigation()

        # Fill vertical scrollview if it exists
        if "scrollview_layout_vertical" in self.ids:
            self.fill_scrollview_vertical()

        # Fill scrollview if it exists
        if "scrollview_layout" in self.ids:
            self.fill_scrollview()

    ### Navigation ###

    def update_navigation(self) -> None:
        """
        Display the navigation bar and the tabs with the menus already unlocked.
        """
        if self.navigation_id == "":
            return

        # Bar with the main parts of the game
        if self.navigation_bar is None:
            self.navigation_bar = NavigationBar(
                size_hint=(1, NAVIGATION_BAR_HEIGHT),
                pos_hint={"x": 0, "y": 0})
            self.add_widget(self.navigation_bar)
        self.navigation_bar.font_ratio = self.font_ratio
        self.navigation_bar.build([{
            "icon_source": PATH_ICONS + NAVIGATION_ICONS[screen_name] + ".png",
            "text": TEXT.navigation[screen_name],
            "is_selected": screen_name == self.navigation_id,
            "is_current_screen": screen_name == self.name,
            "badge": number_things,
            "release_function": partial(self.go_to_menu, screen_name)
        } for screen_name, number_things in get_navigation_menus(GAME=self.GAME).items()])

        # Tabs with the menus of this part
        list_tabs = [
            screen_name for screen_name in self.list_tabs
            if is_menu_unlocked(GAME=self.GAME, screen_name=screen_name)]
        has_tabs = len(list_tabs) > 1
        if self.tabs is not None:
            self.remove_widget(self.tabs)
            self.tabs = None
        if has_tabs:
            badges = get_tab_badges(GAME=self.GAME)
            options = []
            for screen_name in list_tabs:
                number = badges.get(screen_name, 0)
                options.append((
                    screen_name, TEXT.game[screen_name] + (f" ({number})" if number > 0 else "")))
            self.tabs = SegmentedControl(
                size_hint=(SCROLLVIEW_WIDTH, TABS_HEIGHT * 0.8),
                pos_hint={"center_x": 0.5, "top": 1 - TOP_BAR_HEIGHT - TABS_HEIGHT * 0.2},
                font_ratio=self.font_ratio,
                options=options,
                selected_id=self.name,
                select_function=self.go_to_menu)
            self.add_widget(self.tabs)

        margin = 0.015
        self.content_y = NAVIGATION_BAR_HEIGHT + margin
        self.content_height = 1 - TOP_BAR_HEIGHT - self.content_y - margin - \
            (TABS_HEIGHT if has_tabs else 0)

    def go_to_menu(self, screen_name: str) -> None:
        if screen_name != self.name:
            self.go_to_next_screen(screen_name=screen_name)

    def launch_immediate_dialog(self) -> None:
        """
        Launch the dialog caused by the last action of the user, before coming back here.

        If there are several ones, the others are available on the main screen.
        """
        list_dialogs = add_immediate_notifications(GAME=self.GAME)
        if list_dialogs == []:
            return
        USER_DATA.save_changes()
        dialog_id = list_dialogs[0]
        self.go_to_next_screen(
            screen_name="dialog",
            next_dict_kwargs={
                "dialog_code": dialog_id,
                "name_athlete": self.GAME.notifications_data.get(
                    dialog_id, {}).get("name_athlete", ""),
                "next_screen": self.name,
                "next_dict_kwargs": {}
            })

    def press_back(self) -> bool:
        """
        Handle the back button of the phone.

        Returns
        -------
        bool
            False to close the application, True otherwise.
        """
        if SCREEN_BACK_ARROW in self.dict_type_screen:
            self.ids.back_arrow.release_function()
        return True

    def set_game(self):
        self.GAME = SHARED_DATA.GAME

    def get_title_year(self):
        year = TEXT.general["year"] + " "
        trimester = TEXT.general["trimester"] + " "
        return year + str(self.GAME.year) + "\n" + trimester + str(self.GAME.trimester)

    def update_money_frame(self, *args):
        self.ids.money_frame.spent_coins_count = self.spent_coins

    def reload_language(self):
        if SCREEN_TITLE_YEAR in self.dict_type_screen:
            self.title_screen = self.get_title_year()

        elif SCREEN_CUSTOM_TITLE in self.dict_type_screen:
            code = self.dict_type_screen[SCREEN_CUSTOM_TITLE]
            if code == "edition":
                self.title_screen = TEXT.general["edition"].replace(
                    "@", str(self.GAME.current_edition))
            else:
                self.title_screen = TEXT.general[code]

        elif SCREEN_MONEY_RIGHT in self.dict_type_screen:
            self.money_amount = self.GAME.money

    def set_label_text_width(self, widget, value):
        """
        Function called when creating the labels to set correctly their size.
        """
        widget.text_size = (value[0], None)

    def get_popup_size_hint(self, text: str) -> tuple[float, float]:
        """
        Choose the size of a popup, to have just enough space for its text.
        """
        text_width = 0.98 * SCROLLVIEW_WIDTH * Window.width - 8 * self.font_ratio
        label = CoreLabel(
            text=text, font_size=FONTS_SIZES.label * self.font_ratio, font_name=PATH_TEXT_FONT,
            text_size=(text_width, None))
        label.refresh()
        height = label.texture.height + self.font_ratio * (
            HEADER_HEIGHT + BUTTON_HEIGHT + 5 * MARGIN)
        return (SCROLLVIEW_WIDTH, min(height / Window.height, MAX_POPUP_HEIGHT))

    def create_message_popup(self, code: str | None = None, confirm_function = lambda: 1 + 1, title: str | None = None, text: str | None = None):
        if text is None:
            text = TEXT.popup[code]["text"]
        if title is None:
            title = TEXT.popup[code]["title"]

        popup_size_hint = self.get_popup_size_hint(text=text)
        popup = OlympeMessagePopup(
            title=title,
            text=text,
            font_ratio=self.font_ratio,
            confirm_function=confirm_function,
            popup_size_hint=popup_size_hint
        )
        popup.open()

    def check_waiting_character(self) -> bool:
        """
        Remind the user to listen to the characters before planning anything.

        Returns
        -------
        bool
            Whether a character is waiting, so the current action must be cancelled.
        """
        character_id = get_waiting_character(GAME=self.GAME)
        if character_id is None:
            return False
        self.create_message_popup(
            title=TEXT.popup["waiting_character"]["title"],
            text=TEXT.popup["waiting_character"]["text"].replace(
                "@", get_character_name(character_id=character_id)),
            confirm_function=partial(self.go_to_next_screen, screen_name="game"))
        return True

    def create_yes_no_popup(self, code: str | None = None, title: str | None = None, text: str | None = None, confirm_function = lambda: 1 + 1, cancel_function = lambda: 1 + 1):
        if code is not None:
            text = TEXT.popup[code]["text"]
            title = TEXT.popup[code]["title"]
        popup_size_hint = self.get_popup_size_hint(text=text)
        popup = OlympeYesNoPopup(
            title=title,
            text=text,
            font_ratio=self.font_ratio,
            confirm_function=confirm_function,
            cancel_function=cancel_function,
            popup_size_hint=popup_size_hint
        )
        popup.open()

    def create_content_popup(self, title: str, list_widgets: list, popup_height: float = 0.8, **kwargs) -> OlympeContentPopup:
        """
        Open a popup with any widgets.

        Parameters
        ----------
        title : str
            Title of the popup.
        list_widgets : list
            Widgets to display one below the other.
        popup_height : float, optional
            Ratio of the height of the screen, by default 0.8
        **kwargs
            Texts and functions of the buttons.

        Returns
        -------
        OlympeContentPopup
            Popup opened.
        """
        popup = OlympeContentPopup(
            title=title,
            list_widgets=list_widgets,
            font_ratio=self.font_ratio,
            popup_size_hint=(SCROLLVIEW_WIDTH, popup_height),
            **kwargs)
        popup.open()
        return popup

    def create_spinner_popup(self, code: str, confirm_function = lambda: 1 + 1, default_value = None, values = None, sort_values: bool = True):
        if values is None:
            values = TEXT.popup[code]["values"]
        if default_value is None:
            default_value = TEXT.popup[code]["default_value"]
        if sort_values:
            values = sorted(values)
        popup = OlympeSpinnerPopup(
            popup_size_hint=(SCROLLVIEW_WIDTH, 0.4),
            title=TEXT.popup[code]["title"],
            text=TEXT.popup[code]["text"],
            font_ratio=self.font_ratio,
            confirm_function=confirm_function,
            values=values,
            default_value=default_value
        )
        popup.open()

    ### Long lists ###

    def fill_progressively(self, list_items: list, create_widget: Callable) -> None:
        """
        Add the first widgets of a list immediately, and the next ones little by little.

        Parameters
        ----------
        list_items : list
            Elements to display.
        create_widget : Callable
            Function creating the widget of an element.
        """
        self.cancel_filling()
        scrollview_layout = self.ids.scrollview_layout
        for item in list_items[:NUMBER_FIRST_WIDGETS]:
            scrollview_layout.add_widget(create_widget(item))

        remaining_items = iter(list_items[NUMBER_FIRST_WIDGETS:])

        def add_next_widget(*_) -> bool:
            item = next(remaining_items, None)
            if item is None:
                return False
            scrollview_layout.add_widget(create_widget(item))
            return True

        self.filling_event = Clock.schedule_interval(add_next_widget, 0)

    def cancel_filling(self) -> None:
        if self.filling_event is not None:
            self.filling_event.cancel()
            self.filling_event = None

    def on_enter(self, *args):
        super().on_enter(*args)
        # The text of the dialogs is moving
        if self.name != "dialog":
            self.memory_event = Clock.schedule_once(delete_old_objects, TIME_BEFORE_CHECK)

    def on_leave(self, *args):
        super().on_leave(*args)
        if self.memory_event is not None:
            self.memory_event.cancel()
            self.memory_event = None
        self.cancel_filling()

        # Reset scrollview if it exists
        if "scrollview_layout" in self.ids:
            self.ids.scrollview_layout.reset_scrollview()

        # Reset vertical scrollview if it exists
        if "scrollview_layout_vertical" in self.ids:
            self.ids.scrollview_layout_vertical.reset_scrollview()
