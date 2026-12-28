"""
Module of the animation displayed when a trimester goes by.
"""

###############
### Imports ###
###############

### Python imports ###

from collections.abc import Callable

### Kivy imports ###

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.properties import (
    NumericProperty,
    StringProperty
)
from kivy.uix.modalview import ModalView
from kivy.uix.relativelayout import RelativeLayout

### Local imports ###

from tools.sounds import play_effect

#################
### Constants ###
#################

# Durations in seconds
MONTH_DURATION = 0.6
PAGE_DURATION = 0.35
LAST_PAGE_DURATION = 0.45
# From January to December
DAYS_PER_MONTH = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

###############
### Classes ###
###############


class CalendarPage(RelativeLayout):
    """
    Page of a calendar, with a month and a day.
    """

    font_ratio = NumericProperty(1)
    month = StringProperty()
    day = NumericProperty(1)
    angle = NumericProperty(0)


class CalendarAnimation(ModalView):
    """
    Calendar whose pages fly away, one for each month. It can be skipped with a touch.
    """

    # The notifications wait for the end
    is_animation = True
    font_ratio = NumericProperty(1)
    title = StringProperty()

    def __init__(
            self, months: list[str], first_month: int, on_finish: Callable, **kwargs) -> None:
        """
        Parameters
        ----------
        months : list[str]
            Names of the months which go by, then of the one displayed at the end.
        first_month : int
            Position of the first month in the year, from 0 to 11.
        on_finish : Callable
            Function called once, at the end of the animation or when it is skipped.
        """
        super().__init__(**kwargs)
        self.on_finish = on_finish
        self.is_finished = False
        self.months = months
        self.first_month = first_month
        self.index_month = 0
        self.time_month = 0.

        # The first page is above the others
        self.pages = [
            CalendarPage(month=month, font_ratio=self.font_ratio) for month in months]
        for page in reversed(self.pages):
            self.ids.calendar.add_widget(page)

    def on_open(self) -> None:
        Clock.schedule_interval(self.update, 0)

    def update(self, delay: float) -> None:
        """
        Make the days go by, then tear the page at the end of each month.
        """
        # A slow frame must not hide a month
        self.time_month += min(delay, 0.1)
        if self.index_month == len(self.months) - 1:
            if self.time_month >= LAST_PAGE_DURATION:
                self.finish()
            return

        page = self.pages[self.index_month]
        number_days = DAYS_PER_MONTH[(self.first_month + self.index_month) % 12]
        page.day = min(
            1 + int(number_days * self.time_month / MONTH_DURATION), number_days)
        if self.time_month >= MONTH_DURATION:
            play_effect("page")
            Animation(
                y=page.y + 0.9 * page.height, x=page.x + 0.35 * page.width, angle=-28,
                opacity=0, duration=PAGE_DURATION, transition="in_quad").start(page)
            self.index_month += 1
            self.time_month = 0.

    def on_touch_down(self, *_) -> bool:
        self.finish()
        return True

    def press_back(self) -> None:
        self.finish()

    def finish(self) -> None:
        if self.is_finished:
            return
        self.is_finished = True
        Clock.unschedule(self.update)
        self.dismiss()
        self.on_finish()
