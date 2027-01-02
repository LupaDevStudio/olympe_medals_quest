"""
Create the fonts of the game, by adding the coin of Elysia to Oxanium.

The symbol of the elys replaces the generic sign of the currencies "¤", so that it can be written
in any text. The license of Oxanium does not allow a modified version to keep its name.

Launch it from the root folder with `python design/fonts/generate_fonts.py`, after
`pip install fonttools skia-pathops`.
"""

###############
### Imports ###
###############

### Python imports ###

import math
from pathlib import Path

### Dependencies ###

import pathops
from fontTools.misc.transform import Transform
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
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
# Precision of the conversion of the curves, in units of the font
MAX_ERROR = 0.5

# Coin on a grid of 100 x 100, with the top at 0, as in design/icons/generate_icons.py
CENTER = 50
RADIUS_COIN, RADIUS_INSIDE, RADIUS_HUB = 47, 39, 5
# Two curves for each blade of the propeller, from the center
BLADE = [
    ((34.6, 45.8), (27.6, 24.8), (44.4, 17.1)),
    ((61.2, 15), (66.8, 33.2), (50, 50))
]
NUMBER_BLADES = 3
# Distance of the control points to draw a quarter of circle
RATIO_CIRCLE = 0.5523

#################
### Functions ###
#################


def draw_disc(radius: float) -> pathops.Path:
    path = pathops.Path()
    pen = path.getPen()
    control = radius * RATIO_CIRCLE
    points = [(0, -radius), (radius, 0), (0, radius), (-radius, 0)]
    pen.moveTo((CENTER, CENTER - radius))
    for index, (x, y) in enumerate(points):
        next_x, next_y = points[(index + 1) % len(points)]
        # The tangents are perpendicular to the radius
        pen.curveTo(*[(CENTER + point_x, CENTER + point_y) for point_x, point_y in (
            (x - y * control / radius, y + x * control / radius),
            (next_x + next_y * control / radius, next_y - next_x * control / radius),
            (next_x, next_y))])
    pen.closePath()
    return path


def draw_blade(angle: float) -> pathops.Path:
    path = pathops.Path()
    pen = TransformPen(path.getPen(), Transform().translate(CENTER, CENTER).rotate(
        angle).translate(-CENTER, -CENTER))
    pen.moveTo(BLADE[-1][-1])
    for curve in BLADE:
        pen.curveTo(*curve)
    pen.closePath()
    return path


def draw_coin(font: TTFont) -> None:
    """
    Replace the glyph of the currency by a coin with a propeller.
    """
    propeller = pathops.Path()
    for index in range(NUMBER_BLADES):
        propeller = pathops.op(
            propeller, draw_blade(angle=2 * math.pi * index / NUMBER_BLADES),
            pathops.PathOp.UNION)
    coin = pathops.op(
        draw_disc(RADIUS_COIN), draw_disc(RADIUS_INSIDE), pathops.PathOp.DIFFERENCE)
    coin = pathops.op(coin, propeller, pathops.PathOp.UNION)
    coin = pathops.op(coin, draw_disc(RADIUS_HUB), pathops.PathOp.DIFFERENCE)

    height = font["OS/2"].sCapHeight
    radius = RATIO_DIAMETER * height / 2
    scale = radius / RADIUS_COIN
    pen = TTGlyphPen(None)
    coin.draw(TransformPen(
        Cu2QuPen(pen, max_err=MAX_ERROR, reverse_direction=False),
        # The vertical axis of the fonts goes up
        (scale, 0, 0, -scale, radius + MARGIN - CENTER * scale, height / 2 + CENTER * scale)))

    glyph_name = font.getBestCmap()[ord(SYMBOL)]
    glyph = pen.glyph()
    font["glyf"][glyph_name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][glyph_name] = (round(2 * (radius + MARGIN)), glyph.xMin)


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
