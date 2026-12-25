"""
Module to create an animated pictogram of a sport.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.clock import Clock
from kivy.graphics import (
    Color,
    Ellipse,
    InstructionGroup,
    Line,
    Mesh,
    RoundedRectangle
)
from kivy.properties import (
    BooleanProperty,
    ColorProperty,
    NumericProperty,
    StringProperty
)
from kivy.uix.stencilview import StencilView

### Local imports ###

from tools.graphics import (
    COLORS,
    RADIUS_CARD
)
from tools.pictograms import (
    BACKGROUND,
    BLUE,
    GOLD,
    GREY,
    WHITE,
    get_pictogram
)

#################
### Constants ###
#################

FRAMES_PER_SECOND = 30
DICT_COLORS = {
    WHITE: COLORS.white,
    GREY: (0.55, 0.64, 0.73, 1),
    GOLD: COLORS.gold,
    BLUE: COLORS.light_blue_olympe
}

#############
### Class ###
#############


class Pictogram(StencilView):
    """
    Athlete practising a sport in a loop, drawn in the largest possible square.
    """

    sport_id = StringProperty()
    is_animated = BooleanProperty(True)
    # It must be opaque, since it is also used for the outlines
    background_color = ColorProperty(COLORS.dark_blue)
    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.time = 0
        self.drawing = InstructionGroup()
        self.canvas.add(self.drawing)
        self.bind(
            sport_id=self.restart, pos=self.draw, size=self.draw, background_color=self.draw,
            parent=self.update_clock, is_animated=self.update_clock)
        self.update_clock()
        self.draw()

    def restart(self, *_) -> None:
        self.time = 0
        self.draw()

    def update_clock(self, *_) -> None:
        """
        Animate the pictogram only when it is in another widget.
        """
        Clock.unschedule(self.animate)
        if self.is_animated and self.parent is not None:
            Clock.schedule_interval(self.animate, 1 / FRAMES_PER_SECOND)

    def animate(self, delay: float) -> None:
        # The other screens are not displayed
        if self.get_root_window() is None:
            return
        self.time += delay
        self.draw()

    def draw(self, *_) -> None:
        """
        Draw the pictogram at the current moment.
        """
        self.drawing.clear()
        if self.sport_id == "" or min(self.size) <= 0:
            return
        self.drawing.add(Color(*self.background_color))
        self.drawing.add(RoundedRectangle(
            pos=self.pos, size=self.size, radius=[RADIUS_CARD * self.font_ratio]))

        unit = min(self.size) / 100
        left = self.center_x - 50 * unit
        top = self.center_y + 50 * unit
        current_color = None
        for kind, points, size, color in get_pictogram(self.sport_id, self.time).shapes:
            if color != current_color:
                self.drawing.add(Color(*(
                    self.background_color if color == BACKGROUND else DICT_COLORS[color])))
                current_color = color
            positions = [(left + x * unit, top - y * unit) for x, y in points]
            self.drawing.add(self.create_shape(
                kind=kind, positions=positions, size=size * unit, bottom=top - size * unit))

    @staticmethod
    def create_shape(
            kind: str, positions: list[tuple[float, float]], size: float,
            bottom: float) -> Line | Ellipse | Mesh:
        """
        Convert a shape of a pictogram to an instruction of Kivy.

        Parameters
        ----------
        kind : str
            Type of the shape.
        positions : list[tuple[float, float]]
            Points on the screen.
        size : float
            Width of a line or radius of a disc.
        bottom : float
            Height of the bottom of an area.

        Returns
        -------
        Line | Ellipse | Mesh
            Instruction to add in a canvas.
        """
        if kind == "line":
            return Line(
                points=[value for position in positions for value in position],
                width=max(0.5, size / 2), cap="round", joint="round", cap_precision=6,
                joint_precision=6)
        if kind == "disc":
            x, y = positions[0]
            return Ellipse(pos=(x - size, y - size), size=(2 * size, 2 * size), segments=36)

        vertices = []
        for x, y in positions:
            vertices += [x, y, 0, 0]
            if kind == "area":
                vertices += [x, bottom, 0, 0]
        return Mesh(
            vertices=vertices, indices=list(range(len(vertices) // 4)),
            mode="triangle_strip" if kind == "area" else "triangle_fan")
