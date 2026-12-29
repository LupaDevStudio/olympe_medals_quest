"""
Module to create a custom scrollview with appropriate colors and size.
"""

##############
### Import ###
##############

### Kivy imports ###

from kivy.effects.dampedscroll import DampedScrollEffect
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.relativelayout import RelativeLayout
from kivy.properties import (
    BooleanProperty,
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty
)
from tools.graphics import(
    FONTS_SIZES,
    COLORS,
    HEADER_HEIGHT
)
from tools.path import (
    PATH_TITLE_FONT
)

#############
### Class ###
#############

class ExactScrollEffect(DampedScrollEffect):
    """
    Bounce at the ends of a list, which stops exactly there.

    With the effect of Kivy, a vertical list goes a little too far after the bounce, so its last
    line stays partly hidden.
    """

    def update_velocity(self, dt: float) -> None:
        previous_overscroll = self.overscroll
        super().update_velocity(dt)
        # The sign changes when the list comes back inside its limits
        if not self.is_manual and previous_overscroll * self.overscroll <= 0 \
                and previous_overscroll != 0:
            limits = (self.min, self.max)
            self.velocity = 0
            self.value = max(limits) if previous_overscroll > 0 else min(limits)

class MyScrollViewLayout(GridLayout):
    """
    Class corresponding to the layout inside the scroll view
    """

    def __init__(self, **kwargs):
        super(MyScrollViewLayout, self).__init__(**kwargs)
        self.size_hint_y = (None)
        self.bind(minimum_height=self.setter('height'))

    def refill(self):
        self.setter("height")

    def reset_scrollview(self):
        list_widgets = self.children[:]
        for element in list_widgets:
            self.remove_widget(element)

class MyScrollViewVerticalLayout(GridLayout):
    """
    Class corresponding to the layout inside the scroll view
    """

    def __init__(self, **kwargs):
        super(MyScrollViewVerticalLayout, self).__init__(**kwargs)
        self.size_hint_x = (None)
        self.bind(minimum_width=self.setter('width'))

    def refill(self):
        self.setter("width")

    def reset_scrollview(self):
        list_widgets = self.children[:]
        for element in list_widgets:
            self.remove_widget(element)

class CustomScrollview(ScrollView):

    def __init__(self, **kwargs):
        kwargs.setdefault("effect_cls", ExactScrollEffect)
        super().__init__(**kwargs)
    
    font_ratio = NumericProperty(1)
    # Space above and below the vertical bar
    bar_padding = NumericProperty(0)
