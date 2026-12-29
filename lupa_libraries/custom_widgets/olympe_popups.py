"""
Module to create popups for the game.
"""

##############
### Import ###
##############

### Kivy imports ###

from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty,
    ListProperty
)

### Local imports ###

from tools.constants import (
    TEXT
)
from tools.graphics import (
    FONTS_SIZES,
    COLORS,
    SCROLLVIEW_WIDTH,
    LARGE_LINE_WIDTH,
    SKILL_HEIGHT,
    MARGIN,
    BUTTON_HEIGHT
)
from tools.path import (
    PATH_TITLE_FONT,
    PATH_TEXT_FONT
)
from tools.data_structures import (
    Athlete
)
from tools.sounds import play_effect
from lupa_libraries.custom_widgets import (
    OlympeCard,
    SeparationLine,
    CharacterSkillsLayout
)

#################
### Constants ###
#################

POPUP_PADDING = 12

###############
### Classes ###
###############


class OlympePopup(Popup):
    # Colors
    border_color = ColorProperty(COLORS.gold)

    popup_size_hint = ObjectProperty((SCROLLVIEW_WIDTH, 0.8))

    # Font
    font_color = ColorProperty(COLORS.white)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    title_font_name = StringProperty(PATH_TITLE_FONT)
    font_size = NumericProperty(FONTS_SIZES.subtitle)

    # Font ratio
    font_ratio = NumericProperty(1)

    # Whether the user has already made a choice
    is_closing = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # The default margin of Kivy depends on the density of the screen of the phone
        self.children[0].padding = POPUP_PADDING * self.font_ratio

        self.black_background = OlympeCard(
            font_ratio=self.font_ratio,
            header_mode=True,
            size_hint=(None, None),
            size=(self.popup_size_hint[0]*Window.size[0], self.popup_size_hint[1]*Window.size[1]),
            x=(1-self.popup_size_hint[0])/2*Window.size[0],
            y=(1-self.popup_size_hint[1])/2*Window.size[1],
            header_text=self.title,
            background_color=COLORS.popup,
            line_color=self.border_color
        )
        self.ids.popup_layout.add_widget(self.black_background, 100)

        buttons_separation_line = SeparationLine(
            font_ratio=self.font_ratio,
            size_hint=(None, None),
            width=self.popup_size_hint[0]*Window.size[0]-16*self.font_ratio,
            x=((1-self.popup_size_hint[0])/2)*Window.size[0]+8*self.font_ratio,
            y=(1-self.popup_size_hint[1])/2*Window.size[1]+(BUTTON_HEIGHT+2*MARGIN)*self.font_ratio,
            line_width=LARGE_LINE_WIDTH
        )
        self.ids.popup_layout.add_widget(buttons_separation_line)

    def on_open(self) -> None:
        play_effect("popup")

    ### Closing ###

    def open(self, *args, **kwargs) -> None:
        self.is_closing = False
        super().open(*args, **kwargs)

    def dismiss(self, *args, **kwargs) -> None:
        self.is_closing = True
        super().dismiss(*args, **kwargs)

    def close(self) -> bool:
        """
        Close the popup after a choice.

        Returns
        -------
        bool
            False if a choice has already been made, so that a double touch during the animation
            does not apply it twice.
        """
        if self.is_closing:
            return False
        self.dismiss()
        return True

    def on_touch_down(self, touch) -> bool:
        # Ignore the touches during the animation, for this popup and for the screen behind it
        return True if self.is_closing else super().on_touch_down(touch)

    def press_back(self) -> None:
        """
        Handle the back button of the phone, without confirming anything.
        """
        if hasattr(self, "cancel"):
            self.cancel()

class OlympeMessagePopup(OlympePopup):
    """
    Class to create a popup with a message and a confirm button.
    """

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    button_text = StringProperty()

    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["close"]

    def press_back(self):
        self.confirm()

    def confirm(self):
        if not self.close():
            return
        self.confirm_function()

class OlympeYesNoPopup(OlympePopup):
    """
    Class to create a popup with a message and two buttons.
    """

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    cancel_button_text = StringProperty()
    confirm_button_text = StringProperty()

    cancel_function = ObjectProperty(lambda: 1 + 1)
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.confirm_button_text = TEXT.popup["yes"]
        self.cancel_button_text = TEXT.popup["no"]

    def confirm(self):
        if not self.close():
            return
        self.confirm_function()

    def cancel(self):
        if not self.close():
            return
        self.cancel_function()

class OlympeSpinnerPopup(OlympePopup):
    """
    Class to create a popup with a message, a spinner and a confirm button.
    """

    ### Text options ###

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    ### Spinner options ###

    default_value = StringProperty()
    values = ListProperty()

    ### Button options ###

    button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["validate"]

    def confirm(self):
        if not self.close():
            return
        self.confirm_function(self.ids.spinner.text)

class OlympeAthletePopup(OlympePopup):
    """
    Class to create a popup with an athlete card and a confirm button.
    """

    ### Athlete information ###

    title_skills = StringProperty()
    age = StringProperty()
    salary = NumericProperty()
    image = StringProperty()
    skills_dict = ObjectProperty({})
    gain_skills_dict = ObjectProperty({})
    # Number of lines, at least the ones of an athlete with only one sport
    number_skills = NumericProperty(6)

    ### Text options ###

    font_size_text = StringProperty(FONTS_SIZES.label)

    ### Button options ###

    button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["close"]
        self.number_skills = max(len(self.skills_dict), 6)

        skills_card = CharacterSkillsLayout(
            font_ratio=self.font_ratio,
            skills_dict=self.skills_dict,
            gain_skills_dict=self.gain_skills_dict,
            # Space for the arrows of the new ranks
            show_level_up=self.gain_skills_dict != {},
            size_hint=(0.9, None),
            # The positions of the skills depend on this exact height
            height=SKILL_HEIGHT*len(self.skills_dict)*self.font_ratio,
            pos_hint={"center_x": 0.5},
            y=((1-self.popup_size_hint[1])/2)*Window.size[1]+8*self.font_ratio + self.ids.confirm_button.height + 5.5*MARGIN*self.font_ratio
        )
        self.ids.popup_layout.add_widget(skills_card)

    def confirm(self):
        if not self.close():
            return
        self.confirm_function()
