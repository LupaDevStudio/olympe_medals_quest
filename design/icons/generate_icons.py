"""
Draw the icons of the interface.

All the icons are described here as vector shapes on a grid of 100 x 100, with the same style: thick
rounded shapes, the main part being opaque and the secondary part being half transparent. They stay
readable when they are very small, and the game can still color them.

Launch it from the root folder with `python design/icons/generate_icons.py`, after
`pip install resvg-py`.
"""

###############
### Imports ###
###############

### Python imports ###

import io
import math
from pathlib import Path

### Dependencies ###

import numpy as np
import resvg_py
from PIL import Image

#################
### Constants ###
#################

PATH_EXPORT = Path(__file__).resolve().parents[2] / "resources" / "images" / "icons"
# The drawings are twice bigger than the export, which stays small to be reduced smoothly in game
DRAWING_SIZE = 512
EXPORT_SIZE = 256

RED = (226, 48, 56, 255)

SEAGULL = "M4 38 C18 12 40 14 50 40 C60 14 82 12 96 38 C80 28 64 36 50 64 C36 36 20 28 4 38Z"

# Opacities of the layers
MAIN = 1
SECOND = 0.45
CUT = 0

#################
### Functions ###
#################

### Shapes ###


def fill(path: str, rounding: float = 0) -> str:
    """
    Get a filled path, whose corners are rounded by a thick line.
    """
    return f'<path d="{path}" fill="white" stroke="white" stroke-width="{rounding}" ' \
        'stroke-linejoin="round" fill-rule="evenodd"/>'


def line(path: str, width: float = 8) -> str:
    return f'<path d="{path}" fill="none" stroke="white" stroke-width="{width}" ' \
        'stroke-linecap="round" stroke-linejoin="round"/>'


def disc(x: float, y: float, radius: float) -> str:
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="white"/>'


def ring(x: float, y: float, radius: float, width: float = 8) -> str:
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="white" ' \
        f'stroke-width="{width}"/>'


def ellipse(x: float, y: float, radius_x: float, radius_y: float) -> str:
    return f'<ellipse cx="{x}" cy="{y}" rx="{radius_x}" ry="{radius_y}" fill="white"/>'


def box(x: float, y: float, width: float, height: float, radius: float = 0) -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="white"/>'


def star(x: float, y: float, radius: float, rounding: float = 3) -> str:
    points = []
    for index in range(10):
        distance = radius if index % 2 == 0 else radius * 0.48
        angle = math.pi * index / 5
        points.append(f"{x + distance*math.sin(angle):.2f} {y - distance*math.cos(angle):.2f}")
    return fill("M" + " L".join(points) + "Z", rounding=rounding)


def gear(x: float, y: float, radius: float, depth: float, number_teeth: int = 8) -> str:
    points = []
    for index in range(number_teeth):
        center = 2 * math.pi * index / number_teeth
        for shift, distance in (
                (-0.27, radius - depth), (-0.17, radius), (0.17, radius), (0.27, radius - depth)):
            angle = center + shift * 2 * math.pi / number_teeth
            points.append(
                f"{x + distance*math.sin(angle):.2f} {y - distance*math.cos(angle):.2f}")
    return fill("M" + " L".join(points) + "Z", rounding=6)


def rotate(shapes: str, angle: float) -> str:
    return f'<g transform="rotate({angle} 50 50)">{shapes}</g>'

def draw_medal(shapes: str) -> list[tuple]:
    """
    Get the layers of a medal with some shapes in the middle, instead of the star.
    """
    return [
        (SECOND, fill("M16 7 H36 L56 42 L40 50Z", 4) + fill("M84 7 H64 L44 42 L60 50Z", 4)),
        (MAIN, disc(50, 66, 29), 4),
        (CUT, shapes)
    ]

### Drawing ###


def render(shapes: str) -> np.ndarray:
    """
    Get the opacity of each pixel of some shapes, between 0 and 1.
    """
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" ' \
        f'width="{DRAWING_SIZE}" height="{DRAWING_SIZE}">{shapes}</svg>'
    image = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg))))
    return np.asarray(image.convert("RGBA"), dtype=float)[..., 3] / 255


def dilate(mask: np.ndarray, margin: float) -> np.ndarray:
    """
    Enlarge some shapes in all the directions.
    """
    result = mask.copy()
    distance = margin * DRAWING_SIZE / 100
    padding = math.ceil(distance)
    padded = np.pad(mask, padding)
    height, width = mask.shape
    for index in range(32):
        angle = 2 * math.pi * index / 32
        x = padding + round(distance * math.cos(angle))
        y = padding + round(distance * math.sin(angle))
        result = np.maximum(result, padded[y:y + height, x:x + width])
    return result


def draw_icon(layers: list[tuple]) -> Image.Image:
    """
    Draw an icon.

    Parameters
    ----------
    layers : list[tuple]
        Opacity and shapes of each layer, from the back to the front, and optionally the margin
        left around the shapes to separate them from the previous layers.

    Returns
    -------
    Image.Image
        White icon with a transparent background.
    """
    alpha = np.zeros((DRAWING_SIZE, DRAWING_SIZE))
    for opacity, shapes, *margins in layers:
        mask = render(shapes=shapes)
        hidden = dilate(mask=mask, margin=margins[0]) if margins else mask
        alpha = np.maximum(alpha * (1 - hidden), mask * opacity) if margins else \
            alpha * (1 - mask) + mask * opacity
    # Only the opacity is resized, to keep a white border
    alpha = Image.fromarray(np.uint8(np.round(255 * alpha))).resize(
        (EXPORT_SIZE, EXPORT_SIZE), Image.LANCZOS)
    icon = Image.new("RGBA", (EXPORT_SIZE, EXPORT_SIZE), (255, 255, 255, 0))
    icon.putalpha(alpha)
    return icon


def draw_cross() -> Image.Image:
    """
    Draw the red and white cross of the injured athletes, with the wide arms of a pharmacy sign.
    """
    # The white border keeps the cross visible on all the portraits
    path = "M28 5 H72 V28 H95 V72 H72 V95 H28 V72 H5 V28 H28Z"
    inner_path = "M33 10 H67 V33 H90 V67 H67 V90 H33 V67 H10 V33 H33Z"
    border = draw_icon(layers=[(MAIN, fill(path, 8))])
    cross = Image.new("RGBA", border.size, RED)
    border.paste(cross, mask=draw_icon(layers=[(MAIN, fill(inner_path, 5))]).getchannel("A"))
    return border

#############
### Icons ###
#############


ICONS: dict[str, list[tuple]] = {

    ### Menus ###

    "home": [
        (MAIN, fill("M20 48 L50 22 L80 48 V83 Q80 92 71 92 H29 Q20 92 20 83Z")),
        (MAIN, line("M9 49 L50 13 L91 49", 11), 4.5),
        (CUT, fill("M40 95 V72 Q40 62 50 62 Q60 62 60 72 V95Z"))
    ],
    "team": [
        (SECOND, disc(20, 40, 11) + disc(80, 40, 11) +
         fill("M4 82 V74 C4 62 11 56 20 56 C29 56 36 62 36 74 V82 Q36 86 32 86 H8 Q4 86 4 82Z") +
         fill("M64 82 V74 C64 62 71 56 80 56 C89 56 96 62 96 74 V82 Q96 86 92 86 H68 Q64 86 64 82Z")),
        (MAIN, disc(50, 28, 16) +
         fill("M25 84 V76 C25 59 36 50 50 50 C64 50 75 59 75 76 V84 Q75 90 69 90 H31 Q25 90 25 84Z"), 4)
    ],
    "sports_menu": [
        (SECOND, line("M8 22 H28 M4 38 H20 M8 54 H22", 7)),
        (MAIN, disc(69, 14, 10) + line("M57 34 L47 56", 15) +
         line("M58 32 L71 45 L87 40", 9) + line("M54 31 L39 30 L31 44", 9) +
         line("M48 57 L65 67 L60 89", 10.5) + line("M46 58 L36 76 L14 80", 10.5), 4)
    ],
    "sports_complex": [
        (SECOND, ellipse(50, 46, 44, 18)),
        (CUT, ellipse(50, 46, 27, 9)),
        (MAIN, line("M50 44 V8", 6) + fill("M52 8 L72 14 L52 21Z", 4), 3),
        (MAIN, fill("M6 54 C12 66 30 71 50 71 C70 71 88 66 94 54 V78 C90 89 70 94 50 94 "
                    "C30 94 10 89 6 78Z"), 4),
        (CUT, fill("M42 95 V84 Q42 78 50 78 Q58 78 58 84 V95Z") +
         line("M22 76 V82 M78 76 V82", 7))
    ],
    "objectives": [
        (MAIN, ring(45, 55, 34, 9)),
        (SECOND, disc(45, 55, 22)),
        (MAIN, line("M45 55 L78 22", 7.5) + fill("M75 25 V14 L86 4 L88 12 L96 14 L86 25Z", 4), 4),
        (MAIN, disc(45, 55, 8))
    ],
    "recruit": [
        (MAIN, disc(37, 27, 19) +
         fill("M6 83 V77 C6 61 21 52 37 52 C53 52 68 61 68 77 V83 Q68 91 60 91 H14 Q6 91 6 83Z")),
        (MAIN, line("M78 28 V58 M63 43 H93", 11), 5)
    ],
    "medals": [
        (SECOND, fill("M16 7 H36 L56 42 L40 50Z", 4) + fill("M84 7 H64 L44 42 L60 50Z", 4)),
        (MAIN, disc(50, 66, 29), 4),
        (CUT, star(50, 66, 16))
    ],
    "achievements": [
        (SECOND, line("M26 20 H12 V27 C12 41 20 48 32 49", 8) +
         line("M74 20 H88 V27 C88 41 80 48 68 49", 8)),
        (MAIN, fill("M29 6 H71 Q78 6 78 13 V34 C78 52 66 63 50 63 C34 63 22 52 22 34 V13 "
                    "Q22 6 29 6Z"), 4),
        (MAIN, box(44, 58, 12, 22) + box(27, 78, 46, 15, 6)),
        (CUT, star(50, 33, 15))
    ],
    "settings": [
        (MAIN, gear(50, 50, 44, 12)),
        (CUT, disc(50, 50, 16))
    ],
    "tutorial": [
        (MAIN, disc(50, 17, 11) + line("M39 42 H52 V84 M35 85 H68", 14))
    ],
    "calendar": [
        (SECOND, box(9, 15, 82, 78, 13)),
        (MAIN, fill("M9 41 V28 Q9 15 22 15 H78 Q91 15 91 28 V41Z")),
        (MAIN, line("M31 8 V24 M69 8 V24", 8.5), 4),
        (MAIN, "".join(box(x, y, 12, 11, 4) for x in (22, 44, 66) for y in (52, 71)))
    ],
    "shop": [
        (MAIN, line("M7 12 H19 L31 64 H78", 8) + fill("M28 28 H90 L82 53 H34Z", 7)),
        (SECOND, disc(38, 84, 8.5) + disc(72, 84, 8.5))
    ],
    "dev_mode": [
        (SECOND, box(6, 12, 88, 76, 12)),
        (MAIN, fill("M6 34 V24 Q6 12 18 12 H82 Q94 12 94 24 V34Z")),
        (CUT, disc(20, 23, 4) + disc(33, 23, 4) + disc(46, 23, 4)),
        (MAIN, line("M35 49 L22 61 L35 73 M65 49 L78 61 L65 73 M55 47 L45 75", 6.5))
    ],

    ### Buttons ###

    "left_arrow": [(MAIN, line("M64 15 L29 50 L64 85", 17))],
    "right_arrow": [(MAIN, line("M36 15 L71 50 L36 85", 17))],
    "skip": [
        (SECOND, line("M18 18 L48 50 L18 82", 14)),
        (MAIN, line("M50 18 L80 50 L50 82", 14))
    ],
    "fold": [(MAIN, line("M15 66 L50 32 L85 66", 17))],
    "unfold": [(MAIN, line("M15 34 L50 68 L85 34", 17))],
    "plus": [(MAIN, line("M50 16 V84 M16 50 H84", 19))],
    "minus": [(MAIN, line("M16 50 H84", 19))],
    "delete": [
        (SECOND, fill("M20 38 H80 L75 85 Q74 94 65 94 H35 Q26 94 25 85Z")),
        (MAIN, line("M37 22 V16 Q37 9 44 9 H56 Q63 9 63 16 V22", 7.5) + box(11, 20, 78, 12, 6)),
        (MAIN, line("M41 51 V80 M59 51 V80", 7.5))
    ],
    "grid_view": [
        (MAIN, box(8, 8, 38, 38, 10) + box(54, 54, 38, 38, 10)),
        (SECOND, box(54, 8, 38, 38, 10) + box(8, 54, 38, 38, 10))
    ],
    "detailed_view": [
        (MAIN, box(6, 11, 34, 34, 9) + box(6, 55, 34, 34, 9) + line("M53 20 H90 M53 64 H90", 9)),
        (SECOND, line("M53 37 H78 M53 81 H78", 9))
    ],

    ### Information ###

    # Coin with a propeller, because of the French pronunciation of the elys. It is also drawn in the fonts by design/fonts/generate_fonts.py
    "money": [
        (MAIN, ring(50, 50, 43, 8) + "".join(
            rotate(fill("M50 50 C34.6 45.8 27.6 24.8 44.4 17.1 C61.2 15 66.8 33.2 50 50Z", 1.5), angle)
            for angle in (0, 120, 240))),
        (CUT, disc(50, 50, 5))
    ],
    "flame": [
        (MAIN, fill("M51 4 C54 24 84 36 84 63 C84 83 69 97 50 97 C31 97 16 83 16 63 "
                    "C16 48 25 41 30 28 C35 34 37 39 39 44 C48 34 52 20 51 4Z")),
        (CUT, fill("M52 50 C54 62 67 66 67 78 C67 88 60 92 50 92 C40 92 33 87 33 78 "
                   "C33 68 46 64 52 50Z"))
    ],
    "idea": [
        (SECOND, line("M50 6 V7 M8 44 H12 M88 44 H92 M20 15 L22 17 M80 15 L78 17", 8)),
        (MAIN, fill("M50 19 C35 19 25 30 25 44 C25 53 30 59 35 65 Q38 69 38 74 H62 Q62 69 65 65 "
                    "C70 59 75 53 75 44 C75 30 65 19 50 19Z") + box(38, 78, 24, 7, 3.5) +
         box(43, 88, 14, 7, 3.5)),
        (CUT, line("M37 44 Q37 32 48 31", 5))
    ],
    "level_up": [
        (MAIN, fill("M50 9 L83 44 H64 V63 H36 V44 H17Z", 9)),
        (SECOND, line("M36 77 H64 M36 91 H64", 9))
    ],

    ### Categories of activities ###

    "categories/sports": [
        (SECOND, line("M80 8 V16 M94 20 L88 25 M66 13 L69 20", 7)),
        (MAIN, disc(64, 62, 30) + fill("M8 34 H66 V56 H36 L12 50 Q8 49 8 45Z", 5)),
        (CUT, disc(64, 62, 12))
    ],
    "categories/stats": [
        (MAIN, rotate(line("M30 50 H70", 11) + box(18, 22, 15, 56, 6) +
                      box(67, 22, 15, 56, 6), -40)),
        (SECOND, rotate(box(3, 32, 11, 36, 5) + box(86, 32, 11, 36, 5), -40))
    ],
    "categories/break": [
        (SECOND, fill("M5 49 C7 24 26 8 50 8 C74 8 93 24 95 49 Q84 40 72 49 Q61 40 50 49 "
                      "Q39 40 28 49 Q16 40 5 49Z")),
        (MAIN, fill("M50 8 C38 16 29 30 28 49 Q39 40 50 49 Q61 40 72 49 C71 30 62 16 50 8Z")),
        (MAIN, line("M50 48 V88", 7.5) + line("M22 91 H78", 8))
    ],
    "categories/job": [
        (MAIN, line("M35 28 V20 Q35 12 43 12 H57 Q65 12 65 20 V28", 8) +
         fill("M6 38 Q6 26 18 26 H82 Q94 26 94 38 V52 Q74 61 50 61 Q26 61 6 52Z")),
        (SECOND, fill("M6 58 Q26 67 50 67 Q74 67 94 58 V79 Q94 91 82 91 H18 Q6 91 6 79Z")),
        (MAIN, box(42, 54, 16, 18, 5), 3.5)
    ],
    "categories/competition": [
        (SECOND, box(5, 60, 28, 34, 6) + box(67, 70, 28, 24, 6)),
        (MAIN, box(36, 46, 28, 48, 6) + star(50, 22, 18, 4)),
        (CUT, line("M46 61 L52 57 V80", 6))
    ],
    "categories/press": [
        (MAIN, box(34, 5, 32, 54, 16)),
        (SECOND, line("M18 44 C18 64 32 74 50 74 C68 74 82 64 82 44", 8.5)),
        (MAIN, line("M50 78 V91 M32 92 H68", 8.5), 0)
    ],
    "categories/secrets": [
        (SECOND, fill("M27 38 L33 14 Q35 8 42 10 L50 13 L58 10 Q65 8 67 14 L73 38Z", 2)),
        (MAIN, line("M8 46 H92", 9.5), 4),
        (MAIN, disc(28, 74, 17) + disc(72, 74, 17) + line("M42 70 Q50 64 58 70", 7)),
        (CUT, line("M20 73 Q21 66 28 65 M64 73 Q65 66 72 65", 4))
    ],
    "categories/others": [
        (MAIN, disc(27, 27, 20) + line("M73 55 V91 M55 73 H91", 11)),
        (SECOND, box(54, 8, 38, 38, 9) + fill("M27 57 L45 89 H9Z", 7))
    ],

    ### Achievements ###

    "achievements/gold_1": draw_medal(line("M44 59 L52 53 V80", 7)),
    "achievements/gold_2": draw_medal(
        line("M41 60 Q41 53 50 53 Q59 53 59 61 Q59 66 41 80 H60", 6.5)),
    "achievements/gold_3": [
        (MAIN, fill("M12 32 L31 50 L50 18 L69 50 L88 32 L80 74 H20Z", 7) + disc(50, 13, 7) +
         disc(10, 27, 6.5) + disc(90, 27, 6.5)),
        (SECOND, box(17, 82, 66, 11, 5))
    ],
    "achievements/gold_all": [
        (SECOND, "".join(
            f'<ellipse cx="50" cy="8" rx="6" ry="11" fill="white" '
            f'transform="rotate({side*angle} 50 50) rotate({side*65} 50 8)"/>'
            for side in (-1, 1) for angle in (32, 62, 92, 122, 152))),
        (MAIN, star(50, 48, 27, 5))
    ],
    "achievements/full_podium": [
        (SECOND, box(5, 58, 28, 36, 6) + box(67, 66, 28, 28, 6)),
        (MAIN, box(36, 46, 28, 48, 6)),
        (MAIN, disc(50, 27, 13) + disc(19, 40, 12) + disc(81, 48, 12))
    ],
    "achievements/medals_sports": [
        (SECOND, ellipse(32, 40, 12, 17) + ellipse(68, 40, 12, 17)),
        (MAIN, ellipse(50, 32, 13, 19), 4),
        (MAIN, fill("M10 54 H90 L80 86 Q78 92 72 92 H28 Q22 92 20 86Z", 6), 4),
        (CUT, line("M30 66 L33 80 M50 66 V80 M70 66 L67 80", 6))
    ],
    "achievements/medals_athlete": [
        (MAIN, disc(50, 24, 18) +
         fill("M12 86 V78 C12 58 30 49 50 49 C70 49 88 58 88 78 V86 Q88 94 80 94 H20 Q12 94 12 86Z")),
        (CUT, star(50, 73, 17))
    ],
    "achievements/enemy_beaten": [
        (MAIN, fill("M58 6 L20 56 H46 L40 94 L80 42 H54Z", 8))
    ],
    "achievements/fourth_place": [
        (SECOND, ring(50, 50, 41, 9)),
        (MAIN, line("M55 75 V26 L31 60 H68", 9.5))
    ],
    "achievements/medals_100": [
        (MAIN, fill("M50 8 L92 33 H8Z", 7)),
        (SECOND, box(16, 44, 12, 34, 3) + box(44, 44, 12, 34, 3) + box(72, 44, 12, 34, 3)),
        (MAIN, box(6, 82, 88, 12, 5)),
        (CUT, disc(50, 24, 5.5))
    ],
    "achievements/world_tour": [
        (SECOND, disc(50, 50, 43)),
        (MAIN, ring(50, 50, 41, 8) + line("M10 50 H90", 7) +
         '<ellipse cx="50" cy="50" rx="19" ry="41" fill="none" stroke="white" stroke-width="7"/>')
    ],
    "achievements/title_holder": [
        (MAIN, fill("M50 7 L87 19 V48 C87 71 70 86 50 94 C30 86 13 71 13 48 V19Z", 6)),
        (CUT, star(50, 49, 23))
    ],
    "achievements/team_20": [
        (SECOND, disc(25, 20, 10) + disc(50, 16, 10) + disc(75, 20, 10) +
         fill("M9 52 C9 40 17 35 25 35 C33 35 41 40 41 52Z M34 48 C34 36 42 31 50 31 C58 31 66 36 66 48Z "
              "M59 52 C59 40 67 35 75 35 C83 35 91 40 91 52Z")),
        (MAIN, disc(33, 55, 12) + disc(67, 55, 12) +
         fill("M12 94 V89 C12 76 22 71 33 71 C44 71 48 76 50 80 C52 76 56 71 67 71 "
              "C78 71 88 76 88 89 V94Z", 2), 4)
    ],
    "achievements/rank_s": [
        (MAIN, box(8, 8, 84, 84, 20)),
        (CUT, line("M66 35 C62 25 38 24 37 37 C36 51 66 47 65 63 C64 77 38 76 34 65", 11))
    ],
    "achievements/athlete_sports": [
        (SECOND, fill("M26 52 L14 18 Q24 12 32 22 L40 52Z", 4) +
         fill("M60 52 L68 22 Q76 10 88 16 L76 52Z", 4)),
        (SECOND, line("M50 52 V20 M43 20 H57", 7)),
        (MAIN, box(6, 54, 88, 32, 16), 4),
        (CUT, line("M50 62 V78 M42 70 H58", 7))
    ],
    "achievements/retired_champion": [
        (MAIN, box(18, 5, 64, 11, 5) + box(18, 84, 64, 11, 5)),
        (SECOND, fill("M27 20 H73 C73 38 58 44 58 50 C58 56 73 62 73 80 H27 C27 62 42 56 42 50 "
                      "C42 44 27 38 27 20Z", 3)),
        (MAIN, fill("M34 34 H66 C63 40 54 44 50 48 C46 44 37 40 34 34Z M32 79 C34 68 44 66 50 62 "
                    "C56 66 66 68 68 79Z"))
    ],
    "achievements/hurt_team": [
        (SECOND, line("M50 6 V18", 7)),
        (MAIN, fill("M50 18 L94 86 H6Z", 9)),
        (CUT, line("M50 47 V77 M35 62 H65", 11))
    ],
    "achievements/sports_all": [
        (SECOND, line("M50 20 L24 50 M50 20 L76 50 M24 50 L12 82 M24 50 L50 82 M76 50 L50 82 "
                      "M76 50 L88 82", 6)),
        (MAIN, disc(50, 17, 13) + disc(24, 50, 11) + disc(76, 50, 11) + disc(12, 84, 9) +
         disc(50, 84, 9) + disc(88, 84, 9))
    ],
    "achievements/all_rooms": [
        (MAIN, ring(30, 34, 20, 13) + line("M45 48 L85 87 M72 74 L83 62 M60 62 L68 53", 12))
    ],
    "achievements/contracts": [
        (SECOND, box(14, 6, 58, 88, 10)),
        (MAIN, line("M28 26 H58 M28 42 H58 M28 58 H44", 7.5)),
        (MAIN, '<g transform="translate(24 0) rotate(38 51 60)">' + box(44, 30, 14, 50, 4) +
         fill("M45 84 H57 L51 94Z", 2) + "</g>", 4)
    ],
    "achievements/no_athletes": [
        (SECOND, disc(50, 24, 18) +
         fill("M12 86 V78 C12 58 30 49 50 49 C70 49 88 58 88 78 V86 Q88 94 80 94 H20 Q12 94 12 86Z")),
        (MAIN, line("M36 58 L64 84 M64 58 L36 84", 11), 4)
    ],
    "achievements/no_money": [
        (SECOND, fill("M20 40 L6 24 L36 14 L50 32Z M80 40 L94 24 L64 14 L50 32Z", 5)),
        (MAIN, fill("M15 44 H85 V84 Q85 92 77 92 H23 Q15 92 15 84Z", 4), 4),
        (CUT, line("M50 44 V60", 13))
    ],
    "achievements/bad_potion": [
        (MAIN, line("M36 9 H64", 10) + line(
            "M41 12 V38 L16 78 Q10 91 24 91 H76 Q90 91 84 78 L59 38 V12", 8)),
        (SECOND, fill("M33 58 H67 L78 77 Q82 85 74 85 H26 Q18 85 22 77Z")),
        (MAIN, disc(42, 74, 6) + disc(59, 67, 4.5), 2.5)
    ],
    "achievements/cooking_contest": [
        (MAIN, disc(27, 36, 19) + disc(73, 36, 19) + disc(50, 27, 21) +
         fill("M24 34 H76 V64 H24Z", 3)),
        (CUT, line("M40 46 V60 M60 46 V60", 6)),
        (SECOND, fill("M24 73 H76 V88 Q76 92 72 92 H28 Q24 92 24 88Z", 3))
    ],
    "achievements/sandcastle": [
        (SECOND, fill("M4 92 C16 78 84 78 96 92Z", 4)),
        (MAIN, line("M50 24 V6 L66 12 L50 18", 5) +
         fill("M36 24 H44 V31 H56 V24 H64 V82 H36Z", 3) +
         fill("M12 44 H19 V51 H27 V44 H36 V82 H12Z M64 44 H73 V51 H81 V44 H88 V82 H64Z", 3), 3),
        (CUT, fill("M43 82 V68 C43 58 57 58 57 68 V82Z"))
    ],
    "achievements/honour_bet": [
        (MAIN, fill("M10 34 C20 42 32 40 40 32 L58 52 C68 60 92 58 92 74 H8 C6 60 6 46 10 34Z", 5)),
        (SECOND, box(5, 79, 90, 11, 5)),
        (CUT, line("M47 50 L54 43 M56 58 L63 51", 5)),
        (MAIN, star(76, 24, 17))
    ],
    "achievements/fake_athletes": [
        (SECOND, disc(30, 60, 25)),
        (MAIN, disc(68, 64, 27), 4),
        (MAIN, disc(46, 21, 10)),
        (CUT, line("M48 52 C60 60 76 60 88 52 M46 72 C60 80 76 80 90 72", 5))
    ],
    "achievements/speech": [
        (MAIN, box(35, 6, 30, 52, 15)),
        (CUT, line("M44 24 H56 M44 38 H56", 5)),
        (SECOND, line("M21 44 C21 80 79 80 79 44 M50 72 V90 M32 92 H68", 8)),
    ],
    # One of them does not fly straight
    "achievements/seagulls": [
        (MAIN, '<g transform="translate(1 0) scale(0.62)">' + fill(SEAGULL, 4) + "</g>"),
        (MAIN, '<g transform="translate(58 30) rotate(28) scale(0.46)">' + fill(SEAGULL, 5) + "</g>"),
        (SECOND, line("M8 84 C15 76 22 76 29 84 C36 92 43 92 50 84 C57 76 64 76 71 84 "
                      "C78 92 85 92 92 84", 9))
    ],
    "achievements/olympe_ending": [
        (MAIN, box(6, 12, 88, 60, 18) + fill("M24 66 H50 L26 92Z", 3)),
        (CUT, disc(29, 42, 7) + disc(50, 42, 7) + disc(71, 42, 7))
    ],
    "achievements/ariane_ending": [
        (SECOND, fill("M80 34 H90 Q95 34 95 39 V80 Q95 91 85 91 H76Z")),
        (MAIN, fill("M16 9 H72 Q80 9 80 17 V91 H18 Q6 91 6 79 V19 Q6 9 16 9Z"), 4),
        (CUT, line("M20 26 H66", 9) + box(18, 42, 22, 24, 3) +
         line("M51 46 H66 M51 62 H66 M20 78 H66", 6))
    ]
}

#################
### Execution ###
#################

if __name__ == "__main__":
    (PATH_EXPORT / "achievements").mkdir(exist_ok=True)
    for icon_id, icon_layers in ICONS.items():
        draw_icon(layers=icon_layers).save(PATH_EXPORT / f"{icon_id}.png", optimize=True)
    draw_cross().save(PATH_EXPORT / "hurt.png", optimize=True)
    print(f"{len(ICONS) + 1} icons saved")
