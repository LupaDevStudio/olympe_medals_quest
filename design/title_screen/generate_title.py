"""
Script to create the layers of the title screen from the portraits of the characters.

Launch it again after the installation of new portraits:

    python design/title_screen/generate_title.py

The layers can also be created one by one, for instance to keep a background made with ComfyUI:

    python design/title_screen/generate_title.py team
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd
import sys
from math import cos, pi, sin
from pathlib import Path

### Dependencies ###

import numpy as np
from PIL import (
    Image,
    ImageChops,
    ImageDraw,
    ImageEnhance,
    ImageFilter,
    ImageFont
)

#################
### Constants ###
#################

ROOT_FOLDER = Path(__file__).resolve().parents[2]
IMAGES_FOLDER = ROOT_FOLDER / "resources" / "images"
TITLE_FOLDER = IMAGES_FOLDER / "title"
FONT_PATH = str(ROOT_FOLDER / "resources" / "fonts" / "Oxanium-ExtraBold.ttf")

### Colors ###

NIGHT = (6, 14, 38)
BLUE = (22, 52, 112)
VIOLET = (62, 48, 120)
GOLD = (255, 196, 64)
LIGHT_GOLD = (255, 240, 190)
DARK_GOLD = (176, 104, 14)

### Sizes ###

BACKGROUND_SIZE = (1440, 2160)
TEAM_SIZE = (1500, 1500)
MEDAL_SIZE = 1000
LOGO_SIZE = (1400, 620)
RAYS_SIZE = 1024
NUMBER_RAYS = 14

### Team ###

# Portrait, horizontal center, top of the head, height of the portrait, and darkness, from the
# farthest character to the closest one
TEAM = (
    ("theresa/happy", 1262, 395, 450, 0.6),
    ("simon/neutral", 235, 400, 440, 0.55),
    ("hector/happy", 1050, 305, 500, 0.68),
    ("narcisse/malicious", 425, 325, 500, 0.68),
    ("ariane/happy", 262, 625, 660, 0.9),
    ("diana/happy", 1262, 690, 590, 0.9),
    ("phil/happy", 1010, 610, 660, 0.96)
)
# Portraits used when an expression does not exist
DEFAULT_EXPRESSION = "neutral"
HEIGHT_OLYMPE = 1300

#################
### Functions ###
#################


def create_gradient(size: tuple[int, int], colors: list[tuple[float, tuple]]) -> Image.Image:
    """
    Create a vertical gradient.

    Parameters
    ----------
    size : tuple[int, int]
        Size of the image.
    colors : list[tuple[float, tuple]]
        Positions between 0 and 1, from the top to the bottom, with their colors.

    Returns
    -------
    Image.Image
        Opaque image.
    """
    positions = [position for position, _ in colors]
    lines = np.linspace(0, 1, size[1])
    channels = [
        np.interp(lines, positions, [color[channel] for _, color in colors])
        for channel in range(3)]
    column = np.stack(channels, axis=-1)[:, None, :]
    return Image.fromarray(np.repeat(column, size[0], axis=1).round().astype(np.uint8))


def add_light(image: Image.Image, layer: Image.Image, strength: float = 1) -> Image.Image:
    """
    Add a layer of light to an image.
    """
    if strength != 1:
        layer = ImageEnhance.Brightness(layer).enhance(strength)
    return ImageChops.screen(image, layer)


def create_glow(size: tuple[int, int], center: tuple[float, float], radius: float, color: tuple) -> Image.Image:
    """
    Create a round light on a black image.
    """
    rows, columns = np.mgrid[0:size[1], 0:size[0]]
    distance = np.hypot(columns - center[0], rows - center[1]) / radius
    intensity = np.exp(-2.2 * distance ** 2)[..., None]
    return Image.fromarray((intensity * np.array(color)).round().astype(np.uint8))


def create_background() -> Image.Image:
    """
    Draw a gigantic stadium at night, with its floodlights and its crowd.
    """
    width, height = BACKGROUND_SIZE
    image = create_gradient(BACKGROUND_SIZE, [
        (0, NIGHT), (0.25, BLUE), (0.47, VIOLET), (0.6, (30, 34, 80)), (1, (5, 9, 26))])
    horizon = round(0.56 * height)

    ### Stars ###

    draw = ImageDraw.Draw(image)
    for _ in range(260):
        x, y = rd.uniform(0, width), rd.uniform(0, 0.36 * height)
        radius = rd.choice((1, 1, 1.5, 2.2))
        level = rd.randint(110, 235)
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius), fill=(level, level, 255))

    ### Stands, curved towards the sides ###

    def get_height(x: float, base: float, curve: float) -> float:
        return base - curve * ((x - width / 2) / (width / 2)) ** 2

    for base, curve, color in (
            (horizon - 60, 420, (17, 30, 72)), (horizon + 55, 330, (12, 23, 58)),
            (horizon + 190, 250, (8, 17, 46))):
        points = [(x, get_height(x, base, curve)) for x in range(0, width + 1, 8)]
        draw.polygon([*points, (width, height), (0, height)], fill=color)
        draw.line(points, fill=tuple(min(3 * value, 255) for value in color), width=5)

    ### Crowd and flashes ###

    crowd = Image.new("RGB", BACKGROUND_SIZE)
    draw = ImageDraw.Draw(crowd)
    for _ in range(9000):
        x = rd.uniform(0, width)
        y = get_height(x, horizon - 45, 410) + rd.uniform(0, 1) ** 0.8 * 520
        radius = rd.uniform(1.6, 4)
        color = rd.choice(((70, 92, 170), (120, 86, 150), (50, 76, 140), (170, 130, 90)))
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    image = add_light(image, crowd.filter(ImageFilter.GaussianBlur(1.6)), 0.75)
    flashes = Image.new("RGB", BACKGROUND_SIZE)
    draw = ImageDraw.Draw(flashes)
    for _ in range(130):
        x = rd.uniform(0, width)
        y = get_height(x, horizon - 45, 410) + rd.uniform(0, 1) * 480
        radius = rd.uniform(2, 7)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 244, 214))
    image = add_light(image, flashes.filter(ImageFilter.GaussianBlur(7)))
    image = add_light(image, flashes.filter(ImageFilter.GaussianBlur(1.5)), 0.8)

    ### Floodlights ###

    beams = Image.new("RGB", BACKGROUND_SIZE)
    lamps = Image.new("RGB", BACKGROUND_SIZE)
    draw_beams, draw_lamps = ImageDraw.Draw(beams), ImageDraw.Draw(lamps)
    draw = ImageDraw.Draw(image)
    for side in (-1, 1):
        x, y = width / 2 + side * 0.41 * width, 0.27 * height
        draw.polygon(
            [(x - 9, y), (x + 9, y), (x + 16, horizon - 250), (x - 16, horizon - 250)],
            fill=(10, 18, 46))
        draw.rounded_rectangle((x - 105, y - 78, x + 105, y + 12), 12, fill=(10, 18, 46))
        for column in range(5):
            for row in range(2):
                center = (x - 80 + 40 * column, y - 54 + 40 * row)
                draw_lamps.ellipse(
                    (center[0] - 15, center[1] - 15, center[0] + 15, center[1] + 15),
                    fill=(255, 250, 232))
        for angle, spread in ((0.52, 0.13), (0.24, 0.09)):
            direction = pi / 2 + side * angle
            points = [
                (x + 2600 * cos(direction + delta), y + 2600 * sin(direction + delta))
                for delta in (-spread, spread)]
            draw_beams.polygon([(x - 60, y - 30), (x + 60, y - 30), *points[::-1]],
                               fill=(70, 86, 128))
    image = add_light(image, beams.filter(ImageFilter.GaussianBlur(38)), 0.75)
    image = add_light(image, lamps.filter(ImageFilter.GaussianBlur(70)), 1.6)
    image = add_light(image, lamps.filter(ImageFilter.GaussianBlur(14)))
    image = add_light(image, lamps)

    ### Golden light behind the team ###

    image = add_light(image, create_glow(
        BACKGROUND_SIZE, (width / 2, 0.45 * height), 900, (150, 84, 34)))

    # The bottom is dark, to read the buttons
    darkness = create_gradient(BACKGROUND_SIZE, [
        (0, (255,) * 3), (0.52, (255,) * 3), (0.76, (62,) * 3), (1, (45,) * 3)])
    return ImageChops.multiply(image, darkness)


def create_medal() -> Image.Image:
    """
    Draw the giant medal shining behind Olympe.
    """
    scale = 2
    size = scale * MEDAL_SIZE
    center = size / 2
    image = Image.new("RGBA", (size, size))

    def draw_disk(radius: float, colors: list[tuple[float, tuple]]) -> None:
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).ellipse(
            (center - radius, center - radius, center + radius, center + radius), fill=255)
        image.paste(create_gradient(image.size, colors), (0, 0), mask)

    draw_disk(0.445 * size, [(0.05, LIGHT_GOLD), (0.5, GOLD), (0.95, DARK_GOLD)])
    draw_disk(0.405 * size, [(0.1, DARK_GOLD), (0.55, (236, 160, 36)), (0.9, LIGHT_GOLD)])
    draw_disk(0.39 * size, [(0.1, (255, 226, 140)), (0.5, (247, 176, 48)), (0.9, (196, 118, 20))])

    ### Laurels ###

    leaves = Image.new("L", image.size)
    draw = ImageDraw.Draw(leaves)
    for side in (-1, 1):
        for index in range(15):
            angle = pi / 2 + side * (0.25 + index * 0.17)
            for offset, tilt in ((-0.027, 0.55), (0.027, -0.55)):
                radius = (0.325 + offset) * size
                x, y = center + radius * cos(angle), center + radius * sin(angle)
                direction = angle + side * (pi / 2 + tilt)
                length, thickness = 0.034 * size, 0.0115 * size
                points = []
                for step in range(24):
                    turn = 2 * pi * step / 24
                    along, across = length * cos(turn), thickness * sin(turn) * (1 - 0.5 * cos(turn))
                    points.append((
                        x + along * cos(direction) - across * sin(direction),
                        y + along * sin(direction) + across * cos(direction)))
                draw.polygon(points, fill=255)
    shadow = ImageChops.offset(leaves, 6, 9)
    image.paste((150, 86, 12), (0, 0), shadow.point(lambda value: value * 0.7))
    image.paste(create_gradient(image.size, [(0.1, LIGHT_GOLD), (0.9, GOLD)]), (0, 0), leaves)
    return image.resize((MEDAL_SIZE, MEDAL_SIZE), Image.LANCZOS)


def create_rays() -> Image.Image:
    """
    Draw the rays of light turning behind the medal.
    """
    center = RAYS_SIZE / 2
    rows, columns = np.mgrid[0:RAYS_SIZE, 0:RAYS_SIZE] + 0.5
    distance = np.hypot(columns - center, rows - center) / center
    angle = np.arctan2(rows - center, columns - center)

    # Wide and narrow rays alternate, and their light decreases with the distance
    rays = 0.6 * np.cos(NUMBER_RAYS / 2 * angle) + 0.4 * np.cos(NUMBER_RAYS * angle)
    intensity = np.clip(4 * rays + 0.4, 0, 1) * np.clip(1 - distance, 0, 1) ** 1.3
    alpha = Image.fromarray((150 * intensity).round().astype(np.uint8))
    image = Image.new("RGBA", alpha.size, (255, 212, 112, 0))
    image.putalpha(alpha)
    return image


def load_portrait(name: str, height: int) -> Image.Image:
    """
    Load the portrait of a character, without its light border.

    Parameters
    ----------
    name : str
        Path in the folder of the characters, without its extension.
    height : int
        Height of the character.

    Returns
    -------
    Image.Image
        Character without any empty border.
    """
    folder = IMAGES_FOLDER / "characters"
    path = folder / f"{name}.png"
    if not path.exists():
        path = folder / name.split("/")[0] / f"{DEFAULT_EXPRESSION}.png"
    portrait = Image.open(path).convert("RGBA")
    portrait = portrait.crop(portrait.getchannel("A").getbbox())
    portrait = portrait.resize(
        (round(portrait.width * height / portrait.height), height), Image.LANCZOS)
    alpha = portrait.getchannel("A").filter(ImageFilter.MinFilter(5))
    alpha = alpha.filter(ImageFilter.GaussianBlur(1))

    # The bottom of the portraits must not be cut abruptly
    fade = create_gradient(portrait.size, [
        (0, (255,) * 3), (0.72, (255,) * 3), (0.99, (0,) * 3), (1, (0,) * 3)]).convert("L")
    portrait.putalpha(ImageChops.multiply(alpha, fade))
    return portrait


def light_portrait(portrait: Image.Image, darkness: float, rim: int) -> Image.Image:
    """
    Adapt a portrait to the night, with a golden light coming from behind.

    Parameters
    ----------
    portrait : Image.Image
        Character to light.
    darkness : float
        Luminosity of the character, 1 to keep it.
    rim : int
        Width of the golden border.

    Returns
    -------
    Image.Image
        Portrait ready to be added to the others.
    """
    alpha = portrait.getchannel("A")
    image = portrait.convert("RGB")
    if darkness < 1:
        night = Image.new("RGB", image.size, (30, 44, 96))
        image = Image.blend(night, image, 0.45 + 0.55 * darkness)
        image = ImageEnhance.Brightness(image).enhance(0.35 + 0.65 * darkness)
    inside = ImageChops.offset(alpha, 0, rim).filter(ImageFilter.GaussianBlur(rim / 2))
    border = ImageChops.subtract(alpha, inside)
    # Only the top of the character is lit
    border = border.point(lambda value: min(round(1.5 * value), 255))
    light = Image.new("RGB", image.size)
    light.paste((255, 186, 84), (0, 0), border)
    image = add_light(image, light, 0.85)
    image.putalpha(alpha)
    return image


def create_team() -> Image.Image:
    """
    Gather all the team around Olympe.
    """
    image = Image.new("RGBA", TEAM_SIZE)

    def add_character(character: Image.Image, x: float, y: float) -> None:
        # Shadow on the characters behind
        layer = Image.new("RGBA", TEAM_SIZE)
        position = (round(x - character.width / 2), round(y))
        layer.paste(character, position, character)
        shadow = Image.new("RGBA", TEAM_SIZE, (4, 8, 26, 0))
        shadow.putalpha(
            layer.getchannel("A").filter(ImageFilter.GaussianBlur(26)).point(
                lambda value: round(0.6 * value)))
        shadow.putalpha(ImageChops.multiply(shadow.getchannel("A"), image.getchannel("A")))
        image.alpha_composite(shadow)
        image.alpha_composite(layer)

    for name, x, y, height, darkness in TEAM:
        add_character(
            light_portrait(load_portrait(name, height), darkness, rim=9), x, y)
    olympe = light_portrait(load_portrait("full_olympe", HEIGHT_OLYMPE), 1, rim=10)
    add_character(olympe, 0.48 * TEAM_SIZE[0], TEAM_SIZE[1] - HEIGHT_OLYMPE)

    # The bottom of the portraits disappears in the night
    fade = create_gradient(TEAM_SIZE, [
        (0, (255,) * 3), (0.72, (255,) * 3), (0.96, (0,) * 3), (1, (0,) * 3)]).convert("L")
    image.putalpha(ImageChops.multiply(image.getchannel("A"), fade))
    return image


def create_logo() -> Image.Image:
    """
    Draw the name of the game in golden and white letters.
    """
    width, height = LOGO_SIZE
    image = Image.new("RGBA", LOGO_SIZE)

    def add_text(text: str, size: int, y: int, colors: list[tuple[float, tuple]], stroke: int) -> None:
        font = ImageFont.truetype(FONT_PATH, size)

        def get_mask(stroke_width: int, offset: int = 0) -> Image.Image:
            mask = Image.new("L", LOGO_SIZE)
            ImageDraw.Draw(mask).text(
                (width / 2, y + offset), text, font=font, fill=255, anchor="mm",
                stroke_width=stroke_width)
            return mask

        letters = get_mask(0)
        top, bottom = letters.getbbox()[1] / height, letters.getbbox()[3] / height

        # Soft shadow, thick dark border, golden border, then the letters themselves
        shadow = get_mask(stroke + 6, 14).filter(ImageFilter.GaussianBlur(14))
        image.paste((2, 6, 22), (0, 0), shadow.point(lambda value: round(0.8 * value)))
        layer = Image.new("RGBA", LOGO_SIZE)
        for offset in range(12, -1, -1):
            layer.paste((8, 20, 58) if offset else (14, 34, 88), (0, 0), get_mask(stroke, offset))
        layer.paste((255, 214, 110), (0, 0), get_mask(5))
        gradient = create_gradient(LOGO_SIZE, [
            (top + position * (bottom - top), color) for position, color in colors])
        layer.paste(gradient, (0, 0), letters)

        # Light on the top of the letters
        border = ImageChops.subtract(letters, ImageChops.offset(letters, 0, 5))
        layer.paste((255, 255, 246), (0, 0), border.point(lambda value: round(0.85 * value)))
        image.alpha_composite(layer)

    add_text("OLYMPE'S", 268, 175, [
        (0, (255, 247, 205)), (0.46, (255, 208, 84)), (0.52, (232, 146, 24)),
        (1, (255, 206, 96))], stroke=22)
    add_text("MEDALS QUEST", 152, 428, [
        (0, (255, 255, 255)), (0.5, (232, 241, 255)), (0.54, (178, 203, 240)),
        (1, (240, 247, 255))], stroke=18)

    # The letters rise towards the right
    return image.rotate(3.2, resample=Image.BICUBIC)

#################
### Execution ###
#################


LAYERS = {
    "background": (create_background, "background.jpg"),
    "rays": (create_rays, "rays.png"),
    "medal": (create_medal, "medal.png"),
    "team": (create_team, "team.png"),
    "logo": (create_logo, "logo.png")
}

if __name__ == "__main__":
    TITLE_FOLDER.mkdir(exist_ok=True)
    for layer_id in sys.argv[1:] or LAYERS:
        rd.seed(12)
        function, file_name = LAYERS[layer_id]
        layer_image = function()
        if file_name == "logo.png":
            layer_image = layer_image.crop(layer_image.getbbox())
        layer_image.save(TITLE_FOLDER / file_name, quality=90, optimize=True)
        print(f"{file_name} saved")
