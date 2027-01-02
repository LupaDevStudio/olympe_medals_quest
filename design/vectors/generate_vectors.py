"""
Draw the medals, the flags of the nations and the logo of the game as vector shapes.

Launch it from the root folder, after `pip install resvg-py`:
    python design/vectors/generate_vectors.py --preview "PATH/OF/A/FOLDER"
    python design/vectors/generate_vectors.py
The first command only draws them in another folder, the second one puts them in the game.
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import io
import math
from pathlib import Path

### Dependencies ###

import resvg_py
from PIL import Image

#################
### Constants ###
#################

IMAGES_FOLDER = Path(__file__).resolve().parents[2] / "resources" / "images"
# The drawings are reduced, to have smooth edges
DRAWING_SCALE = 2
JPG_QUALITY = 95

LOGO_SIZE = (512, 512)
FLAG_SIZE = (512, 296)
WIDTH, HEIGHT = FLAG_SIZE
CENTER = (WIDTH / 2, HEIGHT / 2)

WHITE = "#FFFFFF"

# From the lightest to the darkest
METALS = {
    "gold": ("#FFF6C9", "#FFD95A", "#F2A91C", "#B8690F", "#7C3F08"),
    "silver": ("#FFFFFF", "#DCE5EE", "#A9B8C8", "#6B7C90", "#435266"),
    "bronze": ("#FFE2C4", "#EBA36A", "#C46F38", "#8A431D", "#5C280F"),
}
RIBBONS = {
    "gold": ("#E5383B", "#A4161A"),
    "silver": ("#2F7FE0", "#1B4C96"),
    "bronze": ("#3DA35D", "#1F6B3A"),
}
NUMBER_LEAVES = {"gold": 8, "silver": 6, "bronze": 4}

#################
### Functions ###
#################

### Shapes ###


def path(d: str, fill: str = "none", stroke: str = "none", width: float = 0) -> str:
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" ' \
        'stroke-linecap="round" stroke-linejoin="round"/>'


def polygon(points: list[tuple[float, float]], fill: str, width: float = 0) -> str:
    """
    Get a filled polygon, whose corners are rounded by a thick line.
    """
    d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in points) + "Z"
    return path(d, fill=fill, stroke=fill if width > 0 else "none", width=width)


def box(x: float, y: float, width: float, height: float, fill: str, radius: float = 0) -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>'


def circle(x: float, y: float, radius: float, fill: str) -> str:
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>'


def move(content: str, x: float = 0, y: float = 0, angle: float = 0, scale: float = 1) -> str:
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})">{content}</g>'


def mirror(content: str, x: float) -> str:
    """
    Get a shape and its reflection in a vertical axis.
    """
    return content + f'<g transform="translate({2 * x} 0) scale(-1 1)">{content}</g>'


def repeat(content: str, number: int, x: float, y: float) -> str:
    """
    Repeat a shape, pointing upwards from the origin, all around a point.
    """
    return "".join(move(content, x, y, 360 * index / number) for index in range(number))


def get_star_points(
        x: float, y: float, radius: float, ratio: float = 0.45, angle: float = 0,
        ) -> list[tuple[float, float]]:
    """
    Get the corners of a star with five branches, the first one being at the top.
    """
    return [(
        x + radius * (ratio if index % 2 else 1) * math.sin(math.radians(angle + 36 * index)),
        y - radius * (ratio if index % 2 else 1) * math.cos(math.radians(angle + 36 * index)))
        for index in range(10)]


def star(x: float, y: float, radius: float, fill: str, angle: float = 0) -> str:
    return polygon(get_star_points(x, y, radius, angle=angle), fill, width=0.1 * radius)


def faceted_star(x: float, y: float, radius: float, light: str, dark: str) -> str:
    """
    Get a star in relief, lit from the upper left.
    """
    points = get_star_points(x, y, radius)
    return "".join(
        polygon([(x, y), points[index], points[(index + 1) % 10]], dark if index % 2 == 0 else light)
        for index in range(10))


def gradient(name: str, *colors: str, is_horizontal: bool = False) -> str:
    stops = "".join(
        f'<stop offset="{index / (len(colors) - 1)}" stop-color="{color}"/>'
        for index, color in enumerate(colors))
    direction = 'x2="1" y2="0"' if is_horizontal else 'x2="0" y2="1"'
    return f'<linearGradient id="{name}" x1="0" y1="0" {direction}>{stops}</linearGradient>'

### Medals ###


def draw_leaf(color: str, dark: str, vein: str) -> str:
    """
    Get a laurel leaf pointing upwards from the origin, whose halves have different colours.
    """
    return path("M0 0 C-17 -14 -17 -42 0 -62 L0 0Z", color) + \
        path("M0 0 C17 -14 17 -42 0 -62 L0 0Z", dark) + path("M0 -2 L0 -46", stroke=vein, width=2.5)


def draw_laurels(metal: str, x: float, y: float, radius: float, number: int) -> str:
    """
    Get two branches around a disc, from the bottom.
    """
    light, main, medium, dark, _ = METALS[metal]
    leaves = ""
    for index in range(number):
        # From the bottom to the top
        angle = math.radians(168 - 15 * index)
        center = (x + radius * math.sin(angle), y - radius * math.cos(angle))
        size = 1.08 - 0.035 * index
        tangent = math.degrees(angle) - 90
        for shift, (left, right) in ((38, (main, medium)), (-22, (light, main))):
            leaves += move(draw_leaf(left, right, dark), *center, tangent + shift, size)
    return mirror(leaves, x)


def draw_disc(metal: str, x: float, y: float, radius: float) -> str:
    light, main, medium, dark, darkest = METALS[metal]
    beads = repeat(circle(0, -0.9 * radius, 0.028 * radius, light), 40, x, y)
    return "".join([
        circle(x, y + 0.05 * radius, radius, darkest),
        circle(x, y, radius, f"url(#{metal}_edge)"),
        beads,
        circle(x, y, 0.8 * radius, dark),
        circle(x, y + 0.02 * radius, 0.775 * radius, f"url(#{metal}_face)"),
        # Reflection
        path(
            f"M{x - 0.68 * radius} {y - 0.06 * radius} "
            f"A{0.69 * radius} {0.69 * radius} 0 0 1 {x + 0.06 * radius} {y - 0.68 * radius}",
            stroke=WHITE, width=0.035 * radius).replace("/>", ' opacity="0.75"/>'),
        move(faceted_star(0, 0, 0.56 * radius, darkest, darkest), x, y + 0.05 * radius)
        .replace("<g ", '<g opacity="0.35" ', 1),
        faceted_star(x, y, 0.56 * radius, light, medium if metal != "silver" else dark),
        path(
            "M" + " L".join(
                f"{a:.2f} {b:.2f}" for a, b in get_star_points(x, y, 0.56 * radius)) + "Z",
            stroke=dark, width=0.02 * radius)])


def get_metal_gradients(metal: str) -> str:
    light, main, medium, dark, _ = METALS[metal]
    return gradient(f"{metal}_edge", light, main, medium, dark) + \
        gradient(f"{metal}_face", medium, main, light) + \
        gradient(f"{metal}_bar", light, main, dark)


def draw_medal(metal: str) -> str:
    """
    Get a medal with its ribbon and its laurels, which are longer for the best ones.
    """
    light, main, _, dark, darkest = METALS[metal]
    color, shadow = RIBBONS[metal]
    x, y, radius = 256, 322, 134
    half_ribbon = polygon([(140, 34), (212, 34), (292, 176), (238, 200)], color) + \
        polygon([(165, 34), (187, 34), (272, 185), (256, 192)], WHITE)
    back_ribbon = f'<g transform="translate({2 * x} 0) scale(-1 1)">' + \
        polygon([(140, 34), (212, 34), (292, 176), (238, 200)], shadow) + \
        polygon([(165, 34), (187, 34), (272, 185), (256, 192)], "#C9D3E0") + "</g>"
    return f"<defs>{get_metal_gradients(metal)}</defs>" + "".join([
        draw_laurels(metal, x, y, radius + 20, NUMBER_LEAVES[metal]),
        back_ribbon, half_ribbon,
        box(122, 14, 268, 34, darkest, 12), box(122, 10, 268, 32, f"url(#{metal}_bar)", 12),
        box(134, 15, 244, 6, WHITE, 3).replace("/>", ' opacity="0.6"/>'),
        circle(x, 184, 28, darkest), circle(x, 182, 26, main), circle(x, 181, 20, dark),
        circle(x, 183, 17, f"url(#{metal}_face)"),
        draw_disc(metal, x, y, radius)])

### Logo ###


def draw_logo_back() -> str:
    """
    Get the island of Elysia at sunrise, which fills the whole icon.
    """
    rays = repeat(polygon([(0, 0), (-26, -460), (26, -460)], WHITE), 18, 256, 300)
    waves = "".join(
        path(
            f"M{-60 + shift} {y}" + " q 32 -14 64 0 t 64 0" * 5, stroke=color, width=5)
        for y, shift, color in (
            (388, 0, "#7FD3EE"), (424, 30, "#5CBCE0"), (462, -14, "#4AAAD2"), (498, 22, "#3F9CC6")))
    return "<defs>" + gradient("sky", "#2F8FDB", "#8FD6F7", "#FFF0BF") + \
        gradient("sea", "#35B0DC", "#1565A8") + "</defs>" + "".join([
            box(0, 0, 512, 512, "url(#sky)"),
            f'<g opacity="0.22">{rays}</g>',
            # Mountain and hills
            polygon([(70, 372), (222, 118), (244, 130), (262, 112), (442, 372)], "#7A5C6E", 14),
            polygon([(262, 112), (442, 372), (300, 372), (276, 220)], "#5F4659", 14),
            path("M40 376 C84 300 150 292 206 336 C254 270 330 268 372 322 C410 300 452 322 476 376Z",
                 "#3FAE5A"),
            path("M206 336 C254 270 330 268 372 322 C340 330 310 352 300 376 L196 376Z", "#2F8F49"),
            box(0, 368, 512, 144, "url(#sea)"),
            path("M30 372 C150 356 360 356 484 372Z", "#F3DFA2"),
            waves])


def draw_logo_front() -> str:
    """
    Get the gold medal of the game with a long ribbon, in the part of the icon which is never cut.
    """
    x, y, radius = 256, 306, 92
    color, shadow = RIBBONS["gold"]
    strip = polygon([(66, -10), (132, -10), (284, 216), (232, 244)], color) + \
        polygon([(88, -10), (110, -10), (267, 225), (250, 234)], WHITE)
    back = strip.replace(color, shadow).replace(WHITE, "#E4D7D7")
    return f"<defs>{get_metal_gradients('gold')}</defs>" + "".join([
        f'<g transform="translate({2 * x} 0) scale(-1 1)">{back}</g>', strip,
        move(draw_laurels("gold", 0, 0, 150, 7), x, y, 0, 0.74),
        circle(x, y - radius - 2, 20, METALS["gold"][4]),
        circle(x, y - radius - 3, 18, METALS["gold"][1]),
        draw_disc("gold", x, y, radius)])

### Flags ###


def bands(*colors: str, is_vertical: bool = False, ratios: list[float] | None = None) -> str:
    """
    Get parallel bands filling the flag, with the same size by default.
    """
    ratios = ratios or [1] * len(colors)
    result, position = "", 0.
    for color, ratio in zip(colors, ratios):
        size = ratio / sum(ratios)
        result += box(position * WIDTH, 0, size * WIDTH + 1, HEIGHT, color) if is_vertical else \
            box(0, position * HEIGHT, WIDTH, size * HEIGHT + 1, color)
        position += size
    return result


def diagonal(shift: float, width: float, color: str, is_rising: bool = False) -> str:
    """
    Get a diagonal band going through the whole flag, moved from the centre.
    """
    angle = math.degrees(math.atan2(HEIGHT, WIDTH)) * (-1 if is_rising else 1)
    return move(box(-400, shift - width / 2, 800, width, color), *CENTER, angle)


def wave(x: float, y: float, length: float, height: float) -> str:
    """
    Get a line with one and a half oscillations.
    """
    step = length / 3
    return f"M{x} {y} q {step / 2} {-height} {step} 0 t {step} 0 t {step} 0"


def draw_acheron() -> str:
    sails = path("M-6 -78 C34 -66 52 -34 50 14 L-6 14Z", WHITE) + \
        path("M-16 -60 C-44 -44 -58 -16 -58 14 L-16 14Z", WHITE) + "".join(
            path(f"M-70 {y} L70 {y - 5}", stroke="#14224A", width=4) for y in (-44, -20, 2))
    hull = path("M-76 22 L76 22 C68 44 54 56 40 56 L-44 56 C-58 54 -70 42 -76 22Z", WHITE)
    sea = path(wave(-84, 76, 168, 16), stroke=WHITE, width=8)
    return box(0, 0, WIDTH, HEIGHT, "#14224A") + box(28, 0, 20, HEIGHT, WHITE) + \
        box(WIDTH - 48, 0, 20, HEIGHT, WHITE) + move(sails + hull + sea, CENTER[0], CENTER[1] - 2, 0, 1.2)


def draw_asphodelia() -> str:
    petal = path("M0 0 C-15 -18 -13 -52 0 -58 C13 -52 15 -18 0 0Z", "#FFC928", "#E39A0B", 2.5)
    return bands("#1E8A3C", WHITE, "#1E8A3C") + box(0, 14, WIDTH, 9, WHITE) + \
        box(0, HEIGHT - 23, WIDTH, 9, WHITE) + repeat(petal, 12, *CENTER) + circle(*CENTER, 17, "#E8790C")


def draw_maple_leaf(color: str) -> str:
    half = [
        (0, -50), (9, -32), (21, -38), (17, -14), (32, -28), (35, -18), (50, -20), (43, -5),
        (49, 2), (26, 20), (29, 29), (4, 25)]
    points = half + [(-x, y) for x, y in reversed(half[1:])]
    return polygon(points, color, 3) + path("M0 20 L0 50", stroke=color, width=6)


def draw_cocytusia() -> str:
    leaf = draw_maple_leaf("#D7261E")
    return box(0, 0, WIDTH, HEIGHT, "#FFC52B") + diagonal(0, 92, "#D7261E") + \
        move(leaf, 424, 72, 0, 0.95) + move(leaf, 88, HEIGHT - 72, 0, 0.95)


def draw_erebonia() -> str:
    return box(0, 0, WIDTH, HEIGHT, "#1D0B33") + diagonal(0, 104, "#6C22A6", is_rising=True) + \
        star(*CENTER, 56, WHITE) + star(62, 54, 24, WHITE) + star(WIDTH - 62, HEIGHT - 54, 24, WHITE)


def draw_hesperia() -> str:
    color = "#C4161C"
    rays = "".join(
        move(polygon([(-5, -62), (5, -62), (0, -88)], color, 4), CENTER[0], 166, angle)
        for angle in range(-75, 76, 25))
    return bands("#F2541B", "#FFB01F", "#F2541B", ratios=[1, 1.9, 1]) + rays + \
        path(f"M{CENTER[0] - 50} 166 A50 50 0 0 1 {CENTER[0] + 50} 166Z", color) + \
        path("M156 198 C196 160 232 166 262 186 C292 166 326 164 356 198Z", color, "#FFB01F", 5)


def draw_letheia() -> str:
    color = "#8DE6F7"
    return box(0, 0, WIDTH, HEIGHT, "#10247A") + box(26, 0, 64, HEIGHT, color) + \
        box(WIDTH - 90, 0, 64, HEIGHT, color) + "".join(
            path(wave(164, y, 184, 44), stroke=color, width=17) for y in (98, 148, 198))


def draw_leucius() -> str:
    color = "#FFB81C"
    rays = repeat(polygon([(-8, -54), (8, -54), (0, -86)], color, 4), 12, *CENTER)
    return box(0, 0, WIDTH, HEIGHT, WHITE) + "".join(
        diagonal(shift, width, "#35B24A", is_rising=True)
        for shift, width in ((-158, 20), (-186, 9), (158, 20), (186, 9))) + rays + \
        circle(*CENTER, 42, color)


def draw_lugentia() -> str:
    return box(0, 0, WIDTH, HEIGHT, "#DDE2EA") + "".join(
        diagonal(shift, 44, "#131C4D") for shift in (-228, -152, -76, 76, 152, 228)) + \
        diagonal(0, 10, "#D0202A")


def draw_melinoria() -> str:
    x, y = CENTER
    return box(0, 0, WIDTH, HEIGHT, "#0D5A3F") + mirror(
        box(20, 0, 9, HEIGHT, WHITE) + box(44, 0, 9, HEIGHT, WHITE), x) + \
        circle(x, y, 86, WHITE) + circle(x + 13, y - 13, 62, "#0D5A3F") + \
        circle(x + 13, y - 13, 20, WHITE)


def draw_mournia() -> str:
    red, light = "#B3122B", "#D9304A"
    lines = "".join(
        box(0, y, WIDTH, height, color) for y, height, color in (
            (16, 24, red), (22, 12, WHITE), (HEIGHT - 40, 24, red), (HEIGHT - 34, 12, WHITE)))
    leaf = path("M0 0 C34 -12 62 -2 74 22 C44 34 14 26 0 0Z", "#2E5E3E", WHITE, 4)
    petal = path("M0 6 C-44 -6 -42 -62 0 -66 C42 -62 44 -6 0 6Z", red, WHITE, 5)
    inner = path("M0 4 C-28 -4 -27 -40 0 -43 C27 -40 28 -4 0 4Z", light, WHITE, 4)
    flower = repeat(petal, 5, 0, 0) + move(repeat(inner, 5, 0, 0), angle=36) + \
        circle(0, 0, 17, red) + path("M-9 2 A9 9 0 1 1 2 9 A5 5 0 0 1 -2 1", stroke=WHITE, width=4)
    return box(0, 0, WIDTH, HEIGHT, "#5E6673") + lines + move(
        move(leaf, 34, 44) + move(leaf, -34, 44).replace("scale(1)", "scale(-1 1)") + flower,
        CENTER[0], CENTER[1] - 2, 0, 0.98)


def draw_nereida() -> str:
    color, dark = "#14B8B8", "#0B8A93"
    x, y = CENTER[0], CENTER[1] + 46
    fan = "".join(
        move(path("M0 0 L-17 -86 A17 17 0 0 1 17 -86Z", color, WHITE, 5), x, y, angle)
        for angle in (-66, 66, -44, 44, -22, 22, 0))
    return bands(color, WHITE, color, ratios=[1, 2.1, 1]) + fan + \
        path(f"M{x - 30} {y - 8} L{x + 30} {y - 8} L{x + 20} {y + 12} L{x - 20} {y + 12}Z", dark, WHITE, 4)


def draw_noxia() -> str:
    return bands("#070B30", "#2430A6", "#070B30") + star(*CENTER, 44, WHITE) + mirror(
        star(160, CENTER[1], 22, WHITE) + star(76, CENTER[1], 22, WHITE), CENTER[0])


def draw_our_country() -> str:
    """
    Get the flag of Elysia: a shooting star in a diamond.
    """
    color, shadow, teal = "#F7A81B", "#FFD25E", "#1F8A9E"
    x, y = CENTER
    diamonds = "".join(
        path(f"M{x} {-margin} L{WIDTH + 1.73 * margin} {y} L{x} {HEIGHT + margin} L{-1.73 * margin} {y}Z",
             stroke=teal, width=width)
        for margin, width in ((-16, 12), (14, 12)))
    tail = path("M300 118 C226 84 140 104 118 168 C160 132 226 134 282 162Z", shadow) + \
        path("M300 128 C236 108 172 120 146 158 C190 138 236 142 288 168Z", color)
    return box(0, 0, WIDTH, HEIGHT, WHITE) + diamonds + tail + \
        star(322, 150, 62, WHITE, angle=14) + star(322, 150, 52, color, angle=14)


def draw_phlegethos() -> str:
    dark, lava = "#6E0A12", "#FFB627"
    x = CENTER[0]
    drops = path(f"M{x} 104 C{x - 6} 84 {x + 6} 72 {x} 50", stroke=lava, width=11) + mirror(
        path(f"M{x - 16} 106 C{x - 24} 84 {x - 42} 78 {x - 54} 92", stroke=lava, width=10), x)
    mountain = polygon([(x - 92, 226), (x - 30, 118), (x + 30, 118), (x + 92, 226)], dark, 8)
    flow = path(
        f"M{x - 32} 116 L{x + 32} 116 L{x + 42} 140 C{x + 36} 162 {x + 24} 158 {x + 22} 142 "
        f"C{x + 18} 186 {x - 4} 190 {x - 4} 154 C{x - 8} 138 {x - 18} 142 {x - 20} 152 "
        f"C{x - 26} 164 {x - 44} 158 {x - 42} 138Z", lava)
    return box(0, 0, WIDTH, HEIGHT, "#E0161E") + box(0, 20, WIDTH, 24, dark) + \
        box(0, HEIGHT - 44, WIDTH, 24, dark) + drops + mountain + flow


def draw_stygia() -> str:
    color, green = "#D6184B", "#0F6B3E"
    petal = path("M0 0 C-36 -14 -36 -58 -10 -66 L0 -58 L10 -66 C36 -58 36 -14 0 0Z", color)
    stamen = path("M0 -14 L0 -34", stroke=WHITE, width=5) + circle(0, -36, 5, WHITE)
    return bands(color, WHITE, green, WHITE, green, WHITE, color, ratios=[46, 9, 9, 168, 9, 9, 46]) + \
        repeat(petal, 5, *CENTER) + repeat(stamen, 5, *CENTER) + circle(*CENTER, 11, WHITE)


def draw_thanatara() -> str:
    color = "#F0628E"
    feather = path(
        "M0 96 C-6 60 -46 44 -44 -6 C-42 -54 -14 -88 10 -100 C34 -74 50 -30 38 10 C30 40 8 56 0 96Z",
        WHITE) + path("M0 118 C0 60 2 -10 8 -66", stroke=color, width=6) + \
        path("M0 118 L1 84", stroke=WHITE, width=9) + "".join(
            path(d, stroke=color, width=5) for d in (
                "M-46 22 L-20 24", "M-50 -24 L-18 -12", "M48 -20 L22 -8", "M40 26 L18 32"))
    return box(0, 0, WIDTH, HEIGHT, color) + \
        f'<rect x="20" y="20" width="{WIDTH - 40}" height="{HEIGHT - 40}" fill="none" ' \
        f'stroke="{WHITE}" stroke-width="10"/>' + move(feather, CENTER[0] - 4, CENTER[1] - 4, 32, 0.92)


FLAGS = {
    "acheron": draw_acheron, "asphodelia": draw_asphodelia, "cocytusia": draw_cocytusia,
    "erebonia": draw_erebonia, "hesperia": draw_hesperia, "letheia": draw_letheia,
    "leucius": draw_leucius, "lugentia": draw_lugentia, "melinoria": draw_melinoria,
    "mournia": draw_mournia, "nereida": draw_nereida, "noxia": draw_noxia,
    "our_country": draw_our_country, "phlegethos": draw_phlegethos, "stygia": draw_stygia,
    "thanatara": draw_thanatara
}

### Export ###


def render(content: str, size: tuple[int, int]) -> Image.Image:
    """
    Convert the content of an SVG file to an image.
    """
    width, height = size
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{content}</svg>'
    data = resvg_py.svg_to_bytes(svg_string=svg, width=DRAWING_SCALE * width)
    image = Image.open(io.BytesIO(bytes(data))).convert("RGBA")
    return image.resize(size, Image.Resampling.LANCZOS)


def create_images() -> dict[str, Image.Image]:
    """
    Draw all the images. The keys are their paths in the folder of the images of the game.
    """
    images = {
        f"medals/{metal}.png": render(draw_medal(metal), LOGO_SIZE) for metal in METALS}
    images |= {f"flags/{name}.jpg": render(draw(), FLAG_SIZE) for name, draw in FLAGS.items()}
    images["adaptative_logo_back.png"] = render(draw_logo_back(), LOGO_SIZE)
    images["adaptative_logo_front.png"] = render(draw_logo_front(), LOGO_SIZE)
    # The logo of the game shows the centre of the adaptive one, which is bigger
    both = Image.alpha_composite(
        images["adaptative_logo_back.png"], images["adaptative_logo_front.png"])
    images["logo.png"] = both.crop((64, 64, 448, 448)).resize(LOGO_SIZE, Image.Resampling.LANCZOS)
    return images

#################
### Execution ###
#################


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n", maxsplit=1)[0])
    parser.add_argument(
        "--preview", type=Path, default=IMAGES_FOLDER, metavar="FOLDER",
        help="folder in which to draw the images, instead of the one of the game")
    folder = parser.parse_args().preview
    for name, image in create_images().items():
        image_path = folder / name
        image_path.parent.mkdir(parents=True, exist_ok=True)
        if image_path.suffix == ".jpg":
            image.convert("RGB").save(image_path, quality=JPG_QUALITY, subsampling=0)
        else:
            image.save(image_path, optimize=True)
        print(name)


if __name__ == "__main__":
    main()
