"""
Export the chosen images in one archive, to compare their style or to send them to somebody.
"""

###############
### Imports ###
###############

### Python imports ###

import io
import json
import zipfile
from pathlib import Path

### Dependencies ###

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps
)

### Local imports ###

import generate_images as kit

#################
### Constants ###
#################

# Beginning of the names of the exported images, with the title of their sheets
SECTIONS = {
    "backgrounds/arena_": "arenes", "backgrounds/": "decors", "title/": "titre",
    "references/": "personnages"}
# Maximum size of the exported images, whose archive must be light enough to be sent
MAX_SIZE = 1280
QUALITY = 88
# Number of columns and of rows of the sheets, and size of their cells
GRIDS = {"arenes": (3, 3, 600, 343), "personnages": (5, 3, 340, 340)}
DEFAULT_GRID = (6, 2, 300, 533)
LABEL_HEIGHT = 34
MARGIN = 10

#################
### Functions ###
#################


def get_section(name: str) -> str | None:
    return next((section for start, section in SECTIONS.items() if name.startswith(start)), None)


def open_image(path: Path) -> Image.Image:
    """
    Open a variant, without its background on a neutral colour if it has been removed.
    """
    cutout = kit.get_cutout_path(path)
    if not cutout.exists():
        return Image.open(path).convert("RGB")
    image = Image.open(cutout).convert("RGBA")
    result = Image.new("RGBA", image.size, kit.BACKGROUND_COLOR)
    return Image.alpha_composite(result, image).convert("RGB")


def encode(image: Image.Image) -> bytes:
    content = io.BytesIO()
    image.save(content, "JPEG", quality=QUALITY)
    return content.getvalue()


def create_sheets(section: str, images: dict[str, Image.Image]) -> list[Image.Image]:
    """
    Put the images of a section side by side, with their name.
    """
    columns, rows, width, height = GRIDS.get(section, DEFAULT_GRID)
    font = ImageFont.truetype(str(kit.FONT_PATH), 20)
    items = list(images.items())
    sheets = []
    for start in range(0, len(items), columns * rows):
        part = items[start:start + columns * rows]
        number_rows = -(-len(part) // columns)
        sheet = Image.new("RGB", (
            columns * (width + MARGIN) + MARGIN,
            number_rows * (height + LABEL_HEIGHT + MARGIN) + MARGIN), "#141D2E")
        draw = ImageDraw.Draw(sheet)
        for index, (name, image) in enumerate(part):
            x = MARGIN + index % columns * (width + MARGIN)
            y = MARGIN + index // columns * (height + LABEL_HEIGHT + MARGIN)
            thumbnail = ImageOps.contain(image, (width, height), Image.Resampling.LANCZOS)
            sheet.paste(thumbnail, (x + (width - thumbnail.width) // 2, y))
            draw.text((x + width / 2, y + height + 5), name, font=font, fill="white", anchor="ma")
        sheets.append(sheet)
    return sheets


def create_archive(images: dict[str, dict]) -> bytes:
    """
    Create an archive with the chosen places, arenas, title and references of the characters.

    Parameters
    ----------
    images : dict[str, dict]
        Descriptions of all the images.

    Returns
    -------
    bytes
        Content of a zip file with the reduced images, sheets comparing them, and their
        descriptions.
    """
    choices = kit.get_choices()
    sections: dict[str, dict[str, Image.Image]] = {}
    descriptions = {}
    for name, image in images.items():
        section = get_section(name)
        if section is None or name not in choices:
            continue
        # The harmonized place replaces the original one
        path = kit.get_final_variant(name)
        if path is None:
            continue
        label = Path(name).stem
        reduced = open_image(path)
        size = reduced.size
        reduced.thumbnail((MAX_SIZE, MAX_SIZE), Image.Resampling.LANCZOS)
        sections.setdefault(section, {})[label] = reduced
        descriptions[name] = {
            "variant": int(path.stem), "model": kit.get_model_name(path), "size": size,
            "kind": image["kind"], "prompt": image["prompt"]}
    if descriptions == {}:
        raise SystemExit("Choisissez d'abord au moins un décor, une arène ou un personnage.")

    content = io.BytesIO()
    # The images are already compressed
    with zipfile.ZipFile(content, "w", zipfile.ZIP_STORED) as archive:
        for section, section_images in sections.items():
            for index, sheet in enumerate(create_sheets(section, section_images), start=1):
                archive.writestr(f"planches/{section}_{index}.jpg", encode(sheet))
            for label, image in section_images.items():
                archive.writestr(f"{section}/{label}.jpg", encode(image))
        archive.writestr(
            "descriptions.json", json.dumps(descriptions, indent=4, ensure_ascii=False))
    return content.getvalue()
