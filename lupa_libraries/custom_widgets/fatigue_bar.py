"""
Module to create the bars showing the fatigue of the athletes.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    ColorProperty,
    NumericProperty,
    StringProperty
)
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.widget import Widget

### Local imports ###

from tools.data_structures import MIN_FATIGUE_TIRED_PORTRAIT
from tools.graphics import COLORS

#################
### Constants ###
#################

# The fatigue begins to be important, before being too high
MIN_FATIGUE_WARNING = 0.4
# Fatigue which is not known yet
UNKNOWN_FATIGUE = -1

#################
### Functions ###
#################


def get_fatigue_color(fatigue: float) -> tuple:
    """
    Get the color showing whether an athlete is tired.
    """
    if fatigue >= MIN_FATIGUE_TIRED_PORTRAIT:
        return COLORS.red
    return COLORS.gold if fatigue >= MIN_FATIGUE_WARNING else COLORS.green_gain

###############
### Classes ###
###############


class FatigueBar(Widget):
    """
    Bar filled with the fatigue of an athlete, and with its variation after some activities.

    The current fatigue is white if a variation is displayed, like the bars of the skills.
    """

    fatigue = NumericProperty(0)
    # Fatigue after the activities, unknown to only display the current one
    new_fatigue = NumericProperty(UNKNOWN_FATIGUE)

    # Part of the bar which does not change, and end of the part gained or lost
    kept_ratio = NumericProperty(0)
    change_ratio = NumericProperty(0)
    kept_color = ColorProperty(COLORS.white)
    change_color = ColorProperty(COLORS.gold)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.fbind("fatigue", self.update_ratios)
        self.fbind("new_fatigue", self.update_ratios)
        self.update_ratios()

    def update_ratios(self, *_) -> None:
        fatigue = max(self.fatigue, 0)
        if self.new_fatigue == UNKNOWN_FATIGUE:
            self.kept_ratio = self.change_ratio = fatigue
            self.kept_color = get_fatigue_color(fatigue=fatigue)
            return
        self.kept_ratio = min(fatigue, self.new_fatigue)
        self.change_ratio = max(fatigue, self.new_fatigue)
        self.kept_color = COLORS.white
        if self.new_fatigue < fatigue:
            self.change_color = COLORS.green_gain
        else:
            # An increase is never a good news
            self.change_color = get_fatigue_color(
                fatigue=max(self.new_fatigue, MIN_FATIGUE_WARNING))


class FatigueLabel(RelativeLayout):
    """
    Name of the fatigue with its bar, on its right or below.
    """

    text = StringProperty()
    # The bar is hidden if the fatigue is unknown
    fatigue = NumericProperty(0)
    new_fatigue = NumericProperty(UNKNOWN_FATIGUE)
    is_vertical = BooleanProperty(False)
    # Background of an information label
    has_background = BooleanProperty(True)
    font_size = NumericProperty(0)
    font_ratio = NumericProperty(1)
