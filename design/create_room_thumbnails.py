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
import os
import sys

sys.path.append(".")

### Dependencies ###

from PIL import Image, ImageOps

### Local imports ###

from tools.path import (
    PATH_BACKGROUNDS,
    PATH_ROOMS_DICT,
    PATH_SPORTS_COMPLEX_DICT,
    PATH_THUMBNAILS,
    get_background_path
)

#################
### Constants ###
#################

SIZE_THUMBNAIL = 200

#################
### Functions ###
#################


def create_thumbnail(path: str) -> Image.Image:
    """
    Crop the center of an image in a small square.
    """
    with Image.open(path) as image:
        return ImageOps.fit(image.convert("RGB"), (SIZE_THUMBNAIL, SIZE_THUMBNAIL))


def get_images() -> dict[str, str]:
    """
    Get the path of the complete image of each thumbnail.
    """
    with open(PATH_ROOMS_DICT, encoding="utf-8") as file:
        images = {room_id: get_background_path(room_id) for room_id in json.load(file)}
    with open(PATH_SPORTS_COMPLEX_DICT, encoding="utf-8") as file:
        levels = list(json.load(file))
    for level in levels:
        images[f"sport_complex_{level}"] = PATH_BACKGROUNDS + f"sport_complex_{level}.jpg"
    return images


#################
### Execution ###
#################

if __name__ == "__main__":
    os.makedirs(PATH_THUMBNAILS, exist_ok=True)
    for name, path in get_images().items():
        create_thumbnail(path=path).save(PATH_THUMBNAILS + name + ".jpg", quality=88)
