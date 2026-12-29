"""
Module to generate the portraits of the athletes.

A portrait is a stack of PNG layers drawn by `design/face_generator/build_assets.py`. The layers in
gray levels are colored here, so that every haircut or cloth exists in all colors.
A portrait only depends on its seed: the same athlete can be drawn again in another mood.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import random
from functools import lru_cache
from typing import Literal

### Dependencies ###

from PIL import (
    Image,
    ImageChops,
    ImageOps
)

#################
### Constants ###
#################

### Paths ###

RESOURCES_FOLDER = os.path.join(os.path.dirname(__file__), "resources")

### Size ###

IMAGE_SIZE = (400, 400)

### Moods ###

Mood = Literal["normal", "tired", "hurt"]
MOODS = ("normal", "tired", "hurt")

### Colors ###

SKIN_COLORS = [
    "#f7d7c0", "#f3cba9", "#eebd94", "#e2ab7d", "#d19a6b",
    "#bd8458", "#a87149", "#91603d", "#7b4f33", "#66402a"]
# From this index, the skin is considered as dark
INDEX_DARK_SKIN = 6

NATURAL_HAIR_COLORS = [
    "#2a2430", "#35272a", "#4a3027", "#6b4229", "#8b5a35", "#a8683a",
    "#c4552d", "#a23b26", "#d59a4a", "#e6bf6d", "#f0d894"]
DARK_HAIR_COLORS = ["#2a2430", "#35272a", "#3b2a25", "#4a3027"]
FANCY_HAIR_COLORS = [
    "#2f7fa3", "#3d5bb5", "#7a4fb0", "#d9548f", "#e98aa8", "#38a08a", "#b9c4d6", "#c43a4e"]
OLD_HAIR_COLORS = ["#8d8f98", "#b5b7bf", "#d3d3d6"]
PROBABILITY_FANCY_HAIR = 0.22

EYES_COLORS = [
    "#6b4226", "#7f5530", "#4b3224", "#3f7d4e", "#5f8f4a", "#3a76b8", "#4fa3cf", "#7a8794", "#b07a32"]

# Main fabric and details
CLOTHES_COLORS = [
    ("#247a91", "#f4f6f8"), ("#1f3a5f", "#e8b84a"), ("#c8403f", "#f6f1e7"), ("#f1f3f6", "#247a91"),
    ("#2f9e76", "#f4f6f8"), ("#e98a35", "#27364a"), ("#6a4c9c", "#e9d9f7"), ("#2b2f3a", "#e0564f"),
    ("#e8b93f", "#2a4a73"), ("#d9628f", "#fbe9f0"), ("#5aa7d6", "#1f3a5f"), ("#8fae3f", "#2f3d2a")]
HEADBAND_COLORS = ["#e0564f", "#f4f6f8", "#247a91", "#e8b84a", "#2b2f3a"]

### Shapes ###

HEADS = {
    "female": ["oval", "round", "heart", "oval", "long"],
    "male": ["oval", "square", "round", "long", "square"]}
EYES = ["almond", "round", "narrow", "hooded", "monolid", "downturned"]
EYEBROWS = {
    "female": ["arched", "thin", "soft", "straight"],
    "male": ["straight", "thick", "angled", "soft"]}
NOSES = ["button", "straight", "wide", "pointed", "aquiline", "small"]
MOUTHS = {
    "female": ["smile", "grin", "teeth", "smirk", "neutral", "full", "full"],
    "male": ["smile", "grin", "teeth", "smirk", "neutral"]}
BEARDS = ["full", "stubble", "goatee", "moustache", "chin"]
PROBABILITY_BEARD = 0.4
CLOTHES = ["tshirt", "vneck", "tracksuit", "tank", "hoodie", "polo"]

HAIRCUTS = {
    "female": [
        "long_straight", "long_fringe", "wavy", "bob", "ponytail", "pigtails", "bun", "afro",
        "curly_long", "braids", "pixie", "side_swept", "half_up", "curly_short", "undercut"],
    "male": [
        "crew", "buzz", "side_part", "spiky", "undercut", "messy", "curly_short", "slick_back",
        "mohawk", "quiff", "fade_curls", "bowl", "afro", "braids", "bun", "bald"]}
# Haircuts which don't leave enough space for a headband
HAIRCUTS_WITHOUT_HEADBAND = [
    "long_fringe", "bowl", "bald", "buzz", "mohawk", "messy", "side_swept", "pixie", "spiky"]

### Accessories ###

PROBABILITY_ACCESSORIES = {
    "glasses": 0.12,
    "headband": 0.18,
    "earrings": 0.35,
    "freckles": 0.18,
    "mole": 0.08,
    "scar": 0.05
}

# Ages from which the athletes have gray hair or lines on the face
AGE_GRAY_HAIR = 42
AGE_LINES = 36
AGE_BEARD = 20

SHADOW_HAIR_OFFSET = 7
SHADOW_HAIR_OPACITY = 0.45

#################
### Functions ###
#################


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    """
    Convert an hexadecimal color to a tuple.

    Parameters
    ----------
    color : str
        Color such as "#247a91".

    Returns
    -------
    tuple[int, int, int]
        Red, green and blue between 0 and 255.
    """
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def mix_colors(first: str, second: str, ratio: float) -> tuple[int, int, int]:
    """
    Mix two colors.

    Parameters
    ----------
    first : str
        Hexadecimal color.
    second : str
        Hexadecimal color.
    ratio : float
        Part of the second color, between 0 and 1.

    Returns
    -------
    tuple[int, int, int]
        Color mixed.
    """
    return tuple(
        round(a * (1 - ratio) + b * ratio)
        for a, b in zip(hex_to_rgb(first), hex_to_rgb(second)))


def get_age_stage(age: int) -> int:
    """
    Indicate the stage of life of an athlete. The portrait changes only between two stages.

    Parameters
    ----------
    age : int
        Age of the athlete.

    Returns
    -------
    int
        Number between 0 and 3.
    """
    return sum(age >= limit for limit in (AGE_BEARD, AGE_LINES, AGE_GRAY_HAIR))


@lru_cache(maxsize=64)
def load_layer(name: str) -> Image.Image:
    """
    Load a layer of the resources.

    Parameters
    ----------
    name : str
        Path of the layer in the resources, without extension.

    Returns
    -------
    Image.Image
        Layer, in gray levels or in full color.
    """
    with Image.open(os.path.join(RESOURCES_FOLDER, name + ".png")) as image:
        image.load()
        return image


def color_layer(layer: Image.Image, color: str) -> Image.Image:
    """
    Color a layer in gray levels.

    Parameters
    ----------
    layer : Image.Image
        Layer whose gray 128 represents the main color.
    color : str
        Hexadecimal color.

    Returns
    -------
    Image.Image
        Colored layer.
    """
    gray, alpha = layer.split()
    # The shadows are slightly blue and the lights slightly yellow
    colored = ImageOps.colorize(
        gray,
        black=mix_colors(color, "#140b1e", 0.86),
        mid=hex_to_rgb(color),
        white=mix_colors(color, "#fff8e8", 0.85))
    colored.putalpha(alpha)
    return colored

###############
### Classes ###
###############


class Portrait:
    """
    Class representing the portrait of an athlete.

    Parameters
    ----------
    gender : Literal["male", "female"] | None, optional (default is None)
        Gender of the athlete, chosen with the seed if None.
    seed : str | int | None, optional (default is None)
        Seed of the portrait. The same seed always gives the same face.
    age : int, optional (default is 25)
        Age of the athlete.
    **features
        Features to impose instead of choosing them randomly, among the attributes of the class
        (for example `haircut="bob"` or `eyes_color="#3a76b8"`).
    """

    def __init__(
            self,
            gender: Literal["male", "female"] | None = None,
            seed: str | int | None = None,
            age: int = 25,
            **features) -> None:

        # Don't modify the global random generator
        rng = random.Random(seed)
        gender_drawn = rng.choice(["male", "female"])
        self.gender = gender if gender else gender_drawn
        self.age = age

        ### Colors ###

        index_skin = rng.randrange(len(SKIN_COLORS))
        self.skin_color = SKIN_COLORS[index_skin]
        is_dark = index_skin >= INDEX_DARK_SKIN
        natural_color = rng.choice(DARK_HAIR_COLORS if is_dark else NATURAL_HAIR_COLORS)
        fancy_color = rng.choice(FANCY_HAIR_COLORS)
        old_color = rng.choice(OLD_HAIR_COLORS)
        self.hair_color = fancy_color if rng.random() < PROBABILITY_FANCY_HAIR else natural_color
        if age >= AGE_GRAY_HAIR:
            self.hair_color = old_color
        self.eyes_color = rng.choice(EYES_COLORS[:3] if is_dark else EYES_COLORS)
        self.clothes_colors = rng.choice(CLOTHES_COLORS)
        self.headband_color = rng.choice(HEADBAND_COLORS)

        ### Shapes ###

        self.head = rng.choice(HEADS[self.gender])
        self.eyes = rng.choice(EYES)
        self.eyebrows = rng.choice(EYEBROWS[self.gender])
        self.nose = rng.choice(NOSES)
        self.mouth = rng.choice(MOUTHS[self.gender])
        self.haircut = rng.choice(HAIRCUTS[self.gender])
        self.clothes = rng.choice(CLOTHES)
        beard = rng.choice(BEARDS)
        has_beard = rng.random() < PROBABILITY_BEARD
        self.beard = beard if has_beard and self.gender == "male" and age >= AGE_BEARD else None

        ### Small variations of position, in pixels ###

        self.eyes_y_offset = rng.randint(-3, 3)
        self.eyebrows_y_offset = rng.randint(-3, 3)
        self.nose_y_offset = rng.randint(-2, 3)
        self.mouth_y_offset = rng.randint(-2, 3)

        ### Accessories ###

        self.accessories = [
            name for name, probability in PROBABILITY_ACCESSORIES.items()
            if rng.random() < probability]
        self.glasses = rng.choice(["glasses_round", "glasses_square"])
        self.earrings = rng.choice(["earrings", "studs"])

        ### Features imposed ###

        for name, value in features.items():
            if not hasattr(self, name):
                raise ValueError(f"The feature {name} does not exist.")
            setattr(self, name, value)

    def draw(self, mood: Mood = "normal") -> Image.Image:
        """
        Draw the portrait.

        Parameters
        ----------
        mood : Literal["normal", "tired", "hurt"], optional (default is "normal")
            State of the athlete.

        Returns
        -------
        Image.Image
            Portrait with a transparent background.
        """
        if mood not in MOODS:
            raise ValueError(f"The mood {mood} does not exist.")
        image = Image.new("RGBA", IMAGE_SIZE, color=(0, 0, 0, 0))

        def paste(name: str, color: str | None = None, y_offset: int = 0) -> None:
            layer = load_layer(name)
            if color is not None:
                layer = color_layer(layer=layer, color=color)
            if y_offset >= 0:
                image.alpha_composite(layer, dest=(0, y_offset))
            else:
                image.alpha_composite(layer, source=(0, -y_offset))

        ### Behind the head ###

        if self.__has_hair_layer("back"):
            paste(f"hair/{self.haircut}_back", self.hair_color)

        ### Body ###

        paste("body/neck", self.skin_color)
        paste(f"body/{self.clothes}_primary", self.clothes_colors[0])
        paste(f"body/{self.clothes}_secondary", self.clothes_colors[1])

        ### Head ###

        paste(f"head/{self.head}", self.skin_color)
        self.__draw_shadow_of_hair(image)
        if self.skin_color in SKIN_COLORS[:INDEX_DARK_SKIN]:
            paste("mouth/blush")
        for accessory in ("freckles", "mole"):
            if accessory in self.accessories:
                paste(f"extra/{accessory}", self.skin_color)
        if self.age >= AGE_LINES:
            paste("extra/age_lines", self.skin_color)
        if mood == "tired":
            paste("extra/eye_bags", self.skin_color, y_offset=self.eyes_y_offset)

        ### Face ###

        if self.beard is not None:
            self.__draw_beard(image)
        paste(f"nose/{self.nose}", self.skin_color, y_offset=self.nose_y_offset)
        paste(
            f"mouth/{self.mouth if mood == 'normal' else mood}", y_offset=self.mouth_y_offset)
        if mood == "hurt":
            paste("eye/closed", self.skin_color, y_offset=self.eyes_y_offset)
        else:
            paste(f"eye/{self.eyes}_white", y_offset=self.eyes_y_offset)
            paste(f"eye/{self.eyes}_iris", self.eyes_color, y_offset=self.eyes_y_offset)
            paste(f"eye/{self.eyes}_line", y_offset=self.eyes_y_offset)
            if mood == "tired":
                paste("eye/eyelid", self.skin_color, y_offset=self.eyes_y_offset)
            elif self.gender == "female":
                paste("eye/lashes", y_offset=self.eyes_y_offset)
        paste(
            f"eyebrow/{self.eyebrows}", self.hair_color,
            y_offset=self.eyebrows_y_offset)
        if "scar" in self.accessories:
            paste("extra/scar", self.skin_color)

        ### Before the head ###

        if "glasses" in self.accessories:
            paste(f"extra/{self.glasses}", y_offset=self.eyes_y_offset)
        if self.__has_hair_layer("front"):
            paste(f"hair/{self.haircut}_front", self.hair_color)
        if self.__has_hair_layer("over"):
            paste(f"hair/{self.haircut}_over", self.hair_color)
        if self.gender == "female" and "earrings" in self.accessories:
            paste(f"extra/{self.earrings}")

        if mood == "hurt":
            paste("extra/bandage")
            paste("extra/plaster")
        elif "headband" in self.accessories \
                and self.haircut not in HAIRCUTS_WITHOUT_HEADBAND:
            paste("extra/headband", self.headband_color)
        if mood == "tired":
            paste("extra/sweat")

        return image

    def __has_hair_layer(self, layer: str) -> bool:
        return os.path.exists(
            os.path.join(RESOURCES_FOLDER, f"hair/{self.haircut}_{layer}.png"))

    def __draw_shadow_of_hair(self, image: Image.Image) -> None:
        """
        Draw on the forehead the shadow of the hair.
        """
        if not self.__has_hair_layer("front"):
            return
        head = load_layer(f"head/{self.head}").getchannel("A")
        hair = load_layer(f"hair/{self.haircut}_front").getchannel("A")
        mask = ImageChops.multiply(
            ImageChops.offset(hair, 0, SHADOW_HAIR_OFFSET), head)
        mask = mask.point(lambda value: int(value * SHADOW_HAIR_OPACITY))
        shadow = Image.new("RGBA", IMAGE_SIZE, mix_colors(self.skin_color, "#5a1f2e", 0.6))
        shadow.putalpha(mask)
        image.alpha_composite(shadow)

    def __draw_beard(self, image: Image.Image) -> None:
        """
        Draw the beard, limited to the shape of the head.
        """
        beard = color_layer(
            layer=load_layer(f"beard/{self.beard}"), color=self.hair_color)
        head = load_layer(f"head/{self.head}").getchannel("A")
        beard.putalpha(ImageChops.multiply(beard.getchannel("A"), head))
        image.alpha_composite(beard)

    def export_as_png(self, export_path: str, mood: Mood = "normal") -> None:
        """
        Generate the image of the portrait.

        Parameters
        ----------
        export_path : str
            Path to export the image.
        mood : Literal["normal", "tired", "hurt"], optional (default is "normal")
            State of the athlete.
        """
        self.draw(mood=mood).save(export_path)
