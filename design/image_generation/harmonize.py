"""
Give the same rendering to all the places: fewer photographic textures, and the same shadows.

These functions do not use any model. They prepare the images, which can then be slightly drawn
again by a model with the same description of style for all of them.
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

LUMINANCE = np.array([0.299, 0.587, 0.114])
# Radius of the smoothing, in proportion of the width of the image
SMOOTHING_RADIUS = 0.005
# The darkest shadows of the office of Olympe, which are never black. Those of the night are deeper
DAY_SHADOW, NIGHT_SHADOW = 30, 14
NIGHT_LUMINANCE = 80
# Blue tint of these shadows
SHADOW_TINT = np.array([0.8, 1, 1.25])
# The same shadows at the end, when the veil which they put on the image is removed
FINAL_SHADOWS = {DAY_SHADOW: 16, NIGHT_SHADOW: 9}
# Under this mean luminance, a place cannot be seen on a phone
MIN_LUMINANCE = 16
# Radius of the details which a model is allowed to change, in proportion of the width
DETAILS_RADIUS = 0.04

#################
### Functions ###
#################


def to_array(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("RGB"), dtype=np.float32)


def to_image(array: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.rint(array), 0, 255).astype(np.uint8))


def blur_box(array: np.ndarray, radius: int) -> np.ndarray:
    """
    Get the mean of the pixels around each one.
    """
    for axis in (0, 1):
        padding = [(radius + 1, radius) if index == axis else (0, 0) for index in range(array.ndim)]
        total = np.cumsum(np.pad(array, padding, mode="edge"), axis=axis, dtype=np.float64)
        size = 2 * radius + 1
        end = np.take(total, range(size, total.shape[axis]), axis=axis)
        start = np.take(total, range(total.shape[axis] - size), axis=axis)
        array = (end - start) / size
    return array


def smooth_textures(image: Image.Image, strength: float) -> Image.Image:
    """
    Remove the small textures of an image, such as the grain of the stones, and keep its edges.

    Parameters
    ----------
    image : Image.Image
        Image of a place.
    strength : float
        Contrast under which a detail is removed, between 0 and 1.

    Returns
    -------
    Image.Image
        Image with plain surfaces.
    """
    # The square root gives the same importance to the details of the dark areas
    array = np.sqrt(to_array(image) / 255)
    guide = array @ LUMINANCE
    radius = max(round(SMOOTHING_RADIUS * min(image.size)), 1)
    # Guided filter: each area is described by a linear function of its luminance
    mean = blur_box(guide, radius)
    variance = blur_box(guide * guide, radius) - mean * mean
    channels = []
    for index in range(3):
        channel = array[..., index]
        channel_mean = blur_box(channel, radius)
        slope = (blur_box(guide * channel, radius) - mean * channel_mean) / (
            variance + strength * strength)
        offset = channel_mean - slope * mean
        channels.append(blur_box(slope, radius) * guide + blur_box(offset, radius))
    return to_image(255 * np.clip(np.stack(channels, axis=-1), 0, 1)**2)


def match_shadows(image: Image.Image, saturation: float = 1) -> Image.Image:
    """
    Give to an image the soft blue shadows of the office, and change its saturation.
    """
    array = to_array(image)
    luminance = array @ LUMINANCE
    mean = luminance.mean()
    if mean < MIN_LUMINANCE:
        gamma = np.log(MIN_LUMINANCE / 255) / np.log(max(mean, 1) / 255)
        array = 255 * (array / 255)**gamma
        luminance = array @ LUMINANCE
    target = DAY_SHADOW if mean > NIGHT_LUMINANCE else NIGHT_SHADOW
    lift = max(target - np.percentile(luminance, 1), 0) * SHADOW_TINT
    array = array + lift * (1 - array / 255)
    grey = (array @ LUMINANCE)[..., None]
    return to_image(grey + saturation * (array - grey))


def remove_veil(image: Image.Image) -> Image.Image:
    """
    Give back its depth and its sharpness to a place drawn again by the model.

    Only the shadows become darker, and their blue tint is kept.
    """
    array = to_array(image) / 255
    luminance = array @ LUMINANCE
    target = FINAL_SHADOWS[DAY_SHADOW if 255 * luminance.mean() > NIGHT_LUMINANCE else NIGHT_SHADOW]
    darkest = np.percentile(luminance, 1)
    # A place without any dark area has not any veil
    excess = max(darkest - target / 255, 0) if darkest < 1.3 * DAY_SHADOW / 255 else 0
    wanted = np.clip(luminance - excess * np.clip(1 - luminance, 0, 1)**2, 0, 1)
    ratio = (wanted / np.maximum(luminance, 1e-3))[..., None]
    result = to_image(255 * array * ratio)
    return result.filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=1))


def prepare_place(image: Image.Image, smoothing: float, saturation: float) -> Image.Image:
    """
    Get a place with plain surfaces and with the shadows of the office.
    """
    if smoothing > 0:
        image = smooth_textures(image, smoothing)
        # The edges become slightly soft
        image = image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=60, threshold=2))
    return match_shadows(image, saturation)


def keep_colors(reference: Image.Image, image: Image.Image) -> Image.Image:
    """
    Give to an image the colours and the light of another one, but not its details.

    The model often changes the colours of a place when it draws it again.
    """
    reference = reference.convert("RGB").resize(image.size, Image.Resampling.LANCZOS)
    blur = ImageFilter.GaussianBlur(DETAILS_RADIUS * min(image.size))
    return to_image(
        to_array(image) - to_array(image.convert("RGB").filter(blur)) +
        to_array(reference.filter(blur)))


def fill_hole(borders: np.ndarray) -> np.ndarray:
    """
    Fill an area with a smooth gradient between its borders.

    Parameters
    ----------
    borders : np.ndarray
        Area whose first and last rows and columns are kept. What is inside is ignored.

    Returns
    -------
    np.ndarray
        Filled area.
    """
    height, width = borders.shape[:2]
    rows = np.linspace(0, 1, height)[:, None, None]
    columns = np.linspace(0, 1, width)[None, :, None]
    result = np.array(borders, dtype=np.float64)
    vertical = (1 - rows) * result[:1] + rows * result[-1:]
    horizontal = (1 - columns) * result[:, :1] + columns * result[:, -1:]
    result[1:-1, 1:-1] = (vertical + horizontal)[1:-1, 1:-1] / 2
    for _ in range(min(4 * max(height, width)**2, 6000)):
        result[1:-1, 1:-1] = (
            result[:-2, 1:-1] + result[2:, 1:-1] + result[1:-1, :-2] + result[1:-1, 2:]) / 4
    return result


def repair(image: Image.Image, repairs: list[dict]) -> Image.Image:
    """
    Remove some details of an image, such as false words.

    Parameters
    ----------
    image : Image.Image
        Image to correct.
    repairs : list[dict]
        Areas to remove, one after the other. "box" gives the left, the top, the right and the
        bottom in proportion of the image. The area is filled with the colours around it, or with
        another part of the image if "source" gives its left and its top. This part can be
        mirrored with "is_mirrored".

    Returns
    -------
    Image.Image
        Corrected image.
    """
    array = to_array(image).astype(np.float64)
    height, width = array.shape[:2]
    for element in repairs:
        left, top, right, bottom = (
            round(value * size) for value, size in zip(element["box"], 2 * (width, height)))
        area = array[top:bottom, left:right]
        patch = np.zeros_like(area)
        if "source" in element:
            x, y = round(element["source"][0] * width), round(element["source"][1] * height)
            patch = array[y:y + area.shape[0], x:x + area.shape[1]].copy()
            if element.get("is_mirrored", False):
                patch = patch[:, ::-1]
        # The light of the patch is adapted to its new place
        array[top:bottom, left:right] = patch + fill_hole(area - patch)
    return to_image(array)
