"""
Module to create a custom scrollview with appropriate colors and size.
"""

##############
### Import ###
##############

### Kivy imports ###

from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.relativelayout import RelativeLayout
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty,
    BooleanProperty
)

### Local imports ###

from tools.graphics import(
    COLORS,
    BUTTON_LINE_WIDTH
)
from tools.sounds import play_effect

#############
### Class ###
#############

class FramedImage(ButtonBehavior, RelativeLayout):
    """
    An image with a frame around it, which is a button only if it has a function.
    """

    ### Image settings ###

    image_source = StringProperty()
    fit_mode = StringProperty("contain")

    ### Colors ###

    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    disable_button = BooleanProperty(False)
    release_function = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self.always_release = True
        super().__init__(**kwargs)

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and \
                self.release_function is not None and not self.disable_button:
            play_effect("click")
            self.release_function()
