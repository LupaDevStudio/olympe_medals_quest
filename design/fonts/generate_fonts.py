"""
Create the fonts of the game, by adding the coin of Elysia to Oxanium.

The symbol of the elys replaces the generic sign of the currencies "¤", so that it can be written
in any text. The license of Oxanium does not allow a modified version to keep its name.

Launch it from the root folder with `python design/fonts/generate_fonts.py`, after
`pip install fonttools`.
"""

###############
### Imports ###
###############

### Python imports ###

import math
from pathlib import Path

### Dependencies ###

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

#################
### Constants ###
#################

PATH_FONTS = Path(__file__).resolve().parents[2] / "resources" / "fonts"
WEIGHTS = ("Bold", "ExtraBold")
OLD_NAME, NEW_NAME = "Oxanium", "Elysia Sans"
SYMBOL = "¤"

# Coin, compared to the height of the capital letters
RATIO_DIAMETER = 1.16
# Space on each side of the coin
MARGIN = 45
# Control points of a circle made of 8 quadratic curves
NUMBER_CURVES = 8

# Letter in the middle of the coin, on a grid of 100 x 100 with the top at 0. Each corner has the
# radius of its rounding
LETTER = [
    ((31, 24), 9), ((69, 24), 5), ((69, 35), 5), ((43, 35), 2), ((43, 44.5), 2), ((64, 44.5), 5),
    ((64, 55.5), 5), ((43, 55.5), 2), ((43, 65), 2), ((69, 65), 5), ((69, 76), 5), ((31, 76), 9)
]

#################
### Functions ###
#################


def get_rounded_corners() -> list[tuple[tuple, tuple, tuple]]:
    """
    Get the beginning, the control point and the end of the curve of each corner of the letter.
    """
    corners = []
    for index, (corner, radius) in enumerate(LETTER):
        points = []
        for neighbour, _ in (LETTER[index - 1], LETTER[(index + 1) % len(LETTER)]):
            length = abs(neighbour[0] - corner[0]) + abs(neighbour[1] - corner[1])
            points.append(tuple(
                corner[axis] + (neighbour[axis] - corner[axis]) * radius / length
                for axis in (0, 1)))
        corners.append((points[0], corner, points[1]))
    return corners


def draw_coin(font: TTFont) -> None:
    """
    Replace the glyph of the currency by a coin.
    """
    height = font["OS/2"].sCapHeight
    radius = RATIO_DIAMETER * height / 2
    center_x, center_y = radius + MARGIN, height / 2
    glyph_name = font.getBestCmap()[ord(SYMBOL)]
    pen = TTGlyphPen(None)

    def get_circle_point(position: float, distance: float) -> tuple[int, int]:
        angle = 2 * math.pi * position / NUMBER_CURVES
        return (
            round(center_x + distance * math.sin(angle)),
            round(center_y + distance * math.cos(angle)))

    # The filled part is drawn clockwise, and the hole counterclockwise
    pen.moveTo(get_circle_point(0, radius))
    for index in range(NUMBER_CURVES):
        pen.qCurveTo(
            get_circle_point(index + 0.5, radius / math.cos(math.pi / NUMBER_CURVES)),
            get_circle_point(index + 1, radius))
    pen.closePath()

    def convert_point(point: tuple[float, float]) -> tuple[int, int]:
        return (
            round(center_x + (point[0] - 50) * radius / 46),
            round(center_y - (point[1] - 50) * radius / 46))

    corners = [
        [convert_point(point) for point in reversed(corner)]
        for corner in reversed(get_rounded_corners())]
    pen.moveTo(corners[0][0])
    for index, (begin, control, end) in enumerate(corners):
        if index > 0:
            pen.lineTo(begin)
        pen.qCurveTo(control, end)
    pen.closePath()

    glyph = pen.glyph()
    font["glyf"][glyph_name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][glyph_name] = (round(2 * center_x), glyph.xMin)


def rename_font(font: TTFont) -> None:
    for record in font["name"].names:
        # The copyright, the license and the links to the original font are kept
        if record.nameID in (1, 3, 4, 6, 16):
            new_name = NEW_NAME.replace(" ", "") if record.nameID == 6 else NEW_NAME
            record.string = record.toUnicode().replace(OLD_NAME, new_name)

#################
### Execution ###
#################

if __name__ == "__main__":
    for weight in WEIGHTS:
        new_font = TTFont(PATH_FONTS / f"{OLD_NAME}-{weight}.ttf")
        draw_coin(font=new_font)
        rename_font(font=new_font)
        # The signature is not valid anymore
        if "DSIG" in new_font:
            del new_font["DSIG"]
        new_font.save(PATH_FONTS / f"{NEW_NAME.replace(' ', '')}-{weight}.ttf")
    print(f"{len(WEIGHTS)} fonts saved")
