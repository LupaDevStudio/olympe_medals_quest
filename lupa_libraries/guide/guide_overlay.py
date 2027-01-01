"""
Module of the dark layer hiding everything except the widgets to use.
"""

###############
### Imports ###
###############

### Python imports ###

from math import pi, sin

### Kivy imports ###

from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import (
    Color,
    InstructionGroup,
    Line,
    Rectangle,
    RoundedRectangle
)

### Local imports ###

from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    RADIUS,
    RADIUS_CARD
)
from tools.path import (
    PATH_CHARACTERS_IMAGES,
    PATH_TEXT_FONT
)

#################
### Constants ###
#################

DARKNESS = (0.02, 0.04, 0.07, 0.74)
# Space around the widgets to use, and between them and the message
HOLE_MARGIN = 4
# Space between the instructions and the help below
HELP_GAP = 6
MESSAGE_GAP = 16
MESSAGE_PADDING = 12
PORTRAIT_SIZE = 56
MESSAGE_WIDTH = 0.9
# Duration of a pulsation of the border, in seconds
PULSE_DURATION = 1.1

#################
### Functions ###
#################

# Left, bottom, right and top, in pixels
Box = tuple[float, float, float, float]


def get_dark_boxes(holes: list[Box], width: float, height: float) -> list[Box]:
    """
    Cut a screen into rectangles covering everything except some holes.

    Parameters
    ----------
    holes : list[Box]
        Parts of the screen to keep visible.
    width, height : float
        Size of the screen.

    Returns
    -------
    list[Box]
        Rectangles to darken, which do not overlap.
    """
    limits = sorted({0, height, *(y for hole in holes for y in (hole[1], hole[3]))})
    boxes = []
    for bottom, top in zip(limits[:-1], limits[1:]):
        x = 0
        for hole in sorted(hole for hole in holes if hole[1] <= bottom and hole[3] >= top):
            if hole[0] > x:
                boxes.append((x, bottom, hole[0], top))
            x = max(x, hole[2])
        if x < width:
            boxes.append((x, bottom, width, top))
    return boxes


def get_message_y(holes: list[Box], message_height: float, height: float, gap: float) -> float:
    """
    Find where to display the message, without hiding the widgets to use if possible.
    """
    bottom, top = min(hole[1] for hole in holes), max(hole[3] for hole in holes)
    # Near the widgets, on the side with more space
    y = top + gap if height - top >= bottom else bottom - gap - message_height
    return max(gap, min(y, height - message_height - gap))

###############
### Classes ###
###############


class GuideOverlay:
    """
    Layer drawn above all the widgets of the window, even the popups.
    """

    def __init__(self) -> None:
        self.group = InstructionGroup()
        self.border_color: Color | None = None
        self.is_displayed = False
        self.holes: list[Box] = []
        self.content: tuple | None = None

    def show(
            self, holes: list[Box], message: str, character_id: str, font_ratio: float,
            help_text: str = "") -> None:
        """
        Display the layer, which is only drawn again if something has changed.

        Parameters
        ----------
        holes : list[Box]
            Position of the widgets to use.
        message : str
            Instructions.
        character_id : str
            Character giving the instructions.
        font_ratio : float
            Ratio of the sizes on this screen.
        help_text : str, optional
            Text displayed below the instructions, by default "".
        """
        margin = HOLE_MARGIN * font_ratio
        holes = [
            (max(left - margin, 0), max(bottom - margin, 0),
             min(right + margin, Window.width), min(top + margin, Window.height))
            for left, bottom, right, top in holes]
        content = (
            [tuple(round(value) for value in hole) for hole in holes], message, character_id,
            help_text, Window.size)
        if content != self.content:
            self.content = content
            self.holes = holes
            self.draw(
                message=message, character_id=character_id, font_ratio=font_ratio,
                help_text=help_text)
        if not self.is_displayed:
            # Everything added to the window later is still below
            Window.canvas.after.add(self.group)
            self.is_displayed = True
        self.border_color.a = 0.6 + 0.4 * sin(2 * pi * Clock.get_time() / PULSE_DURATION)

    def hide(self) -> None:
        if self.is_displayed:
            Window.canvas.after.remove(self.group)
            self.is_displayed = False
            self.content = None

    def is_allowed(self, x: float, y: float) -> bool:
        """
        Check whether a position can be touched.
        """
        return any(
            left <= x <= right and bottom <= y <= top for left, bottom, right, top in self.holes)

    def draw(
            self, message: str, character_id: str, font_ratio: float, help_text: str) -> None:
        self.group.clear()
        self.group.add(Color(*DARKNESS))
        for left, bottom, right, top in get_dark_boxes(
                holes=self.holes, width=Window.width, height=Window.height):
            self.group.add(Rectangle(pos=(left, bottom), size=(right - left, top - bottom)))

        # Border of the widgets to use
        self.border_color = Color(*COLORS.gold)
        self.group.add(self.border_color)
        for left, bottom, right, top in self.holes:
            self.group.add(Line(
                rounded_rectangle=(
                    left, bottom, right - left, top - bottom, RADIUS * font_ratio),
                width=2 * font_ratio))
        self.draw_message(
            message=message, character_id=character_id, font_ratio=font_ratio,
            help_text=help_text)

    def draw_message(
            self, message: str, character_id: str, font_ratio: float, help_text: str) -> None:
        padding, portrait = MESSAGE_PADDING * font_ratio, PORTRAIT_SIZE * font_ratio
        width = MESSAGE_WIDTH * Window.width
        label = CoreLabel(
            text=message, font_name=PATH_TEXT_FONT, font_size=FONTS_SIZES.label * font_ratio,
            text_size=(width - portrait - 3 * padding, None), halign="left")
        label.refresh()
        list_textures = [(COLORS.white, label.texture)]
        if help_text != "":
            help_label = CoreLabel(
                text=help_text, font_name=PATH_TEXT_FONT,
                font_size=FONTS_SIZES.small_label * font_ratio)
            help_label.refresh()
            list_textures.append((COLORS.gray_text, help_label.texture))
        gap = HELP_GAP * font_ratio
        text_height = sum(texture.height + gap for _, texture in list_textures) - gap

        height = max(text_height, portrait) + 2 * padding
        x = (Window.width - width) / 2
        y = get_message_y(
            holes=self.holes, message_height=height, height=Window.height,
            gap=MESSAGE_GAP * font_ratio)
        radius = [RADIUS_CARD * font_ratio]
        self.group.add(Color(*COLORS.popup))
        self.group.add(RoundedRectangle(pos=(x, y), size=(width, height), radius=radius))
        self.group.add(Color(*COLORS.portrait))
        portrait_pos = (x + padding, y + (height - portrait) / 2)
        self.group.add(RoundedRectangle(
            pos=portrait_pos, size=(portrait, portrait), radius=[RADIUS * font_ratio]))
        self.group.add(Color(1, 1, 1, 1))
        self.group.add(RoundedRectangle(
            pos=portrait_pos, size=(portrait, portrait), radius=[RADIUS * font_ratio],
            source=f"{PATH_CHARACTERS_IMAGES}{character_id}/neutral.png"))
        y_text = y + (height + text_height) / 2
        for color, texture in list_textures:
            y_text -= texture.height
            self.group.add(Color(*color))
            self.group.add(Rectangle(
                texture=texture, size=texture.size, pos=(x + portrait + 2 * padding, y_text)))
            y_text -= gap
        self.group.add(Color(*COLORS.gold))
        self.group.add(Line(
            rounded_rectangle=(x, y, width, height, radius[0]), width=font_ratio))
