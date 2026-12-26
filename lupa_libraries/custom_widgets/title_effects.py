"""
Module to create the animated effects of the title screen.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd
from math import cos, pi, sin

### Kivy imports ###

from kivy.clock import Clock
from kivy.graphics import (
    Color,
    Quad
)
from kivy.properties import (
    NumericProperty
)
from kivy.uix.image import Image
from kivy.uix.widget import Widget

#################
### Constants ###
#################

### Rays ###

# Degrees per second
SPEED_RAYS = 5
FPS_RAYS = 60

### Confetti ###

NUMBER_CONFETTI = 34
FPS_CONFETTI = 30
COLORS_CONFETTI = [
    (1, 0.8, 0.3), (1, 0.93, 0.68), (0.2, 0.67, 0.85), (0.93, 0.36, 0.4), (1, 1, 1)]
# Minimum and maximum sizes, in pixels before the application of the font ratio
SIZES_CONFETTI = (4, 9)
# Part of the height of the screen crossed each second
SPEEDS_CONFETTI = (0.05, 0.13)

###############
### Classes ###
###############


class TitleRays(Image):
    """
    Rays of light turning around the center of the widget.
    """

    angle = NumericProperty(0)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.event = None

    def start(self) -> None:
        self.stop()
        self.event = Clock.schedule_interval(self.rotate, 1 / FPS_RAYS)

    def stop(self) -> None:
        if self.event is not None:
            self.event.cancel()
            self.event = None

    def rotate(self, dt: float) -> None:
        self.angle = (self.angle + SPEED_RAYS * dt) % 360


class TitleConfetti(Widget):
    """
    Confetti falling slowly on the whole widget.
    """

    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.event = None
        self.time = 0
        self.list_confetti: list[dict] = []
        with self.canvas:
            for _ in range(NUMBER_CONFETTI):
                Color(*rd.choice(COLORS_CONFETTI), rd.uniform(0.55, 0.95))
                self.list_confetti.append({
                    "quad": Quad(points=(0,) * 8),
                    "x": rd.random(),
                    "y": rd.random(),
                    "size": rd.uniform(*SIZES_CONFETTI),
                    "speed": rd.uniform(*SPEEDS_CONFETTI),
                    "phase": rd.uniform(0, 2 * pi),
                    "spin": rd.uniform(1.5, 4)
                })

    def start(self) -> None:
        self.stop()
        self.event = Clock.schedule_interval(self.fall, 1 / FPS_CONFETTI)

    def stop(self) -> None:
        if self.event is not None:
            self.event.cancel()
            self.event = None

    def fall(self, dt: float) -> None:
        """
        Move all the confetti, those reaching the bottom coming back at the top.
        """
        self.time += dt
        for confetti in self.list_confetti:
            confetti["y"] -= confetti["speed"] * dt
            if confetti["y"] < -0.03:
                confetti["x"], confetti["y"] = rd.random(), 1.03
            turn = confetti["phase"] + confetti["spin"] * self.time
            x = self.x + self.width * (confetti["x"] + 0.02 * sin(0.7 * turn))
            y = self.y + self.height * confetti["y"]

            # The paper turns on itself, thus its apparent height changes
            length = confetti["size"] * self.font_ratio
            half_height = 0.32 * length + 0.55 * length * abs(cos(turn))
            tilt = 0.6 * sin(0.5 * turn)
            along = (0.6 * length * cos(tilt), 0.6 * length * sin(tilt))
            across = (-half_height * sin(tilt), half_height * cos(tilt))
            confetti["quad"].points = (
                x - along[0] - across[0], y - along[1] - across[1],
                x + along[0] - across[0], y + along[1] - across[1],
                x + along[0] + across[0], y + along[1] + across[1],
                x - along[0] + across[0], y - along[1] + across[1])
