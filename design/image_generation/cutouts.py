"""
Remove the pieces of background which are left between the locks of hair of the characters.

The model removing the background does not see them, because they are surrounded by the hair.
"""

###############
### Imports ###
###############

### Dependencies ###

import numpy as np
from PIL import (
    Image,
    ImageFilter
)

#################
### Constants ###
#################

# The following sizes are in proportion of the width of the image
# Maximum distance between a gap and the outside of the character
MAX_DISTANCE = 0.05
# Softness of the edge of a gap, and of the noise which is ignored
EDGE, SMOOTHING = 0.0012, 0.0015
# Minimum area of a gap, in proportion of the one of the image
MIN_AREA = 0.00002
# The background is a plain grey, whose brightness can be slightly different between the locks:
# maximum difference between its colours, with its brightness, and between neighbours
GREY_TOLERANCE, BRIGHTNESS_TOLERANCE, FLAT_TOLERANCE = 14, 25, 10
# Maximum difference with the colour of a gap to belong to it
GROWTH_TOLERANCE = 20

#################
### Functions ###
#################


def find_background(image: Image.Image) -> np.ndarray:
    """
    Get the colour of the plain background of a portrait, from its two upper corners.
    """
    array = np.asarray(image.convert("RGB"), dtype=np.float32)
    size = max(image.width // 20, 1)
    corners = np.concatenate([
        array[:size, :size].reshape(-1, 3), array[:size, -size:].reshape(-1, 3)])
    return np.median(corners, axis=0)


def expand(mask: np.ndarray, distance: int) -> np.ndarray:
    """
    Add to a mask the pixels around it.
    """
    image = Image.fromarray(mask.astype(np.uint8) * 255)
    for _ in range(distance):
        image = image.filter(ImageFilter.MaxFilter(3))
    return np.asarray(image) > 0


def find_groups(mask: np.ndarray, min_size: float) -> list[np.ndarray]:
    """
    Get the coordinates of the groups of neighbours which have enough pixels.
    """
    remaining = set(map(tuple, np.argwhere(mask)))
    groups = []
    while remaining:
        group, waiting = [], [remaining.pop()]
        while waiting:
            y, x = waiting.pop()
            group.append((y, x))
            for neighbour in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if neighbour in remaining:
                    remaining.remove(neighbour)
                    waiting.append(neighbour)
        if len(group) >= min_size:
            groups.append(np.array(group))
    return groups


def remove_gaps(
        cutout: Image.Image, background: np.ndarray, bottom: float) -> Image.Image:
    """
    Make transparent the pieces of background left between the locks of hair.

    Parameters
    ----------
    cutout : Image.Image
        Character on a transparent background.
    background : np.ndarray
        Colour of the background before its removal.
    bottom : float
        Lowest position of the hair, in proportion of the height, to ignore the clothes.

    Returns
    -------
    Image.Image
        Character without these pieces.
    """
    array = np.asarray(cutout.convert("RGBA")).astype(np.float32)
    color, alpha = array[..., :3], array[..., 3]
    height, width = alpha.shape
    outside = expand(alpha < 20, round(MAX_DISTANCE * width))
    # The noise of the background is ignored
    smooth = np.asarray(cutout.convert("RGB").filter(ImageFilter.GaussianBlur(SMOOTHING * width)))
    smooth = smooth.astype(np.float32)
    brightness = smooth.mean(axis=2)
    image = Image.fromarray(brightness.astype(np.uint8))
    contrast = np.asarray(image.filter(ImageFilter.MaxFilter(3))).astype(int) - \
        np.asarray(image.filter(ImageFilter.MinFilter(3)))
    gaps = (smooth.max(axis=2) - smooth.min(axis=2) < GREY_TOLERANCE) & outside & (alpha > 0) & (
        np.abs(brightness - background.mean()) < BRIGHTNESS_TOLERANCE) & (contrast < FLAT_TOLERANCE)
    gaps[round(bottom * height):] = False

    for group in find_groups(gaps, MIN_AREA * height * width):
        gap_color = np.median(color[group[:, 0], group[:, 1]], axis=0)
        difference = np.abs(color - gap_color).max(axis=2)
        # The gap is extended until the outline of the hair
        allowed = (difference < GROWTH_TOLERANCE) & outside & (
            color.max(axis=2) - color.min(axis=2) < GREY_TOLERANCE)
        gap = np.zeros_like(gaps)
        gap[group[:, 0], group[:, 1]] = True
        size = 0
        while gap.sum() > size:
            size = gap.sum()
            # One pixel at a time, to not cross the outline
            gap |= expand(gap, 1) & allowed
        # The small holes left by the noise are filled
        gap = ~expand(~expand(gap, 1), 1)
        # The edge is smooth, like the one of the rest of the character
        edge = Image.fromarray(expand(gap, 1).astype(np.uint8) * 255)
        edge = np.asarray(edge.filter(ImageFilter.GaussianBlur(EDGE * width)), dtype=np.float32)
        array[..., 3] *= 1 - edge / 255
    return Image.fromarray(np.rint(array).astype(np.uint8), "RGBA")
