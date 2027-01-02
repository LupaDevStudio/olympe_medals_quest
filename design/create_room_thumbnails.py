"""
Script to create the small square images of the rooms, displayed in the folded cards.

Launch it from the root of the repository after changing the background of a room:
python design/create_room_thumbnails.py
"""

###############
### Imports ###
###############

### Python imports ###

import json
from pathlib import Path

### Dependencies ###

from PIL import Image, ImageOps

#################
### Constants ###
#################

RESOURCES_FOLDER = Path(__file__).resolve().parents[1] / "resources"
BACKGROUNDS_FOLDER = RESOURCES_FOLDER / "images" / "backgrounds"
THUMBNAILS_FOLDER = RESOURCES_FOLDER / "images" / "thumbnails"
SIZE_THUMBNAIL = 200

#################
### Functions ###
#################


def load_ids(name: str) -> list[str]:
    """
    Get the keys of a file of the resources.
    """
    return list(json.loads((RESOURCES_FOLDER / name).read_text(encoding="utf-8")))


def create_thumbnail(path: Path) -> Image.Image:
    """
    Crop the center of an image in a small square.
    """
    with Image.open(path) as image:
        # The details of the images as tall as a phone are in their upper half
        center_y = 0.3 if image.height > 1.7 * image.width else 0.5
        return ImageOps.fit(
            image.convert("RGB"), (SIZE_THUMBNAIL, SIZE_THUMBNAIL), centering=(0.5, center_y))


def get_images() -> dict[str, Path]:
    """
    Get the path of the complete image of each thumbnail.
    """
    names = load_ids("rooms.json") + [
        f"sport_complex_{level}" for level in load_ids("sports_complex.json")]
    # The stadium is displayed for the rooms without any image
    return {
        name: next(BACKGROUNDS_FOLDER.glob(f"{name}.*"), BACKGROUNDS_FOLDER / "stadium.jpg")
        for name in names}


#################
### Execution ###
#################

if __name__ == "__main__":
    THUMBNAILS_FOLDER.mkdir(exist_ok=True)
    for name, path in get_images().items():
        create_thumbnail(path=path).save(THUMBNAILS_FOLDER / f"{name}.jpg", quality=88)
