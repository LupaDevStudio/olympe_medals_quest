"""
Generate the icons of the sports from the poses of the animated pictograms.

Usage, from the root folder of the project:
    python design/pictograms/generate_icons.py
"""

###############
### Imports ###
###############

### Python imports ###

import sys
from pathlib import Path

### Dependencies ###

from PIL import (
    Image,
    ImageDraw
)

### Local imports ###

PROJECT_FOLDER = Path(__file__).resolve().parents[2]
# The folder is used directly, since the package tools opens the window of the game
sys.path.insert(0, str(PROJECT_FOLDER / "tools"))
from pictograms import (
    BACKGROUND,
    BLUE,
    GOLD,
    GREY,
    PICTOGRAMS,
    WHITE,
    Drawing
)

#################
### Constants ###
#################

ICONS_FOLDER = PROJECT_FOLDER / "resources" / "images" / "icons" / "sports"
ICON_SIZE = 512
# The icons are drawn larger, then reduced to have smooth borders
OVERSAMPLING = 3
# Space around the athletes, in the units of the pictograms
MARGIN = 3

DICT_COLORS = {
    WHITE: (255, 255, 255, 255),
    GREY: (140, 163, 186, 255),
    GOLD: (244, 190, 72, 255),
    BLUE: (63, 158, 183, 255),
    # The outlines are holes in the icon
    BACKGROUND: (0, 0, 0, 0)
}

# Moment of the loop which represents the best each sport, between 0 and 1
POSES = {
    "cheese-rolling": 0.4,
    "buoy-racing": 0.4,
    "treadmill-choregraphy": 0.28,
    "iron-toe": 0.02,
    "donuts-throwing": 0.52,
    "chess-boxing": 0.77,
    "hopscotch": 0.14,
    "acrobatic-cup-and-ball": 0.3,
    "zipline-bow": 0.46,
    "ladder-race": 0.1,
    "aqua-jogging": 0.4,
    "mermaid-swimming": 0.55,
    "musical-fencing": 0.29,
    "umbrella-fight": 0.2,
    "tree-throwing": 0.4,
    "jump-boxing": 0.74,
    "slackline-gym": 0.1,
    "acrobatic-bow": 0.46,
    "arc-escalation": 0.62,
    "parkour": 0.62,
    "swim-100m": 0.72,
    "dance": 0.55,
    "fencing": 0.24,
    "javelin-throwing": 0.1,
    "boxing": 0.18,
    "high-jump": 0.6,
    "gymnastics": 0.32,
    "archery": 0.46,
    "escalation": 0.1,
    "100m": 0.4
}

# Sports which cannot be recognized without their scenery
SPORTS_WITH_SCENERY = ["treadmill-choregraphy", "donuts-throwing"]

#################
### Functions ###
#################


def draw_shapes(drawing: Drawing, size: int) -> Image.Image:
    """
    Convert a pictogram to a transparent image.
    """
    image = Image.new("RGBA", (size, size), DICT_COLORS[BACKGROUND])
    draw = ImageDraw.Draw(image)
    unit = size / 100
    for kind, points, shape_size, color in drawing.shapes:
        fill = DICT_COLORS[color]
        positions = [(x * unit, y * unit) for x, y in points]
        radius = shape_size * unit if kind == "disc" else shape_size * unit / 2
        if kind == "line":
            draw.line(positions, fill=fill, width=max(1, round(2 * radius)))
        if kind in ("line", "disc"):
            for x, y in positions:
                draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)
        elif kind == "polygon":
            draw.polygon(positions, fill=fill)
        elif kind == "area":
            bottom = shape_size * unit
            draw.polygon(
                positions + [(positions[-1][0], bottom), (positions[0][0], bottom)], fill=fill)
    return image


def get_main_square(drawing: Drawing, use_scenery: bool) -> tuple[float, float, float]:
    """
    Get the square containing the athletes and their accessories.

    Parameters
    ----------
    drawing : Drawing
        Pictogram of the sport.
    use_scenery : bool
        Whether the scenery must also be in the square.

    Returns
    -------
    tuple[float, float, float]
        Left, top and size of the square, in the units of the pictogram.
    """
    list_x, list_y = [], []
    for kind, points, size, color in drawing.shapes:
        # The small details, such as the crumbs, are not important
        if color == BACKGROUND or (color == BLUE and not use_scenery) or (kind == "disc" and size < 3) or \
                (kind == "line" and size < 1.5):
            continue
        radius = {"disc": size, "line": size / 2}.get(kind, 0)
        for x, y in points:
            list_x += [x - radius, x + radius]
            list_y += [y - radius, y + radius]
    left, right = max(0, min(list_x)), min(100, max(list_x))
    top, bottom = max(0, min(list_y)), min(100, max(list_y))
    size = max(right - left, bottom - top) + 2 * MARGIN
    return (left + right - size) / 2, (top + bottom - size) / 2, size


def create_icon(sport_id: str) -> Image.Image:
    """
    Create the icon of a sport, as large as possible in its square.
    """
    function, _ = PICTOGRAMS[sport_id]
    drawing = function(POSES[sport_id])
    left, top, size = get_main_square(
        drawing, use_scenery=sport_id in SPORTS_WITH_SCENERY)
    ratio = 100 / size
    drawing.shapes = [
        (kind, [((x - left) * ratio, (y - top) * ratio) for x, y in points],
         (shape_size - top) * ratio if kind == "area" else shape_size * ratio, color)
        for kind, points, shape_size, color in drawing.shapes]
    image = draw_shapes(drawing, size=ICON_SIZE * OVERSAMPLING)
    return image.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)

#################
### Execution ###
#################


if __name__ == "__main__":
    for sport_id in PICTOGRAMS:
        create_icon(sport_id).save(ICONS_FOLDER / f"{sport_id}.png", optimize=True)
    print(f"{len(PICTOGRAMS)} icons saved")
