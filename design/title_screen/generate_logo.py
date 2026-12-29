"""
Script to draw the logo displayed on the title screen:

    python design/title_screen/generate_logo.py
"""

###############
### Imports ###
###############

### Python imports ###

from pathlib import Path

### Dependencies ###

import numpy as np
from PIL import (
    Image,
    ImageChops,
    ImageDraw,
    ImageFilter,
    ImageFont
)

#################
### Constants ###
#################

ROOT_FOLDER = Path(__file__).resolve().parents[2]
LOGO_PATH = ROOT_FOLDER / "resources" / "images" / "title" / "logo.png"
FONT_PATH = str(ROOT_FOLDER / "resources" / "fonts" / "Oxanium-ExtraBold.ttf")
LOGO_SIZE = (1400, 620)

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


if __name__ == "__main__":
    logo = create_logo()
    logo.crop(logo.getbbox()).save(LOGO_PATH, optimize=True)
