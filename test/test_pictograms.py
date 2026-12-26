"""
Check the animated pictograms of the sports.
"""

###############
### Imports ###
###############

### Python imports ###

import unittest
from math import isfinite

### Local imports ###

import test
from tools.data_structures import SPORTS
from tools.pictograms import (
    PICTOGRAMS,
    get_pictogram
)

#################
### Constants ###
#################

NUMBER_INSTANTS = 60

#################
### Functions ###
#################


def is_convex(points: list[tuple[float, float]]) -> bool:
    """
    Check that a polygon always turns in the same direction.
    """
    signs = set()
    for index in range(len(points)):
        (x_1, y_1), (x_2, y_2), (x_3, y_3) = (
            points[(index + shift) % len(points)] for shift in range(3))
        product = (x_2 - x_1) * (y_3 - y_2) - (y_2 - y_1) * (x_3 - x_2)
        if abs(product) > 0.05:
            signs.add(product > 0)
    return len(signs) <= 1

###############
### Classes ###
###############


class TestPictograms(unittest.TestCase):

    def test_all_sports_have_a_pictogram(self):
        self.assertEqual(set(PICTOGRAMS), set(SPORTS))

    def test_shapes(self):
        for sport_id, (function, _) in PICTOGRAMS.items():
            for index in range(NUMBER_INSTANTS):
                for kind, points, size, _ in function(index / NUMBER_INSTANTS).shapes:
                    with self.subTest(sport_id=sport_id, index=index, kind=kind):
                        self.assertTrue(all(
                            isfinite(value) for point in points for value in point))
                        self.assertGreaterEqual(size, 0)
                        if kind == "polygon":
                            self.assertTrue(is_convex(points), points)

    def test_loops_have_no_jump(self):
        # The hips are the first point of the torso, whose width does not change
        for sport_id, (function, duration) in PICTOGRAMS.items():
            def get_torsos(time: float) -> list[tuple[float, float]]:
                return [
                    points[0] for kind, points, size, color in function(time).shapes
                    if kind == "line" and color == "white" and len(points) == 2 and size > 7]
            before, after = get_torsos(0.999), get_torsos(0)
            if sport_id == "high-jump":
                # The athlete begins again outside of the image
                continue
            self.assertEqual(len(before), len(after), sport_id)
            for (x_1, y_1), (x_2, y_2) in zip(before, after):
                self.assertLess(abs(x_1 - x_2) + abs(y_1 - y_2), 2, sport_id)

    def test_time_is_periodic(self):
        for sport_id, (_, duration) in PICTOGRAMS.items():
            first = get_pictogram(sport_id, 0.31 * duration).shapes
            second = get_pictogram(sport_id, 3.31 * duration).shapes
            self.assertEqual(len(first), len(second), sport_id)


if __name__ == "__main__":
    unittest.main()
