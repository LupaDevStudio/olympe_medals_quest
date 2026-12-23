"""
Check the generation of the portraits of the athletes.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import unittest

### Local imports ###

import test
from lupa_libraries.face_generator import (
    MOODS,
    Portrait
)
from lupa_libraries.face_generator.face_generator import (
    BEARDS,
    CLOTHES,
    EYEBROWS,
    EYES,
    HAIRCUTS,
    HEADS,
    IMAGE_SIZE,
    MOUTHS,
    NOSES
)
from tools.data_structures import (
    Athlete
)
from tools.olympe import (
    delete_portrait
)

###############
### Classes ###
###############


class TestPortraits(unittest.TestCase):

    def test_all_shapes_can_be_drawn(self):
        for gender in ("male", "female"):
            for feature, shapes in {
                    "head": HEADS[gender], "eyes": EYES, "eyebrows": EYEBROWS[gender],
                    "nose": NOSES, "mouth": MOUTHS[gender], "haircut": HAIRCUTS[gender],
                    "beard": BEARDS, "clothes": CLOTHES}.items():
                for shape in shapes:
                    with self.subTest(gender=gender, feature=feature, shape=shape):
                        portrait = Portrait(gender=gender, seed=0, **{feature: shape})
                        self.assertEqual(portrait.draw().size, IMAGE_SIZE)

    def test_same_seed_gives_same_portrait(self):
        for mood in MOODS:
            first = Portrait(gender="female", seed="id").draw(mood=mood)
            second = Portrait(gender="female", seed="id").draw(mood=mood)
            self.assertEqual(first.tobytes(), second.tobytes())

    def test_portrait_follows_state_of_athlete(self):
        athlete = Athlete(dict_to_load={"gender": "male", "age": 25})
        set_images = {athlete.image}
        athlete.fatigue = 0.9
        set_images.add(athlete.image)
        athlete.health["is_hurt"] = True
        set_images.add(athlete.image)
        self.assertEqual(len(set_images), 3)
        for image in set_images:
            self.assertTrue(os.path.exists(image))
        delete_portrait(athlete=athlete)
        for image in set_images:
            self.assertFalse(os.path.exists(image))


if __name__ == "__main__":
    unittest.main()
