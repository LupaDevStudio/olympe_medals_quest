"""
Module of the animation revealing the results of a competition.
"""

###############
### Imports ###
###############

### Python imports ###

import math
from collections.abc import Callable

### Kivy imports ###

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.properties import (
    BooleanProperty,
    ColorProperty,
    NumericProperty,
    StringProperty
)
from kivy.uix.modalview import ModalView
from kivy.uix.relativelayout import RelativeLayout

### Local imports ###

from tools.path import PATH_MEDALS_IMAGES
from tools.sounds import play_effect

#################
### Constants ###
#################

TYPES_MEDALS = ("gold", "silver", "bronze")

# Durations in seconds
INTRODUCTION_DURATION = 0.7
START_DURATION = 0.9
CLIMB_DURATION = 5.
MEDAL_DURATION = 0.45
# Moments of the bronze, silver and gold medals, then of the result, after the last bar stops
MEDALS_TIMES = (0.7, 1.4, 2.4)
RESULT_TIME = 3.2

# Height of the last bar, compared to the first one
MIN_HEIGHT = 0.35
# Height reached by all the bars before they begin to slow down
START_HEIGHT = 0.28
# The bars do not climb exactly at the same speed
AMPLITUDE_WAVES = 0.035

#################
### Functions ###
#################


def get_climb_height(time: float) -> float:
    """
    Get the height reached by the bars which are still climbing, slower and slower.

    Parameters
    ----------
    time : float
        Time since the bars have begun to climb, in seconds.

    Returns
    -------
    float
        Height between 0 and 1.
    """
    if time <= START_DURATION:
        return START_HEIGHT * time / START_DURATION
    ratio = min((time - START_DURATION) / CLIMB_DURATION, 1)
    return START_HEIGHT + (1 - START_HEIGHT) * (1 - (1 - ratio) ** 1.7)

###############
### Classes ###
###############


class CompetitionColumn(RelativeLayout):
    """
    Bar of points of an athlete, with the portrait below it and the medal above it.
    """

    font_ratio = NumericProperty(1)
    name = StringProperty()
    image_source = StringProperty()
    # Empty when all the athletes come from the same country
    flag_source = StringProperty()
    is_ours = BooleanProperty(False)
    # Part of the maximum height of the bar, between 0 and 1
    bar_ratio = NumericProperty(0)
    points = NumericProperty(0)
    # Light displayed when the bar stops
    flash = NumericProperty(0)
    medal_source = StringProperty()
    medal_opacity = NumericProperty(0)
    # Distance between the medal and its final place, compared to its height
    medal_offset = NumericProperty(0)
    # Position of our athlete, if there is not any medal
    position_text = StringProperty()

    # Computed in the kv file
    main_color = ColorProperty()
    portrait_size = NumericProperty(0)
    bar_y = NumericProperty(0)
    max_bar_height = NumericProperty(0)
    bar_top = NumericProperty(0)


class CompetitionAnimation(ModalView):
    """
    Bars of points climbing until they stop one after the other, before the medals are given.

    A first touch displays the results immediately, and a second one closes the animation.
    """

    # The notifications wait for the end
    is_animation = True
    font_ratio = NumericProperty(1)
    title = StringProperty()
    subtitle = StringProperty()
    sport_id = StringProperty()
    arena_image = StringProperty()
    result_text = StringProperty()
    is_podium = BooleanProperty(False)
    hint_text = StringProperty()
    # Text of the button skipping the other competitions, empty if there is not any
    skip_text = StringProperty()
    result_opacity = NumericProperty(0)

    def __init__(
            self, list_competitors: list[dict], on_finish: Callable, on_skip: Callable = None,
            **kwargs) -> None:
        """
        Parameters
        ----------
        list_competitors : list[dict]
            Athletes in the order of the columns, with their "name", their "flag", a function
            "get_image" to create their portrait, their "points", their final "position",
            its "position_text", and whether the athlete "is_ours".
        on_finish : Callable
            Function called once the user has seen the results.
        on_skip : Callable, optional (default is None)
            Function called instead of the previous one with the button to skip the others.
        """
        super().__init__(**kwargs)
        self.on_finish = on_finish
        self.on_skip = on_skip
        self.list_competitors = list_competitors
        self.is_finished = False
        # Number of medals already given
        self.number_medals = 0
        self.is_result_displayed = False
        self.time = 0.

        points = [competitor["points"] for competitor in list_competitors]
        self.min_points = min(points)
        self.max_points = max(points)
        self.columns = []
        for competitor in list_competitors:
            column = CompetitionColumn(
                font_ratio=self.font_ratio,
                name=competitor["name"],
                flag_source=competitor["flag"],
                is_ours=competitor["is_ours"],
                size_hint=(1 / len(list_competitors), 1))
            self.columns.append(column)
            self.ids.columns.add_widget(column)

    ### Points and heights ###

    def get_final_height(self, points: int) -> float:
        gap = self.max_points - self.min_points
        if gap == 0:
            return 1
        return MIN_HEIGHT + (1 - MIN_HEIGHT) * (points - self.min_points) / gap

    def get_points(self, height: float) -> int:
        """
        Get the points corresponding to a height, with the same scale for all the bars.
        """
        if height <= MIN_HEIGHT:
            return int(self.min_points * height / MIN_HEIGHT)
        return int(self.min_points + (self.max_points - self.min_points) * (
            height - MIN_HEIGHT) / (1 - MIN_HEIGHT))

    ### Animation ###

    def on_open(self) -> None:
        Clock.schedule_interval(self.update, 0)

    def update(self, delay: float) -> None:
        """
        Create the portraits, then make the bars climb, and finally give the medals.
        """
        # A slow frame must not hide a part of the animation
        self.time += min(delay, 0.1)

        # The portraits are created one by one, since the ones of the rivals are new
        for column, competitor in zip(self.columns, self.list_competitors):
            if column.image_source == "":
                column.image_source = competitor["get_image"]()
                return

        time_climb = self.time - INTRODUCTION_DURATION
        if time_climb < 0:
            return
        is_climbing = time_climb < START_DURATION + CLIMB_DURATION
        height = get_climb_height(time=time_climb)
        for index, (column, competitor) in enumerate(zip(self.columns, self.list_competitors)):
            final_height = self.get_final_height(points=competitor["points"])
            if column.bar_ratio >= final_height:
                continue
            wave = AMPLITUDE_WAVES * height * math.sin(2.3 * time_climb + 2.4 * index)
            column.bar_ratio = min(
                max(height + wave, column.bar_ratio), final_height) if is_climbing else final_height
            if column.bar_ratio >= final_height:
                self.stop_bar(column=column, points=competitor["points"])
            else:
                column.points = self.get_points(height=column.bar_ratio)
        if is_climbing:
            return

        time_medals = time_climb - START_DURATION - CLIMB_DURATION
        if self.number_medals < len(TYPES_MEDALS):
            if time_medals >= MEDALS_TIMES[self.number_medals]:
                self.give_medal(position=len(TYPES_MEDALS) - self.number_medals)
        elif time_medals >= RESULT_TIME:
            self.display_result()

    def stop_bar(self, column: CompetitionColumn, points: int) -> None:
        column.points = points
        column.flash = 0.8
        Animation(flash=0, duration=0.5).start(column)
        play_effect("score" if column.is_ours else "click")

    def give_medal(self, position: int, is_animated: bool = True) -> None:
        """
        Drop a medal on the bar of the athlete at this position.
        """
        self.number_medals += 1
        type_medal = TYPES_MEDALS[position - 1]
        for column, competitor in zip(self.columns, self.list_competitors):
            if competitor["position"] == position:
                column.medal_source = PATH_MEDALS_IMAGES + type_medal + ".png"
                if is_animated:
                    column.medal_offset = 2.5
                    Animation(
                        medal_offset=0, duration=MEDAL_DURATION, transition="out_bounce"
                    ).start(column)
                    Animation(medal_opacity=1, duration=0.15).start(column)
                    play_effect(f"medal_{type_medal}")
                else:
                    column.medal_opacity = 1

    def display_result(self) -> None:
        """
        Highlight the podium, and display the position of our athlete.
        """
        Clock.unschedule(self.update)
        self.is_result_displayed = True
        for column, competitor in zip(self.columns, self.list_competitors):
            if competitor["position"] > len(TYPES_MEDALS):
                if column.is_ours:
                    column.position_text = competitor["position_text"]
                else:
                    Animation(opacity=0.45, duration=0.4).start(column)
        Animation(result_opacity=1, duration=0.3).start(self)
        play_effect("victory" if self.is_podium else "defeat")

    def show_everything(self) -> None:
        """
        Go directly to the end of the animation.
        """
        for column, competitor in zip(self.columns, self.list_competitors):
            Animation.cancel_all(column)
            column.image_source = column.image_source or competitor["get_image"]()
            column.bar_ratio = self.get_final_height(points=competitor["points"])
            column.points = competitor["points"]
            column.flash = 0
            column.medal_offset = 0
            if column.medal_source != "":
                column.medal_opacity = 1
        while self.number_medals < len(TYPES_MEDALS):
            self.give_medal(position=len(TYPES_MEDALS) - self.number_medals, is_animated=False)
        self.display_result()

    ### Interactions ###

    def on_touch_down(self, touch) -> bool:
        if self.skip_text != "" and self.ids.skip_button.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self.press_back()
        return True

    def press_back(self) -> None:
        if self.is_result_displayed:
            self.finish(function=self.on_finish)
        else:
            self.show_everything()

    def skip(self) -> None:
        self.finish(function=self.on_skip)

    def finish(self, function: Callable) -> None:
        if self.is_finished:
            return
        self.is_finished = True
        Clock.unschedule(self.update)
        self.dismiss()
        function()
