"""
Module with the widgets whose size depends on their content, and with the navigation bar.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    ColorProperty,
    ListProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty
)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.widget import Widget

### Local imports ###

from lupa_libraries.custom_widgets.olympe_popups import (
    OlympePopup
)
from lupa_libraries.custom_widgets.pressed_buttons import (
    PressedButton
)
from tools.graphics import (
    BUTTON_HEIGHT,
    COLORS,
    FONTS_SIZES
)
from tools.path import (
    PATH_TEXT_FONT
)
from tools.sounds import play_effect

#################
### Constants ###
#################

# Grid of options: maximal number of columns, and of characters in each row
MAX_COLUMNS_OPTIONS = 5
MAX_CHARACTERS_ROW = 55

###############
### Classes ###
###############

### Generic widgets ###


class AutoLabel(Label):
    """
    Label whose height depends on its text.
    """

    font_ratio = NumericProperty(1)
    label_size = NumericProperty(FONTS_SIZES.label)
    label_font = StringProperty(PATH_TEXT_FONT)


class StackCard(ButtonBehavior, BoxLayout):
    """
    Card displaying widgets one below the other, which can be pressed if it has a function.
    """

    font_ratio = NumericProperty(1)
    background_color = ColorProperty(COLORS.transparent_black)
    border_color = ColorProperty(COLORS.border)
    # Color of the thin line on the left, used to highlight some cards
    accent_color = ColorProperty(COLORS.transparent)
    release_function = ObjectProperty(None, allownone=True)

    def on_release(self):
        if self.release_function is not None:
            play_effect("click")
            self.release_function()


class RowLayout(BoxLayout):
    """
    Horizontal layout with the height of its highest widget.
    """

    font_ratio = NumericProperty(1)


class TaskCard(ButtonBehavior, BoxLayout):
    """
    Shortcut towards something to do, with an image, a title and a subtitle.
    """

    font_ratio = NumericProperty(1)
    image_source = StringProperty()
    # The portraits are framed, contrary to the icons
    portrait_mode = BooleanProperty(False)
    # Only the silhouette is displayed, on a gray background
    is_hidden = BooleanProperty(False)
    title = StringProperty()
    subtitle = StringProperty()
    background_color = ColorProperty(COLORS.transparent_black)
    accent_color = ColorProperty(COLORS.light_blue_olympe)
    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        play_effect("click")
        self.release_function()


class ProgressLine(Widget):
    """
    Thin progress bar.
    """

    font_ratio = NumericProperty(1)
    # Progress between 0 and 1
    progress = NumericProperty(0)
    color = ColorProperty(COLORS.gold)


class GoalRow(BoxLayout):
    """
    Description of a goal with its progress.
    """

    font_ratio = NumericProperty(1)
    text = StringProperty()
    progress_text = StringProperty()
    progress = NumericProperty(0)
    is_done = BooleanProperty(False)


class AchievementCard(BoxLayout):
    """
    Achievement with its icon, on a golden disc once it is unlocked. It can not be pressed.
    """

    font_ratio = NumericProperty(1)
    icon_source = StringProperty()
    title = StringProperty()
    subtitle = StringProperty()
    is_unlocked = BooleanProperty(False)
    # Hidden if there is no text
    progress_text = StringProperty()
    progress = NumericProperty(0)


class ChoiceCard(StackCard):
    """
    Possible answer to a question, with an optional explanation.
    """

    title = StringProperty()
    subtitle = StringProperty()
    is_selected = BooleanProperty(False)
    is_disabled = BooleanProperty(False)

    def on_release(self):
        if not self.is_disabled and not self.is_selected:
            super().on_release()


class SegmentOption(ButtonBehavior, Label):
    """
    Option of a segmented control. It is flat, unlike the buttons launching an action.
    """

    font_ratio = NumericProperty(1)
    option_font_size = NumericProperty(FONTS_SIZES.label)
    is_selected = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        if not self.is_selected:
            play_effect("click")
            self.release_function()


class IconOption(ButtonBehavior, RelativeLayout):
    """
    Option with an icon, which looks like the ones of a segmented control.
    """

    font_ratio = NumericProperty(1)
    icon_source = StringProperty()
    # Optional name below the icon
    text = StringProperty()
    is_selected = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        if not self.is_selected:
            play_effect("click")
            self.release_function()


class SortControl(BoxLayout):
    """
    List to choose the order of the athletes, hidden when it is useless.
    """

    font_ratio = NumericProperty(1)
    label = StringProperty()
    text = StringProperty()
    values = ListProperty([])
    is_visible = BooleanProperty(True)
    confirm_function = ObjectProperty(lambda text: None)


class FlatIconButton(ButtonBehavior, RelativeLayout):
    """
    Flat arrow to browse a list, unlike the buttons leaving the screen or launching an action.
    """

    font_ratio = NumericProperty(1)
    icon_source = StringProperty()
    disable_button = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        if not self.disable_button:
            play_effect("click")
            self.release_function()


class SegmentedControl(BoxLayout):
    """
    Row of buttons with only one of them selected.
    """

    font_ratio = NumericProperty(1)
    font_size_buttons = NumericProperty(FONTS_SIZES.label)
    # Ids and texts of the options
    options = ListProperty([])
    selected_id = StringProperty()
    is_disabled = BooleanProperty(False)
    # Function called with the id of the option
    select_function = ObjectProperty(lambda option_id: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.fbind("options", self.build)
        self.fbind("selected_id", self.build)
        self.fbind("is_disabled", self.build)
        self.fbind("font_ratio", self.build)
        self.build()

    def build(self, *args) -> None:
        """
        Create the buttons of all the options.
        """
        self.clear_widgets()
        for option_id, text in self.options:
            is_selected = option_id == self.selected_id
            self.add_widget(SegmentOption(
                text=text,
                font_ratio=self.font_ratio,
                option_font_size=self.font_size_buttons,
                is_selected=is_selected,
                disabled=self.is_disabled,
                release_function=partial(self.select, option_id)))

    def select(self, option_id: str) -> None:
        if option_id != self.selected_id:
            self.selected_id = option_id
            self.select_function(option_id)


class OptionsGrid(SegmentedControl):
    """
    Segmented control with several rows, for a long list of options.
    """

    font_size_buttons = NumericProperty(FONTS_SIZES.small_label)
    number_rows = NumericProperty(0)

    def get_number_columns(self) -> int:
        """
        Get the highest number of columns for which all the texts are readable.
        """
        longest_text = max(len(text) for _, text in self.options)
        return max(1, min(
            MAX_COLUMNS_OPTIONS, len(self.options), MAX_CHARACTERS_ROW // (longest_text + 2)))

    def build(self, *args) -> None:
        self.clear_widgets()
        self.number_rows = 0
        if not self.options:
            return
        number_columns = self.get_number_columns()
        for index in range(0, len(self.options), number_columns):
            row = BoxLayout(spacing=self.spacing)
            options = self.options[index:index + number_columns]
            for option_id, text in options:
                row.add_widget(SegmentOption(
                    text=text,
                    font_ratio=self.font_ratio,
                    option_font_size=self.font_size_buttons,
                    is_selected=option_id == self.selected_id,
                    release_function=partial(self.select, option_id)))
            # The options of the last row keep the same width
            for _ in range(number_columns - len(options)):
                row.add_widget(Widget())
            self.add_widget(row)
            self.number_rows += 1

### Navigation ###


class NavigationItem(ButtonBehavior, RelativeLayout):
    """
    Button of the navigation bar.
    """

    font_ratio = NumericProperty(1)
    icon_source = StringProperty()
    text = StringProperty()
    is_selected = BooleanProperty(False)
    # The current screen can be a detail of the menu, which can still be opened in this case
    is_current_screen = BooleanProperty(False)
    # Number displayed in a red circle, hidden if equal to 0
    badge = NumericProperty(0)
    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        if not self.is_current_screen:
            play_effect("click")
            self.release_function()


class NavigationBar(BoxLayout):
    """
    Bar at the bottom of the screen to go directly from a menu to another one.
    """

    font_ratio = NumericProperty(1)

    def build(self, list_items: list[dict]) -> None:
        """
        Create the buttons of the bar.

        Parameters
        ----------
        list_items : list[dict]
            Properties of each button.
        """
        self.clear_widgets()
        for item in list_items:
            self.add_widget(NavigationItem(font_ratio=self.font_ratio, **item))

### Popups ###


class OlympeContentPopup(OlympePopup):
    """
    Popup displaying any list of widgets, with one or two buttons.
    """

    cancel_button_text = StringProperty()
    confirm_button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)
    cancel_function = ObjectProperty(lambda: 1 + 1)
    # The button can wait for a choice of the user
    can_confirm = BooleanProperty(True)

    def __init__(self, list_widgets: list[Widget], **kwargs):
        super().__init__(**kwargs)
        for widget in list_widgets:
            self.ids.content_layout.add_widget(widget)

    def confirm(self):
        if not self.close():
            return
        self.confirm_function()

    def cancel(self):
        if not self.close():
            return
        self.cancel_function()

    def press_back(self):
        self.cancel()


def create_button_row(font_ratio: float, list_buttons: list[dict]) -> RowLayout:
    """
    Create a row of buttons with the same width.

    Parameters
    ----------
    font_ratio : float
        Font ratio of the screen.
    list_buttons : list[dict]
        Properties of each button.

    Returns
    -------
    RowLayout
        Row to add in a card.
    """
    row = RowLayout(font_ratio=font_ratio)
    for button in list_buttons:
        row.add_widget(PressedButton(
            font_ratio=font_ratio,
            size_hint=(1, None),
            height=BUTTON_HEIGHT * font_ratio,
            text_filling_ratio=0.94,
            **button))
    return row
