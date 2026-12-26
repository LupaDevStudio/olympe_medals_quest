"""
Module to create a surrounded label.
"""

###############
### Imports ###
###############

### Python imports ###

import math

### Kivy imports ###

from kivy.uix.relativelayout import RelativeLayout
from kivy.properties import (
    StringProperty,
    NumericProperty,
    BooleanProperty,
    AliasProperty,
    ColorProperty
)

### Local imports ###

from tools.path import (
    PATH_TEXT_FONT
)
from tools.graphics import (
    FONTS_SIZES,
    COLORS,
    RADIUS,
    BUTTON_LINE_WIDTH,
    SMALL_MARGIN
)
from ._common import fit_text

#############
### Class ###
#############


class SurroundedLabel(RelativeLayout):
    """
    A layout to display a label with a rounded rectangle line around.
    """

    outline_mode = BooleanProperty(True)

    text = StringProperty()

    font_size = NumericProperty(FONTS_SIZES.coins_count)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    font_ratio = NumericProperty(1)

    color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.pill)
    radius = NumericProperty(RADIUS)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)

    def get_fitted_text(self) -> tuple[float, bool]:
        return fit_text(
            text=self.text, font_name=self.text_font_name,
            font_size=self.font_size * self.font_ratio,
            width=self.width - SMALL_MARGIN * self.font_ratio, height=self.height)

    # Size of the font, and whether the text must be shortened
    fitted_text = AliasProperty(
        get_fitted_text, None,
        bind=["text", "text_font_name", "font_size", "font_ratio", "width", "height"])
