"""
Module to create widgets with the pressed style.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.animation import Animation
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.dropdown import DropDown
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.properties import (
    StringProperty,
    ObjectProperty,
    ColorProperty,
    NumericProperty,
    BooleanProperty,
    ListProperty
)

### Local imports ###

from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    RADIUS
)
from tools.path import (
    PATH_TITLE_FONT
)
from tools.sounds import play_effect

#################
### Constants ###
#################

# Space between a spinner and its list
SPINNER_GAP = 5

#############
### Class ###
#############


class PressedThemeBackground(Widget):

    ### Colors ###

    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Button behavior ###

    press_button = BooleanProperty(False)
    disable_button = BooleanProperty(False)

    radius = NumericProperty(RADIUS)
    font_ratio = NumericProperty(1)


class PressedButton(ButtonBehavior, RelativeLayout):
    """
    A customizable button with the Pressed theme.
    """

    ### Label settings ###

    text = StringProperty()
    text_filling_ratio = NumericProperty(0.8)
    font_size = NumericProperty(FONTS_SIZES.button)
    text_font_name = StringProperty(PATH_TITLE_FONT)

    ### Colors ###

    font_color = ColorProperty(COLORS.white)
    disabled_font_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Button behavior ###

    release_function = ObjectProperty(lambda: 1 + 1)
    # Sound played when the button is released, empty to be silent
    effect = StringProperty("click")
    disable_button = BooleanProperty(False)
    press_button = BooleanProperty(False)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_press(self):
        if not self.disable_button:
            self.press_button = True
        elif self.effect != "" and self.opacity > 0:
            play_effect("refused")

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.disable_button:
            play_effect(self.effect)
            self.release_function()
        if not self.disable_button:
            self.press_button = False


class IconPressedButton(ButtonBehavior, RelativeLayout):
    """
    A customizable button with an icon on the Pressed theme.
    """

    ### Icon settings ###

    icon_source = StringProperty()
    size_hint_y_icon = NumericProperty(0.5)

    ### Colors ###

    icon_color = ColorProperty(COLORS.white)
    disabled_icon_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Button behavior ###

    release_function = ObjectProperty(lambda: 1 + 1)
    # Sound played when the button is released, empty to be silent
    effect = StringProperty("click")
    disable_button = BooleanProperty(False)
    press_button = BooleanProperty(False)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_press(self):
        if not self.disable_button:
            self.press_button = True
        elif self.effect != "" and self.opacity > 0:
            play_effect("refused")

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.disable_button:
            play_effect(self.effect)
            self.release_function()
        if not self.disable_button:
            self.press_button = False


class PressedWithIconButton(ButtonBehavior, RelativeLayout):
    """
    A customizable button with a text and an icon on the left on the Pressed theme.
    """

    ### Icon settings ###

    icon_source = StringProperty()
    size_hint_y_icon = NumericProperty(0.5)

    ### Label settings ###

    text = StringProperty()
    font_size = NumericProperty(FONTS_SIZES.button)
    text_font_name = StringProperty(PATH_TITLE_FONT)

    ### Colors ###

    icon_color = ColorProperty(COLORS.white)
    disabled_icon_color = ColorProperty(COLORS.white)
    font_color = ColorProperty(COLORS.white)
    disabled_font_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Button behavior ###

    release_function = ObjectProperty(lambda: 1 + 1)
    # Sound played when the button is released, empty to be silent
    effect = StringProperty("click")
    disable_button = BooleanProperty(False)
    press_button = BooleanProperty(False)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_press(self):
        if not self.disable_button:
            self.press_button = True
        elif self.effect != "" and self.opacity > 0:
            play_effect("refused")

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.disable_button:
            play_effect(self.effect)
            self.release_function()
        if not self.disable_button:
            self.press_button = False


class TextMoneyLayoutPressedButton(ButtonBehavior, RelativeLayout):
    """
    A customizable button with a text and the money layout on the right on the Pressed theme.
    """

    ### Money layout settings ###

    coins_amount = NumericProperty()

    ### Colors ###

    icon_color = ColorProperty(COLORS.white)
    disabled_icon_color = ColorProperty(COLORS.white)
    font_color = ColorProperty(COLORS.white)
    disabled_font_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Button behavior ###

    release_function = ObjectProperty(lambda: 1 + 1)
    # Sound played when the button is released, empty to be silent
    effect = StringProperty("click")
    disable_button = BooleanProperty(False)
    press_button = BooleanProperty(False)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_press(self):
        if not self.disable_button:
            self.press_button = True
        elif self.effect != "" and self.opacity > 0:
            play_effect("refused")

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.disable_button:
            play_effect(self.effect)
            self.release_function()
        if not self.disable_button:
            self.press_button = False


class TextMoneyLayoutUnderPressedButton(ButtonBehavior, RelativeLayout):
    """
    A customizable button with a text and the money layout under on the Pressed theme.
    """

    ### Content settings ###

    text = StringProperty()
    coins_amount = NumericProperty()

    ### Colors ###

    icon_color = ColorProperty(COLORS.white)
    disabled_icon_color = ColorProperty(COLORS.white)
    font_color = ColorProperty(COLORS.white)
    disabled_font_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.blue_olympe)
    pressed_color = ColorProperty(COLORS.blue_pressed_olympe)
    background_disabled_color = ColorProperty(COLORS.gray_disable)
    pressed_disabled_color = ColorProperty(COLORS.gray_pressed_disable)

    ### Label settings ###

    font_size = NumericProperty(FONTS_SIZES.button)
    text_font_name = StringProperty(PATH_TITLE_FONT)

    ### Button behavior ###

    release_function = ObjectProperty(lambda: 1 + 1)
    # Sound played when the button is released, empty to be silent
    effect = StringProperty("click")
    disable_button = BooleanProperty(False)
    press_button = BooleanProperty(False)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_press(self):
        if not self.disable_button:
            self.press_button = True
        elif self.effect != "" and self.opacity > 0:
            play_effect("refused")

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.disable_button:
            play_effect(self.effect)
            self.release_function()
        if not self.disable_button:
            self.press_button = False


class PressedSpinnerOption(ButtonBehavior, Label):
    """
    Choice in the list of a spinner.
    """

    font_ratio = NumericProperty(1)
    option_font_size = NumericProperty(FONTS_SIZES.button)
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.always_release = False

    def on_press(self):
        play_effect("click")
        return super().on_press()


class PressedDropDown(DropDown):
    """
    List of the choices of a spinner, displayed below it or above it.
    """

    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(font_ratio=self.update_spacing)
        self.update_spacing()

    def update_spacing(self, *_) -> None:
        self.container.padding = 5*self.font_ratio
        self.container.spacing = 3*self.font_ratio

    def _reposition(self, *largs):
        # The list is scrolled if there is not enough space on the best side of the spinner
        spinner, window = self.attach_to, self._win
        if spinner is not None and window and spinner.get_parent_window():
            gap = SPINNER_GAP*self.font_ratio
            _, bottom = spinner.to_window(*spinner.pos)
            _, top = spinner.to_window(spinner.x, spinner.top)
            self.max_height = max(bottom, window.height - top) - 3*gap
            super()._reposition(*largs)
            if self.top <= bottom + 1:
                self.top = bottom - gap
            else:
                self.y = top + gap

    def on_dismiss(self):
        self.scroll_y = 1
        return super().on_dismiss()


class PressedSpinner(ButtonBehavior, RelativeLayout):
    """
    Field opening a list of choices.

    The function is only called when the choice has changed.
    """

    font_ratio = NumericProperty(1)
    font_size = NumericProperty(FONTS_SIZES.button)
    text = StringProperty()
    values = ListProperty()
    confirm_function = ObjectProperty(lambda value: None)
    is_open = BooleanProperty(False)
    # Half of the height of the arrow, negative when it goes up
    arrow_height = NumericProperty(3)

    def __init__(self, **kwargs):
        self.dropdown = PressedDropDown()
        super().__init__(**kwargs)
        self.dropdown.bind(
            on_select=self.select_value, on_dismiss=self.close_dropdown)

    def on_release(self) -> None:
        if self.values and not self.is_open:
            play_effect("click")
            self.open_dropdown()

    def open_dropdown(self) -> None:
        self.dropdown.clear_widgets()
        self.dropdown.font_ratio = self.font_ratio
        for value in self.values:
            option = PressedSpinnerOption(
                text=value, font_ratio=self.font_ratio, option_font_size=self.font_size,
                is_selected=value == self.text)
            option.bind(on_release=lambda option: self.dropdown.select(option.text))
            self.dropdown.add_widget(option)
        self.dropdown.open(self)
        self.is_open = True
        Animation(arrow_height=-3, duration=0.12).start(self)

    def close_dropdown(self, *_) -> None:
        self.is_open = False
        Animation(arrow_height=3, duration=0.12).start(self)

    def select_value(self, _dropdown: DropDown, value: str) -> None:
        if value != self.text:
            self.text = value
            self.confirm_function(value)

