"""
Module describing the animated pictograms of the sports.

A pictogram is a list of simple shapes in a square of 100 units, whose origin is the top left
corner. It is computed for each instant of the loop, between 0 and 1. The athletes are skeletons
whose angles are in degrees: 0 is downwards, 90 is to the right.
"""

###############
### Imports ###
###############

### Python imports ###

from math import acos, atan2, cos, degrees, hypot, pi, radians, sin
from typing import Callable

#################
### Constants ###
#################

Point = tuple[float, float]

### Colors ###

WHITE = "white"
# Limbs behind the body
GREY = "grey"
# Accessories
GOLD = "gold"
# Scenery
BLUE = "blue"
# Outlines and holes
BACKGROUND = "background"

### Proportions of the athletes ###

THIGH, SHIN, UPPER_ARM, FOREARM, TORSO = 13.5, 14, 10, 10, 19
NECK, HEAD = 10.5, 6.6
GROUND = 88

#################
### Functions ###
#################

### Animation ###


def curve(time: float, *values: float) -> float:
    """
    Get the value of a periodic and smooth curve going through regular values.
    """
    number = len(values)
    position = (time % 1) * number
    index = int(position)
    ratio = position - index
    a, b, c, d = (values[(index + shift) % number] for shift in (-1, 0, 1, 2))
    return b + 0.5 * ratio * (
        c - a + ratio * (2 * a - 5 * b + 4 * c - d + ratio * (3 * (b - c) + d - a)))


def keys(time: float, *steps: tuple[float, float]) -> float:
    """
    Get a value going smoothly from one step (time, value) to the next one.
    """
    for (start, first), (end, last) in zip(steps, steps[1:]):
        if start <= time <= end:
            ratio = (time - start) / (end - start)
            return first + (last - first) * ratio**2 * (3 - 2 * ratio)
    return steps[-1][1]


def wave(time: float, number: float = 1, shift: float = 0) -> float:
    return sin(2 * pi * (number * time + shift))


### Geometry ###


def go(point: Point, angle: float, length: float) -> Point:
    """
    Get the point at the given distance and in the given direction.
    """
    return (
        point[0] + length * sin(radians(angle)), point[1] + length * cos(radians(angle)))


def reach(start: Point, end: Point, first: float, second: float, side: int = 1) -> Point:
    """
    Get the two angles of a limb for its extremity to be at the given point.

    Parameters
    ----------
    start : Point
        Beginning of the limb.
    end : Point
        Point to reach.
    first, second : float
        Lengths of the two parts of the limb.
    side : int, optional (default is 1)
        Direction in which the limb is bent, 1 or -1.

    Returns
    -------
    Point
        Angles of the two parts.
    """
    x, y = end[0] - start[0], end[1] - start[1]
    distance = max(min(hypot(x, y), first + second - 0.01), abs(first - second) + 0.01)
    ratio = (first**2 + distance**2 - second**2) / (2 * first * distance)
    angle = degrees(atan2(x, y)) + side * degrees(acos(max(-1, min(1, ratio))))
    middle = go(start, angle, first)
    return angle, degrees(atan2(end[0] - middle[0], end[1] - middle[1]))


def rotate(point: Point, center: Point, angle: float) -> Point:
    """
    Turn a point around another one, clockwise.
    """
    x, y = point[0] - center[0], point[1] - center[1]
    cosinus, sinus = cos(radians(angle)), sin(radians(angle))
    return center[0] + x * cosinus - y * sinus, center[1] + x * sinus + y * cosinus

###############
### Drawing ###
###############


class Drawing():
    """
    Class to store the shapes of a pictogram.

    Each shape contains its type, its points, its size and its color:
    - line: the size is its width, the extremities are rounded
    - disc: the size is its radius
    - polygon: it must be convex
    - area: surface between a line and the horizontal at the height given by the size
    """

    def __init__(self) -> None:
        self.shapes: list[tuple[str, list[Point], float, str]] = []

    def line(self, points: list[Point], width: float, color: str) -> None:
        self.shapes.append(("line", list(points), width, color))

    def disc(self, center: Point, radius: float, color: str) -> None:
        if radius > 0:
            self.shapes.append(("disc", [center], radius, color))

    def polygon(self, points: list[Point], color: str) -> None:
        self.shapes.append(("polygon", list(points), 0, color))

    def area(self, points: list[Point], bottom: float, color: str) -> None:
        self.shapes.append(("area", list(points), bottom, color))

    def transform(self, start: int, function: Callable[[Point], Point]) -> None:
        """
        Move all the shapes added since the given position.
        """
        self.shapes[start:] = [
            (kind, [function(point) for point in points], size, color)
            for kind, points, size, color in self.shapes[start:]]

    def mirror(self, start: int, axis: float = 50) -> None:
        self.transform(start, lambda point: (2 * axis - point[0], point[1]))

    def rotate(self, start: int, center: Point, angle: float) -> None:
        self.transform(start, lambda point: rotate(point, center, angle))

    ### Athletes ###

    def limb(self, start: Point, angles: Point, lengths: Point, width: float, color: str) -> Point:
        middle = go(start, angles[0], lengths[0])
        end = go(middle, angles[1], lengths[1])
        self.line([start, middle, end], width, color)
        return end

    def athlete(
            self, hip: Point, torso: float, legs: list[Point], arms: list[Point],
            scale: float = 1, head: float | None = None) -> dict[str, Point]:
        """
        Draw an athlete seen from the side.

        Parameters
        ----------
        hip : Point
            Position of the hip.
        torso : float
            Inclination of the torso, 0 if it is vertical.
        legs, arms : list[Point]
            Angles of the two parts of the near limb, then of the far one.
        scale : float, optional (default is 1)
            Size of the athlete.
        head : float | None, optional (default is None)
            Inclination of the head, the same as the torso by default.

        Returns
        -------
        dict[str, Point]
            Position of the hands, the feet, the shoulder and the head.
        """
        neck = go(hip, 180 - torso, TORSO * scale)
        shoulder = go(neck, -torso, 1.5 * scale)
        head_center = go(neck, 180 - (torso if head is None else head), NECK * scale)
        size_arm = (UPPER_ARM * scale, FOREARM * scale)
        size_leg = (THIGH * scale, SHIN * scale)

        far_hand = self.limb(shoulder, arms[1], size_arm, 5.4 * scale, GREY)
        far_foot = self.limb(hip, legs[1], size_leg, 6.4 * scale, GREY)
        near_foot = self.limb(hip, legs[0], size_leg, 6.8 * scale, WHITE)
        self.line([hip, neck], 9.5 * scale, WHITE)
        self.disc(head_center, HEAD * scale, WHITE)
        near_hand = self.near_arm(shoulder, arms[0], scale)
        return {
            "near_hand": near_hand, "far_hand": far_hand, "near_foot": near_foot,
            "far_foot": far_foot, "shoulder": shoulder, "head": head_center}

    def near_arm(self, shoulder: Point, angles: Point, scale: float = 1) -> Point:
        """
        Draw the arm in front of the body, with an outline to distinguish it.
        """
        size = (UPPER_ARM * scale, FOREARM * scale)
        self.limb(shoulder, angles, size, 8.6 * scale, BACKGROUND)
        return self.limb(shoulder, angles, size, 5.6 * scale, WHITE)

    ### Scenery ###

    def ground(self, y: float = GROUND, start: float = 6, end: float = 94) -> None:
        self.line([(start, y), (end, y)], 2.2, BLUE)

    def moving_ground(self, time: float, y: float = GROUND, speed: int = 4) -> None:
        for index in range(-1, 5):
            x = index * 28 - (time * speed * 28) % 28
            start, end = max(4, x), min(96, x + 13)
            if end > start:
                self.line([(start, y), (end, y)], 2.2, BLUE)

    def water(
            self, time: float, y: float, start: float = 3, end: float = 97, height: float = 2,
            speed: int = 2, hides: bool = False) -> None:
        points = [
            (x, y + height * wave(x / 24 + speed * time))
            for x in (start + (end - start) * index / 30 for index in range(31))]
        if hides:
            self.area(points, 100, BACKGROUND)
        self.line(points, 2.6, BLUE)

    def bubbles(self, time: float, x: float, y: float, height: float, number: int = 3) -> None:
        for index in range(number):
            ratio = (time + index / number) % 1
            self.disc(
                (x + 5 * index - 3 * ratio + 1.5 * wave(ratio, 2), y - height * ratio),
                2.2 * sin(pi * ratio), BLUE)

    def star(self, center: Point, radius: float, color: str = GOLD) -> None:
        if radius > 0.4:
            for angle in (0, 90):
                self.polygon([
                    go(center, angle + 90 * index, radius if index % 2 == 0 else 0.25 * radius)
                    for index in range(4)], color)

    def impact(self, center: Point, angle: float, color: str = WHITE) -> None:
        """
        Draw three small lines around a shock, in the given direction.
        """
        for shift in (-38, 0, 38):
            self.line([
                go(center, angle + shift, 4.5), go(center, angle + shift, 9)], 2, color)

    def note(self, center: Point, scale: float, color: str = GOLD) -> None:
        x, y = center[0] + 2.2 * scale, center[1]
        self.disc(center, 2.9 * scale, color)
        self.line(
            [(x, y), (x, y - 11 * scale), (x + 4.8 * scale, y - 8.5 * scale)],
            1.7 * scale, color)

    def notes(self, time: float, *positions: Point) -> None:
        for index, (x, y) in enumerate(positions):
            ratio = (time + 0.43 * index) % 1
            size = sin(pi * ratio)
            if size > 0.15:
                self.note((x + 3 * wave(ratio, 2), y - 18 * ratio), 0.95 * size)

    ### Accessories ###

    def target(self, center: Point, scale: float = 1) -> None:
        for radius, color in ((11.5, GOLD), (8, BACKGROUND), (4.8, GOLD)):
            self.disc(center, radius * scale, color)

    def bow(self, hand: Point, tension: float) -> Point:
        """
        Draw a bow held to the right and return the position of the hand on the string.
        """
        points = [
            (hand[0] - 5 + 7 * cos(pi / 2 * 0.98 * angle), hand[1] + 16 * sin(pi / 2 * angle))
            for angle in (index / 6 - 1 for index in range(13))]
        string = (hand[0] - 5 - 12 * tension, hand[1])
        self.line(points, 2.8, GOLD)
        self.line([points[0], string, points[-1]], 1.3, WHITE)
        return string

    def arrow(self, start: Point, angle: float = 90, length: float = 22) -> None:
        end = go(start, angle, length)
        self.line([start, go(start, angle, length - 4)], 2, WHITE)
        self.polygon(
            [end, go(go(end, angle, -6), angle + 90, 3.4), go(go(end, angle, -6), angle - 90, 3.4)],
            WHITE)

    def rook(self, base: Point, angle: float, scale: float) -> None:
        start = len(self.shapes)
        for part in (
                [(-10, 0), (10, 0), (10, -5), (6.5, -8), (-6.5, -8), (-10, -5)],
                [(-6.6, -7.9), (6.6, -7.9), (5.5, -24), (-5.5, -24)],
                [(-5.5, -23.8), (5.5, -23.8), (9, -27), (9, -33.2), (-9, -33.2), (-9, -27)],
                [(-9, -33), (-5, -33), (-5, -37), (-9, -37)],
                [(-2, -33), (2, -33), (2, -37), (-2, -37)],
                [(5, -33), (9, -33), (9, -37), (5, -37)]):
            self.polygon(
                [(base[0] + scale * x, base[1] + scale * y) for x, y in part], GOLD)
        self.rotate(start, base, angle)

    def foil(self, hand: Point, angle: float, length: float = 24) -> Point:
        """
        Draw a sword and return its extremity.
        """
        end = go(hand, angle, length)
        self.line([hand, end], 2, GOLD)
        guard = go(hand, angle, 3)
        self.line([go(guard, angle + 90, 3.4), go(guard, angle - 90, 3.4)], 2.4, GOLD)
        return end


### Movements ###


def run_leg(phase: float) -> Point:
    return (
        curve(phase, 32, 8, -18, -34, -12, 38, 66, 56),
        curve(phase, 16, -4, -34, -72, -104, -72, -14, 22))


def run_arm(phase: float, amplitude: float = 46) -> Point:
    angle = amplitude * cos(2 * pi * phase)
    return angle - 8, angle + 78


def run(time: float) -> dict[str, list[Point]]:
    """
    Get the angles of the limbs of a running athlete.
    """
    return {
        "legs": [run_leg(time), run_leg(time + 0.5)],
        "arms": [run_arm(time + 0.5), run_arm(time)]}


def climb(time: float, start: float, step: float) -> float:
    """
    Get the height of a hand or a foot which holds a rung, then goes to an upper one.
    """
    time %= 1
    hold = 0.7
    if time < hold:
        return start + 2 * step * time
    ratio = (time - hold) / (1 - hold)
    return start + 2 * step * hold * (1 - ratio**2 * (3 - 2 * ratio))

##############################
### Sports of the island ###
##############################


def draw_cheese_rolling(time: float) -> Drawing:
    drawing = Drawing()
    slope = 0.445

    def get_ground(x: float) -> Point:
        return x, 46 + slope * x

    drawing.line([get_ground(3), get_ground(97)], 2.6, BLUE)
    for index in range(5):
        x, y = get_ground(index * 24 - ((time * 3) % 1) * 24 + 4)
        if 4 < x < 90:
            drawing.line([(x, y + 6), (x + 6, y + 6 + 6 * slope)], 2.2, BLUE)

    # The cheese and its crumbs
    x, y = get_ground(76)
    cheese = (x + 5.3, y - 13.2 - 3.5 * abs(wave(time)))
    drawing.disc(cheese, 13, GOLD)
    for angle, radius in ((0, 3.2), (120, 2.4), (235, 2.8)):
        drawing.disc(go(cheese, -(720 * time + angle), 7), radius, BACKGROUND)
    for shift in (0, 0.5):
        ratio = (time * 2 + shift) % 1
        x, y = get_ground(60 - 22 * ratio)
        drawing.disc((x, y - 4 - 9 * sin(pi * ratio)), 1.9 * (1 - ratio) + 0.4, GOLD)

    drawing.athlete(
        hip=(31, get_ground(31)[1] - 26 + 2 * cos(4 * pi * time)), torso=29,
        legs=run(time)["legs"], scale=0.86, arms=[
            (100 + 16 * wave(time, 2), 128 + 26 * wave(time, 2, 0.08)),
            (-112 + 18 * wave(time, 2, 0.16), -150 + 24 * wave(time, 2, 0.25))])
    return drawing


def draw_buoy_racing(time: float) -> Drawing:
    drawing = Drawing()
    bounce, tilt = 2.2 * wave(time, 2), 4 * wave(time, 2, 0.13)
    arms = [(angle + 6, end + 36) for angle, end in (
        run_arm(time + 0.5, 40), run_arm(time, 40))]
    drawing.athlete(
        hip=(47, 59 + bounce), torso=13 + 0.6 * tilt, legs=run(time)["legs"], arms=arms)

    # The duck and its outline
    start, center = len(drawing.shapes), (48, 61 + bounce)
    x, y = center
    for outline, color in ((3, BACKGROUND), (0, GOLD)):
        drawing.line([(x - 18, y + 1), (x + 18, y + 1)], 11 + outline, color)
        drawing.line([(x + 20, y - 3), (x + 25, y - 15)], 8.5 + outline, color)
        drawing.disc((x + 26, y - 19), 7 + outline / 2, color)
        drawing.polygon([
            (x - 20, y - 4 - outline / 2), (x - 30 - outline, y - 10 - outline / 2),
            (x - 23, y + 3)], color)
    drawing.polygon([(x + 31.5, y - 21.5), (x + 40, y - 18), (x + 31.5, y - 15.5)], WHITE)
    drawing.disc((x + 28, y - 21), 1.3, BACKGROUND)
    drawing.line([(x - 10, y + 2), (x + 6, y + 2)], 1.8, BACKGROUND)
    drawing.rotate(start, center, tilt)

    drawing.water(time, y=75, hides=True)
    drawing.water(time, y=84, start=10, end=90)
    drawing.water(time, y=92, start=24, end=76)
    for shift in (0, 0.5):
        ratio = (time * 2 + shift) % 1
        drawing.disc(
            (22 - 15 * ratio, 72 - 20 * ratio + 24 * ratio**2), 2 * (1 - ratio) + 0.5, BLUE)
    return drawing


def draw_treadmill(time: float) -> Drawing:
    """
    The dancer is carried backwards while posing, then runs back to the front.
    """
    drawing = Drawing()
    half, side = (time * 2) % 1, time < 0.5

    # The disco ball and its rays
    ball = (46, 13)
    for index in range(4):
        angle = -60 + 40 * index + 12 * wave(time)
        if index % 2 == int(time * 8) % 2:
            drawing.line([go(ball, angle, 14), go(ball, angle, 21)], 1.8, GOLD)
    drawing.line([(46, 0), ball], 1.8, BLUE)
    drawing.disc(ball, 8.5, GOLD)
    for index in range(3):
        x = (time * 3 + index / 3) % 1 * 2 - 1
        curvature = [(ball[0] + 8 * x * cos(angle / 6), ball[1] + 8 * sin(angle / 6))
                     for angle in range(-8, 9, 4)]
        drawing.line(curvature, 1.1, BACKGROUND)
    for y in (-3.5, 3.5):
        drawing.line([(ball[0] - 7, ball[1] + y), (ball[0] + 7, ball[1] + y)], 1.1, BACKGROUND)

    # The treadmill
    drawing.line([(88, 84), (84, 47), (74, 47)], 3.4, BLUE)
    drawing.line([(10, 87), (88, 87)], 7, BLUE)
    for index in range(6):
        x = 14 + (index * 13 - time * 6 * 13) % 78 * 70 / 78
        drawing.line([(x, 87), (x + 4, 87)], 2, BACKGROUND)

    x = keys(half, (0, 62), (0.6, 26), (1, 62))
    if half < 0.62:
        # Disco: the arm points to the sky, then to the ground
        up = curve(half / 0.62, 1, 0, 1, 0.1)
        arm_up, arm_hip = (52 + 92 * up, 60 + 90 * up), (-52, 40)
        lean = 8 - 16 * up
        legs = [(30, 14), (-26, -22)]
        hip = (x, 58 + 1.5 * wave(half / 0.62, 4))
        arms = [arm_up, arm_hip]
    else:
        phase = (half - 0.62) / 0.38 * 2
        hip, lean = (x, 55 + 1.5 * cos(4 * pi * phase)), 18
        legs, arms = run(phase)["legs"], run(phase)["arms"]
    start = len(drawing.shapes)
    drawing.athlete(hip=hip, torso=lean, legs=legs, arms=arms)
    # The second pose is made in the other direction
    if half < 0.62 and not side:
        drawing.mirror(start, axis=x)
    return drawing


def draw_iron_toe(time: float) -> Drawing:
    """
    Two athletes sitting on the ground, the big toes against each other.
    """
    drawing = Drawing()
    push = 5 * curve(time, 0, 0.7, -0.4, 1, 0.2, -1)
    shake = 0.8 * wave(time, 9)
    contact = (50 + push, 58 + shake)
    for index in range(2):
        start = len(drawing.shapes)
        foot = (contact[0] if index == 0 else 100 - contact[0], contact[1])
        effort = push if index == 0 else -push
        hip = (25 + 0.3 * effort, 78)
        lean = -24 + 1.6 * effort
        leg = reach(hip, (foot[0] - 3.4, foot[1]), THIGH, SHIN, side=1)
        shoulder = go(go(hip, 180 - lean, TORSO), -lean, 1.5)
        drawing.athlete(
            hip=hip, torso=lean, legs=[leg, (112, 20)], head=lean + 14, arms=[
                reach(shoulder, (12, 83), UPPER_ARM, FOREARM, side=-1), (-60, -20)])
        drawing.line([(foot[0] - 3.4, foot[1] + 1), (foot[0] - 3.4, foot[1] - 5)], 5.5, WHITE)
        drawing.disc((foot[0] - 2.6, foot[1] - 7), 3.7, GOLD)
        if index == 1:
            drawing.mirror(start)
    if (time * 6) % 1 < 0.5:
        for angle in (150, 180, 210):
            center = (contact[0], contact[1] - 9)
            drawing.line([go(center, angle, 5), go(center, angle, 10)], 2, GOLD)
    drawing.ground(y=86)
    drawing.transform(0, lambda point: (point[0], point[1] - 12))
    return drawing


def draw_donuts_throwing(time: float) -> Drawing:
    drawing = Drawing()
    # The hoop on its pole
    drawing.line([(82, 88), (82, 52)], 2.6, BLUE)
    drawing.line([
        (82 + 4.5 * sin(angle * pi / 6), 40 + 12 * cos(angle * pi / 6))
        for angle in range(6, 13)], 3, BLUE)

    swing = keys(time, (0, 0), (0.28, -1), (0.42, 1), (0.6, 0.8), (1, 0))
    arm = (30 + 95 * max(0, swing) + 85 * min(0, swing), 60 + 45 * max(0, swing) + 80 * min(0, swing))
    hands = drawing.athlete(
        hip=(27 + 3 * swing, 60), torso=4 + 12 * swing,
        legs=[(26, 6), (-22 - 6 * swing, -30)], arms=[arm, (50 - 70 * swing, 70 - 70 * swing)])

    if time < 0.4 or time > 0.92:
        x, y = go(hands["near_hand"], arm[1], 5)
        angle, size = 0, 1 if time < 0.4 else (time - 0.92) / 0.08
    else:
        ratio = min(1, (time - 0.4) / 0.42)
        x, y = 50 + 50 * ratio, 34 - 60 * ratio + 108 * ratio**2
        angle, size = 720 * ratio, 1
    if x < 98:
        draw_donut(drawing, center=(x, y), angle=angle, scale=size)
    # The front of the hoop hides the donut
    drawing.line([
        (82 + 4.5 * sin(angle * pi / 6), 40 + 12 * cos(angle * pi / 6))
        for angle in range(0, 7)], 3, BLUE)
    drawing.ground()
    return drawing


def draw_donut(drawing: Drawing, center: Point, angle: float, scale: float) -> None:
    drawing.disc(center, 7.5 * scale, GOLD)
    drawing.disc(center, 2.6 * scale, BACKGROUND)
    for index in range(5):
        start = go(center, angle + 72 * index, 5 * scale)
        drawing.line([start, go(start, angle + 100 * index, 1.4 * scale)], 1.1, WHITE)


def draw_chess_boxing(time: float) -> Drawing:
    drawing = Drawing()
    jab = keys(
        time, (0, 0), (0.12, 0), (0.19, 1), (0.3, 0), (0.42, 0), (0.49, 1), (0.6, 0), (1, 0))
    cross = keys(time, (0, 0), (0.6, 0), (0.68, -0.25), (0.75, 1), (0.9, 0), (1, 0))
    tilt = keys(
        time, (0, 0), (0.17, 0), (0.22, 9), (0.34, -3), (0.46, 0), (0.52, 12), (0.62, -3),
        (0.73, 0), (0.8, 24), (0.9, -6), (0.96, 2), (1, 0))
    drawing.rook(base=(77, 86), angle=tilt, scale=1.12)
    if 0.17 < time < 0.27 or 0.47 < time < 0.57 or 0.73 < time < 0.85:
        drawing.impact(center=(68, 43), angle=180)
    hands = drawing.athlete(
        hip=(33 + 5 * jab + 9 * max(0, cross), 58 + 1.3 * wave(time, 4)),
        torso=8 + 7 * jab + 14 * max(0, cross),
        legs=[(24 - 4 * cross, -10), (-22 - 6 * cross, -40 + 6 * cross)], arms=[
            (32 + 58 * cross, 150 - 60 * max(0, cross)), (52 + 41 * jab, 142 - 50 * jab)])
    for hand, color in (("far_hand", GREY), ("near_hand", WHITE)):
        drawing.disc(hands[hand], 5.6, BACKGROUND)
        drawing.disc(hands[hand], 4.9, color)
    drawing.ground(y=89)
    return drawing


def draw_hopscotch(time: float) -> Drawing:
    """
    One jump on one foot, then one jump on two feet.
    """
    drawing = Drawing()
    step = 30
    scroll = 2 * step * (
        keys((time * 2) % 1, (0, 0), (0.25, 0), (0.8, 1), (1, 1)) + int(time * 2)) / 2
    for index in range(-1, 5):
        x = 44 + index * step - scroll
        if 14 < x < 90:
            number_tiles = 1 if index % 2 == 0 else 2
            for tile in range(number_tiles):
                y = 88 - 7 * tile
                points = [(x - 9, y), (x + 9, y), (x + 12, y - 5), (x - 6, y - 5), (x - 9, y)]
                drawing.line(points, 1.8, GOLD)

    jump = (time * 2) % 1
    height = 17 * sin(pi * max(0, min(1, (jump - 0.25) / 0.55)))
    bend = keys(jump, (0, 0.7), (0.12, 1), (0.28, 0), (0.75, 0), (0.88, 1), (1, 0.7))
    lands_on_two = (time < 0.5 and jump > 0.6) or (time >= 0.5 and jump <= 0.6)
    support = (18 + 26 * bend, -4 - 26 * bend)
    other = (support[0] - 12, support[1] - 4) if lands_on_two else (52, -58)
    arms = [(60 + 70 * height / 17, 90 + 70 * height / 17),
            (-60 - 70 * height / 17, -90 - 60 * height / 17)]
    drawing.athlete(
        hip=(46 - 3 * bend, 57 + 4.5 * bend - height), torso=4 + 10 * bend,
        legs=[support, other], arms=arms)
    return drawing


def draw_cup_and_ball(time: float) -> Drawing:
    """
    The ball is thrown, the athlete makes a backflip and catches it.
    """
    drawing = Drawing()
    flip = keys(time, (0, 0), (0.28, 0), (0.66, 360), (1, 360))
    height = 15 * sin(pi * max(0, min(1, (time - 0.26) / 0.42)))
    tuck = sin(pi * max(0, min(1, (time - 0.26) / 0.42)))
    bend = keys(
        time, (0, 0), (0.12, 0), (0.22, 1), (0.3, 0), (0.64, 0), (0.74, 1), (0.86, 0), (1, 0))
    hip = (42, 60 - height + 5 * bend)
    start = len(drawing.shapes)
    hands = drawing.athlete(
        hip=hip, torso=6 + 8 * bend + 12 * tuck,
        legs=[(14 + 30 * bend + 95 * tuck, -4 - 30 * bend + 10 * tuck),
              (-10 + 40 * bend + 105 * tuck, -20 - 20 * bend + 20 * tuck)],
        arms=[(70, 116), (-30 + 60 * tuck, -50 + 90 * tuck)])
    drawing.rotate(start, (hip[0], hip[1] - 8), -flip)
    hand = rotate(hands["near_hand"], (hip[0], hip[1] - 8), -flip)

    # The cup
    start = len(drawing.shapes)
    drawing.line([(hand[0], hand[1] + 4), (hand[0], hand[1] - 5)], 2.6, GOLD)
    drawing.polygon([
        (hand[0] - 3, hand[1] - 5), (hand[0] + 3, hand[1] - 5),
        (hand[0] + 6, hand[1] - 12), (hand[0] - 6, hand[1] - 12)], GOLD)
    drawing.rotate(start, hand, -flip)

    # The ball falls back in the cup
    cup = (hand[0], hand[1] - 15)
    ratio = max(0, min(1, (time - 0.2) / 0.56))
    rest = (62.5, 33.5)
    ball = cup if ratio in (0, 1) else (
        rest[0] + 9 * sin(pi * ratio), rest[1] - 18 * sin(pi * ratio))
    drawing.line([(hand[0], hand[1] - 5), ball], 0.9, WHITE)
    drawing.disc(ball, 4.6, WHITE)
    drawing.ground()
    if 0.76 < time < 0.94:
        size = 5 * sin(pi * (time - 0.76) / 0.18)
        for center in ((78, 24), (84, 42), (52, 17)):
            drawing.star(center, size)
    return drawing


def draw_zipline(time: float) -> Drawing:
    drawing = Drawing()
    swing = 5 * wave(time)
    drawing.line([(3, 12), (97, 26)], 2.4, BLUE)
    for index in range(6):
        x = index * 20 - (time * 3 % 1) * 20
        if 4 < x < 96:
            drawing.disc((x, 12 + (x - 3) * 14 / 94), 1.7, BLUE)

    pulley, hip = (34, 16.6), (34 + 0.35 * swing, 58)
    drawing.line([pulley, go(hip, 174, 0.45 * TORSO)], 2.2, GREY)
    drawing.disc(pulley, 3.4, GOLD)
    target_x = keys(time, (0, 112), (0.3, 84), (0.66, 82), (0.86, 84), (1, 112))
    if time > 0.6:
        target_x += 1.6 * sin((time - 0.6) * 90) * max(0, 1 - (time - 0.6) * 9)
    drawing.target((target_x, 60))
    draw_archer(
        drawing, time=time, hip=hip, torso=6, legs=[(62 + swing, 8 + swing), (44 + swing, swing - 12)],
        target=(target_x, 60))
    return drawing


def draw_archer(
        drawing: Drawing, time: float, hip: Point, torso: float, legs: list[Point],
        target: Point) -> None:
    """
    Draw an athlete who bends a bow then shoots an arrow in a target.
    """
    tension = keys(time, (0, 0), (0.12, 0), (0.42, 1), (0.5, 1), (0.53, 0), (1, 0))
    shoulder = go(go(hip, 180 - torso, TORSO), -torso, 1.5)
    hand = (shoulder[0] + 20.5, shoulder[1] - 1)
    string = (hand[0] - 5 - 12 * tension, hand[1])
    away = keys(time, (0, 0), (0.53, 0), (0.62, 1), (0.78, 1), (0.96, 0), (1, 0))
    arm = reach(
        shoulder, (string[0] - 9 * away, string[1] - 3 * away), UPPER_ARM, FOREARM, side=-1)
    drawing.athlete(hip=hip, torso=torso, legs=legs, arms=[arm, (91, 93)])
    drawing.bow(hand=hand, tension=tension)
    drawing.limb(shoulder, arm, (UPPER_ARM, FOREARM), 5.6, WHITE)

    if time < 0.51 or time > 0.97:
        drawing.arrow(string)
        return
    end = (target[0] - 20, target[1])
    ratio = min(1, (time - 0.51) / 0.09)
    start = (string[0] + ratio * (end[0] - string[0]), string[1] + ratio * (end[1] - string[1]))
    if start[0] < 98:
        drawing.arrow(start, angle=88)


def draw_ladder_race(time: float) -> Drawing:
    drawing = Drawing()
    step, tilt = 12, 3 * wave(time)
    x = 62
    for side in (-9, 9):
        drawing.line([(x + side, 2), (x + side, 98)], 3, GOLD)
    for index in range(-1, 9):
        y = 2 + index * step + (2 * step * time) % step
        if 3 < y < 97:
            # Some rungs are broken
            drawing.line([(x - 9, y), (x + 9, y)], 2.6, GOLD)
    hip = (44, 55 + 0.8 * wave(time, 2))
    shoulder = go(go(hip, 172, TORSO), -8, 1.5)
    hands = [(x - 9, climb(time + shift, 14, step)) for shift in (0, 0.5)]
    feet = [(x - 9, climb(time + shift, 62, step)) for shift in (0.5, 0)]
    drawing.athlete(
        hip=hip, torso=8,
        legs=[reach(hip, foot, THIGH, SHIN, side=1) for foot in feet],
        arms=[reach(shoulder, hand, UPPER_ARM, FOREARM, side=-1) for hand in hands])
    drawing.rotate(0, (50, 98), tilt)
    for index, y in enumerate((30, 52, 74)):
        length = 8 + 5 * wave(time, 2, index / 3)
        drawing.line([(14 + 6 * (index % 2), y), (14 + 6 * (index % 2), y + length)], 2.4, BLUE)
    return drawing

##############################
### Sports of the region ###
##############################


def draw_aqua_jogging(time: float) -> Drawing:
    """
    The whole race takes place under water, only the head is outside.
    """
    drawing = Drawing()
    hip = (50, 58 + 2 * cos(4 * pi * time))
    slow = run(time)
    drawing.athlete(hip=hip, torso=14, **slow)
    # The floating belt
    drawing.line([go(hip, 76, 5.5), go(hip, -104, 5.5)], 6.5, GOLD)
    drawing.water(time, y=33)
    drawing.bubbles(time, x=20, y=74, height=34)
    drawing.bubbles(time + 0.4, x=76, y=80, height=40, number=2)
    drawing.moving_ground(time, speed=2)
    return drawing


def draw_mermaid(time: float) -> Drawing:
    drawing = Drawing()
    # The movement goes from the head to the tail
    points = []
    for index in range(9):
        x = 74 - 6.2 * index
        points.append((x, 54 + (1.5 + 1.05 * index) * wave(time, 1, -index / 11)))
    drawing.line([points[0], (points[0][0] + 12, points[0][1] - 1),
                  (points[0][0] + 21, points[0][1] + 1)], 5, GREY)
    drawing.line(points[2:], 8, GOLD)
    for index in range(3, 8):
        drawing.disc(points[index], 1.1, BACKGROUND)
    drawing.line(points[:4], 9.5, WHITE)
    drawing.line(points[3:5], 9.5, GOLD)
    # The fin
    end, previous = points[-1], points[-2]
    angle = degrees(atan2(end[0] - previous[0], end[1] - previous[1]))
    beat = 16 * wave(time, 1, -0.95)
    for side in (-1, 1):
        drawing.polygon([
            go(end, angle + 180, 2), go(end, angle + side * 62 + beat, 9),
            go(end, angle + side * 34 + beat, 18), go(end, angle + side * 8 + beat, 8)], GOLD)
    head = (points[0][0] + 9, points[0][1] - 5)
    drawing.disc(head, 6.8, BACKGROUND)
    drawing.disc(head, 6.2, WHITE)
    # The hair
    hair = [
        (head[0] - 1 - 4 * index, head[1] - 5.5 + 0.5 * index * wave(time, 2, -index / 5))
        for index in range(0, 5)]
    drawing.line(hair, 3, WHITE)
    drawing.bubbles(time, x=84, y=38, height=22)
    drawing.water(time, y=12)
    for index, x in enumerate((14, 88)):
        drawing.line([
            (x + 2.5 * wave(time, 1, y / 40), 94 - y) for y in range(0, 20 + 6 * index, 4)], 2.6, BLUE)
    return drawing


def draw_musical_fencing(time: float) -> Drawing:
    drawing = Drawing()
    lunge = curve(time, 0, 0.1, 1, 0.9, 0, 0.05, 0.6, 0.2)
    lunge = max(0, min(1, lunge))
    hands = drawing.athlete(
        hip=(32 + 12 * lunge, 60 + 7 * lunge), torso=2 + 16 * lunge,
        legs=[(38 + 32 * lunge, -12 + 14 * lunge), (-34 - 26 * lunge, -14 - 44 * lunge)],
        arms=[(48 + 42 * lunge, 108 - 18 * lunge), (-120 + 20 * lunge, -170 + 70 * lunge)])
    drawing.foil(hands["near_hand"], 96 - 6 * lunge)
    # The staff
    for index in range(4):
        y = 6 + 4 * index
        drawing.line([(6, y + 2 * wave(time, 1, 0)), (50, y), (94, y - 2 * wave(time))], 1.1, BLUE)
    for index, x in enumerate((18, 48, 78)):
        beat = max(0, wave(time, 2, index / 3))
        drawing.note((x, 23 - 4 * index - 2 * beat), 0.75 + 0.25 * beat)
    drawing.ground()
    return drawing


def draw_umbrella(drawing: Drawing, hand: Point, angle: float, opening: float) -> None:
    """
    Draw an umbrella held by its handle, opened or not.
    """
    end = go(hand, angle, 25)
    drawing.line([go(hand, angle, -4), end], 1.8, WHITE)
    base = go(hand, angle, 25 - 17 + 7 * opening)
    width = 2.6 + 14 * opening
    border = [go(base, angle + 90, width), go(base, angle - 90, width)]
    side = go(end, angle, -4 * (1 - opening) - 3 * opening)
    drawing.polygon([
        end, go(side, angle + 90, 0.72 * width), border[0], border[1],
        go(side, angle - 90, 0.72 * width)], GOLD)
    if opening > 0.4:
        drawing.line([end, base], 1, BACKGROUND)


def draw_umbrella_fight(time: float) -> Drawing:
    """
    One athlete attacks with a closed umbrella, the other one opens it as a shield.
    """
    drawing = Drawing()
    for index in range(2):
        phase = (time + 0.5 * index) % 1
        attack = keys(phase, (0, 0), (0.1, -0.3), (0.2, 1), (0.34, 0), (1, 0))
        shield = keys(phase, (0, 0), (0.55, 0), (0.65, 1), (0.84, 1), (0.95, 0), (1, 0))
        start = len(drawing.shapes)
        hands = drawing.athlete(
            hip=(20 + 5 * attack - 2 * shield, 65), torso=4 + 14 * attack - 10 * shield,
            legs=[(30 + 8 * attack, -6), (-26 - 6 * attack, -34)], scale=0.8,
            arms=[(56 + 30 * attack + 10 * shield, 112 - 22 * attack - 8 * shield), (-50, -110)])
        draw_umbrella(
            drawing, hand=hands["near_hand"], angle=128 - 38 * max(attack, shield), opening=shield)
        if index == 1:
            drawing.mirror(start)
    for impact_time, angle in ((0.2, 180), (0.7, 180)):
        if 0 < time - impact_time < 0.1:
            drawing.impact(center=(50, 40), angle=angle)
    drawing.ground()
    return drawing


def draw_tree_throwing(time: float) -> Drawing:
    drawing = Drawing()
    heave = keys(time, (0, 0), (0.18, 1), (0.34, -1), (0.6, -0.8), (1, 0))
    squat = max(0, heave)
    lift = max(0, -heave)
    hip = (30, 61 + 6 * squat - 2 * lift)
    legs = [(24 + 34 * squat, -6 - 28 * squat), (-22 + 34 * squat, -30 - 12 * squat)]
    arms = [(42 + 70 * lift, 96 + 60 * lift), (58 + 66 * lift, 100 + 52 * lift)]

    # The trunk is carried vertically, thrown, and turns in the air
    if time < 0.3 or time > 0.9:
        hide = 0 if time < 0.3 else 1 - (time - 0.9) / 0.1
        center, angle = (55, 40 + 5 * squat - 60 * hide), 2 * wave(time, 3)
    else:
        ratio = (time - 0.3) / 0.6
        center = (55 + 60 * ratio, 40 - 62 * ratio + 95 * ratio**2)
        angle = 260 * ratio
    trunk = [go(center, -angle, 28), go(center, -angle, -28)]
    if center[0] < 112:
        drawing.line(trunk, 11, GOLD)
        for shift in (-16, -3, 11):
            position = go(center, -angle, shift)
            drawing.line([position, go(position, -angle, 5)], 1.6, BACKGROUND)
    drawing.athlete(hip=hip, torso=2 + 12 * squat - 16 * lift, legs=legs, arms=arms)
    if 0.74 < time < 0.84:
        drawing.impact(center=(92, 84), angle=180, color=GOLD)
    drawing.ground()
    return drawing


def draw_jump_boxing(time: float) -> Drawing:
    """
    Two jumps with a rope, then a flying punch.
    """
    drawing = Drawing()
    punch = keys(time, (0, 0), (0.55, 0), (0.7, 1), (0.8, 1), (0.92, 0), (1, 0))
    if time < 0.5:
        height = 7 * abs(sin(2 * pi * time * 2))
    else:
        height = 17 * sin(pi * min(1, (time - 0.5) / 0.42))
    bend = max(0, 1 - height / 7) * 0.8
    hip = (42 + 10 * punch, 59 + 4 * bend - height)
    guard = 1 if time > 0.5 else 0
    hands = drawing.athlete(
        hip=hip, torso=4 + 18 * punch,
        legs=[(14 + 24 * bend + 60 * punch, -6 - 24 * bend - 70 * punch),
              (6 + 24 * bend - 40 * punch, -12 - 24 * bend - 40 * punch)],
        arms=[(20 + 30 * guard + 40 * punch, 60 + 90 * guard - 60 * punch),
              (-20 + 70 * guard, 10 + 130 * guard)])
    for hand in ("far_hand", "near_hand"):
        drawing.disc(hands[hand], 5.8, BACKGROUND)
        drawing.disc(hands[hand], 5, GOLD)
    if time < 0.5:
        # The rope turns around the athlete
        angle = 2 * pi * (time * 4 + 0.25)
        middle = (hip[0] + 30 * cos(angle), 54 + 37 * sin(angle))
        points = []
        for hand, side in ((hands["far_hand"], 1), (hands["near_hand"], -1)):
            half = [(
                hand[0] + ratio * (middle[0] - hand[0]) - side * 9 * sin(angle) * sin(pi * ratio),
                hand[1] + ratio * (middle[1] - hand[1]) + side * 9 * cos(angle) * sin(pi * ratio))
                for ratio in (index / 8 for index in range(9))]
            points += half if side == 1 else half[::-1]
        points = [(x, min(91, y)) for x, y in points]
        drawing.line(points, 1.8, WHITE)
    elif 0.66 < time < 0.84:
        drawing.impact(center=(76, 36), angle=100)
    drawing.ground(y=92)
    return drawing


def draw_slackline(time: float) -> Drawing:
    drawing = Drawing()
    jump = max(0, min(1, (time - 0.4) / 0.36))
    height = 11 * sin(pi * jump)
    in_air = 0 < jump < 1
    balance = wave(time, 3) if not in_air else 0
    vibration = 5 * wave(time, 7) * max(0, 1 - (time - 0.76) * 6) if time > 0.76 else 0
    sag = 6 if not in_air else 0
    middle = (50, 76 + sag + vibration)
    for x in (8, 92):
        drawing.line([(x, 92), (x, 70)], 4, BLUE)
    drawing.line([(8, 75), middle, (92, 75)], 2.6, GOLD)
    split = sin(pi * jump)
    drawing.athlete(
        hip=(50 + 2 * balance, 48 + sag + (vibration if not in_air else 0) - height),
        torso=9 * balance, head=-6 * balance,
        legs=[(8 + 84 * split, -6 + 96 * split), (-4 - 86 * split, -8 - 80 * split)],
        arms=[(94 + 28 * balance + 30 * split, 100 + 34 * balance + 36 * split),
              (-94 + 28 * balance - 30 * split, -100 + 34 * balance - 36 * split)])
    drawing.ground(y=94, start=3, end=97)
    return drawing


def draw_acrobatic_bow(time: float) -> Drawing:
    """
    The bow is held with the feet, while standing on the hands.
    """
    drawing = Drawing()
    tension = keys(time, (0, 0), (0.12, 0), (0.42, 1), (0.52, 1), (0.55, 0), (1, 0))
    hip = (32 + 0.8 * wave(time, 2), 45)
    neck = go(hip, 6, TORSO)
    # The two hands on the ground
    for x, width, color in ((41, 5.4, GREY), (33, 5.8, WHITE)):
        drawing.limb(neck, reach(neck, (x, 86), UPPER_ARM * 1.12, FOREARM * 1.12, side=1),
                     (UPPER_ARM * 1.12, FOREARM * 1.12), width, color)
    drawing.disc(go(neck, 40, 9.5), HEAD, WHITE)

    # One foot holds the bow, the other one the string
    front = (hip[0] + 24, 25)
    string = (front[0] - 5 - 12 * tension, front[1])
    drawing.limb(hip, reach(hip, front, THIGH, SHIN, side=1), (THIGH, SHIN), 6.4, GREY)
    drawing.line([hip, neck], 9.5, WHITE)
    drawing.bow(hand=front, tension=tension)
    drawing.limb(hip, reach(hip, string, THIGH, SHIN, side=1), (THIGH, SHIN), 6.8, WHITE)
    target = (86, 40)
    if time > 0.61:
        target = (86 + 1.6 * sin((time - 0.61) * 90) * max(0, 1 - (time - 0.61) * 9), 40)
    drawing.line([(86, 88), (86, 50)], 2.6, BLUE)
    drawing.target(target)
    if time < 0.54 or time > 0.96:
        drawing.arrow(string)
    else:
        ratio = min(1, (time - 0.54) / 0.08)
        drawing.arrow((string[0] + ratio * (target[0] - 20 - string[0]),
                       string[1] + ratio * (target[1] - 4 - string[1])), angle=84)
    drawing.ground()
    return drawing


def draw_arc_escalation(time: float) -> Drawing:
    """
    Two holds are climbed, then an arrow is shot.
    """
    drawing = Drawing()
    climbing = keys(time, (0, 0), (0.34, 1), (1, 1))
    scroll = 24 * climbing
    drawing.line([(13, 2), (13, 98)], 3, BLUE)
    for index in range(-1, 5):
        y = 14 + 24 * index + scroll
        if 4 < y < 96:
            drawing.disc((16, y), 3.8, GOLD)
    hip = (30, 60 + 1.5 * wave(climbing))
    drawing.line([(24, 2), go(hip, 180, 8)], 1.8, GREY)
    legs = [
        reach(hip, (18, 74 + 12 * abs(wave(climbing, 1)) * -1 + 6), THIGH, SHIN, side=1),
        reach(hip, (18, 88 - 14 * abs(wave(climbing, 1))), THIGH, SHIN, side=1)]
    target = (84, 32 + keys(time, (0, 24), (0.34, 0), (1, 0)))
    target = (target[0], target[1] + 24 * keys(time, (0, 0), (0.86, 0), (1, 1)))
    drawing.target(target, scale=0.9)
    if time < 0.34:
        shoulder = go(go(hip, 180, TORSO), 0, 1.5)
        hands = [(18, 24 + 14 * wave(climbing, 1, 0.1)), (18, 24 - 14 * wave(climbing, 1, 0.1))]
        drawing.athlete(hip=hip, torso=0, legs=legs, arms=[
            reach(shoulder, hand, UPPER_ARM, FOREARM, side=1) for hand in hands])
        # The bow is carried on the back
        start = len(drawing.shapes)
        drawing.bow(hand=(44, 48), tension=0)
        drawing.rotate(start, (42, 48), 12)
    else:
        draw_archer(
            drawing, time=0.1 + (time - 0.34) / 0.66 * 0.87, hip=hip, torso=0, legs=legs,
            target=target)
    return drawing


def draw_parkour(time: float) -> Drawing:
    drawing = Drawing()
    # The blocks come from the right
    block_x = 130 - 130 * time
    if block_x < 98:
        left, right = max(3, block_x - 13), min(97, block_x + 13)
        if right > left:
            drawing.polygon([(left, 87), (right, 87), (right, 66), (left, 66)], GOLD)
            if left < block_x - 7 < 94:
                drawing.line([(max(left, block_x - 8) + 1, 76), (min(right, block_x + 8) - 1, 76)],
                             1.8, BACKGROUND)
    jump = max(0, min(1, (time - 0.38) / 0.44))
    air = sin(pi * jump)
    phase = time * 3
    limbs = run(phase)
    if air > 0:
        mix = min(1, 1.6 * air)
        tucked = {"legs": [(92, 62), (74, 40)], "arms": [(20, 6), (-150, -170)]}
        limbs = {
            name: [tuple((1 - mix) * a + mix * b for a, b in zip(first, last))
                   for first, last in zip(limbs[name], tucked[name])] for name in limbs}
    drawing.athlete(
        hip=(40 + 2 * air, 57 + 1.6 * cos(4 * pi * phase) * (1 - air) - 17 * air),
        torso=17 + 12 * air, **limbs)
    if air > 0.3:
        for y in (46, 56, 66):
            drawing.line([(6, y), (6 + 13 * air, y)], 2.2, BLUE)
    drawing.moving_ground(time, y=91, speed=5)
    return drawing

##############################
### Official sports ###
##############################


def draw_swimming(time: float) -> Drawing:
    """
    Front crawl seen from the side.
    """
    drawing = Drawing()
    bounce = 0.8 * wave(time, 2)
    hip, neck = (38, 58 + bounce), (57, 55.5 + bounce)
    angle = 360 * time

    def get_arm(phase: float) -> Point:
        # The arm is straight in the water, bent outside
        direction = 90 - phase
        outside = max(0, -cos(radians(direction)))
        return direction + 22 * outside, direction - 58 * outside

    drawing.limb(neck, get_arm(angle + 180), (11, 11), 5.4, GREY)
    for shift, width, color in ((0.5, 6, GREY), (0, 6.4, WHITE)):
        kick = 13 * wave(time, 3, shift)
        drawing.limb(hip, (-88 + kick, -86 + 1.4 * kick), (13, 13), width, color)
    drawing.line([hip, neck], 9.5, WHITE)
    head = (69, 53 + bounce)
    drawing.disc(head, HEAD, WHITE)
    drawing.line([(head[0] - 5, head[1] - 3.4), (head[0] + 3, head[1] - 5.4)], 3.4, GOLD)
    drawing.limb(neck, get_arm(angle), (11, 11), 8.4, BACKGROUND)
    drawing.limb(neck, get_arm(angle), (11, 11), 5.6, WHITE)
    drawing.water(time, y=66)
    # The lane rope
    for index in range(8):
        x = index * 14 - (time * 3 % 1) * 14
        if 5 < x < 95:
            drawing.line([(max(4, x - 3), 82), (min(96, x + 3), 82)], 4.4, GOLD)
    for shift in (0, 0.33, 0.66):
        ratio = (time * 2 + shift) % 1
        drawing.disc((12 - 6 * ratio + 10 * shift, 56 - 14 * sin(pi * ratio)), 1.9 * (1 - ratio) + 0.4, BLUE)
    return drawing


def draw_dance(time: float) -> Drawing:
    """
    A couple dances, one of the dancers turns under the arm of the other one.
    """
    drawing = Drawing()
    sway = 3 * wave(time, 2)
    turn = keys(time, (0, 0), (0.42, 0), (0.84, 1), (1, 1))
    raised = keys(time, (0, 0), (0.34, 0), (0.48, 1), (0.78, 1), (0.92, 0), (1, 0))
    joined = (52 + 0.5 * sway, 47 - 20 * raised)

    # The dancer with the dress, who becomes thin during the turns
    width = cos(4 * pi * turn)
    center = 69 + sway
    hip = (center, 58)
    shoulder = go(go(hip, 184, TORSO * 0.92), 4, 1.5)
    step = 14 * wave(time, 2)
    drawing.limb(hip, (-8 + step, -4 + step), (THIGH, SHIN), 6, GREY)
    drawing.limb(hip, (8 - step, 4 - step), (THIGH, SHIN), 6.2, WHITE)
    flare = 6 * abs(sin(4 * pi * turn))
    drawing.polygon([
        (center - 3.5, 52), (center + 3.5, 52), (center + 13 + flare, 72 - 0.7 * flare),
        (center - 13 - flare, 72 - 0.7 * flare)], GOLD)
    drawing.line([hip, go(hip, 184, TORSO * 0.92)], 8.5, WHITE)
    head = go(hip, 184, TORSO * 0.92 + NECK)
    drawing.disc(head, HEAD * 0.95, WHITE)
    drawing.disc((head[0] + 6 * width, head[1] - 4), 3.2, WHITE)
    other_hand = 60 + 50 * raised
    drawing.limb(shoulder, (other_hand, other_hand + 40), (9, 9), 5.2, GREY)
    drawing.near_arm(shoulder, reach(shoulder, joined, UPPER_ARM * 1.15, FOREARM * 1.15, side=1), 1.15)

    hip = (34 + sway, 60)
    shoulder = go(go(hip, 178, TORSO), -2, 1.5)
    drawing.athlete(
        hip=hip, torso=2 + 0.6 * sway, legs=[(16 + step, 2 + step), (-14 - step, -18 - step)],
        arms=[reach(shoulder, joined, UPPER_ARM, FOREARM, side=-1), (-46, 30)])
    drawing.notes(time, (12, 34), (90, 30))
    drawing.ground()
    return drawing


def draw_fencing(time: float) -> Drawing:
    drawing = Drawing()
    for index in range(2):
        phase = (time + 0.5 * index) % 1
        lunge = keys(phase, (0, 0), (0.1, 0), (0.2, 1), (0.28, 1), (0.42, 0), (1, 0))
        retreat = keys(phase, (0, 0), (0.58, 0), (0.7, 1), (0.8, 1), (0.95, 0), (1, 0))
        start = len(drawing.shapes)
        hands = drawing.athlete(
            hip=(19 + 11 * lunge - 4 * retreat, 63 + 5 * lunge), torso=2 + 16 * lunge - 8 * retreat,
            legs=[(38 + 28 * lunge, -12 + 12 * lunge), (-34 - 24 * lunge, -14 - 40 * lunge)],
            scale=0.8, arms=[
                (50 + 40 * lunge, 104 - 14 * lunge + 24 * retreat),
                (-116 + 20 * lunge, -168 + 66 * lunge)])
        drawing.foil(hands["near_hand"], 98 - 8 * lunge + 34 * retreat, length=22)
        if index == 1:
            drawing.mirror(start)
    for impact_time in (0.18, 0.68):
        if 0 < time - impact_time < 0.12:
            drawing.star((50, 40), 9 * sin(pi * (time - impact_time) / 0.12), WHITE)
    drawing.ground()
    return drawing


def draw_javelin(time: float) -> Drawing:
    drawing = Drawing()
    throw = keys(time, (0, 0), (0.42, 0), (0.55, -0.3), (0.64, 1), (0.8, 1), (1, 0))
    is_running = time < 0.45 or time > 0.92
    if is_running:
        limbs = run(time * 4)
        hip, torso = (38, 57 + 1.6 * cos(16 * pi * time)), 6
        limbs["arms"] = [(-150, -172), (62, 84)]
    else:
        limbs = {"legs": [(38 - 6 * throw, 6 - 10 * throw), (-34 - 8 * throw, -22 - 26 * throw)]}
        limbs["arms"] = [
            (-150 - 72 * max(0, throw), -172 - 90 * max(0, throw)), (62 - 92 * throw, 84 - 110 * throw)]
        hip, torso = (38 + 6 * throw, 59), 2 + 24 * throw
    hands = drawing.athlete(hip=hip, torso=torso, **limbs)
    if time < 0.6 or time > 0.92:
        hand, angle = hands["near_hand"], 104
        ratio = 1 if time < 0.6 else (time - 0.92) / 0.08
        if ratio > 0.5:
            drawing.line([go(hand, angle, -20), go(hand, angle, 24)], 2.6, GOLD)
    else:
        ratio = (time - 0.6) / 0.32
        center = (52 + 70 * ratio, 27 - 26 * ratio + 20 * ratio**2)
        angle = 106 - 16 * ratio
        ends = [go(center, angle, -22), go(center, angle, 22)]
        if ends[0][0] < 97:
            ends[1] = ends[1] if ends[1][0] < 98 else (
                98, ends[0][1] + (ends[1][1] - ends[0][1]) * (98 - ends[0][0]) / (ends[1][0] - ends[0][0]))
            drawing.line(ends, 2.6, GOLD)
    if is_running:
        drawing.moving_ground(time, speed=8)
    else:
        drawing.ground()
    return drawing


def draw_boxing(time: float) -> Drawing:
    drawing = Drawing()
    # The ring
    for x in (6, 94):
        drawing.line([(x, 90), (x, 40)], 3.4, BLUE)
    for y in (50, 64):
        drawing.line([(6, y), (94, y)], 1.4, BLUE)
    for index in range(2):
        phase = (time + 0.5 * index) % 1
        punch = keys(phase, (0, 0), (0.1, -0.2), (0.18, 1), (0.32, 0), (1, 0))
        jab = keys(phase, (0, 0), (0.3, 0), (0.36, 1), (0.44, 0), (1, 0))
        dodge = keys(phase, (0, 0), (0.6, 0), (0.68, 1), (0.8, 0.2), (0.86, 0.8), (0.95, 0), (1, 0))
        start = len(drawing.shapes)
        hands = drawing.athlete(
            hip=(31 + 6 * punch + 3 * jab - 2 * dodge, 63 + 3 * dodge + wave(time, 4, index / 2)),
            torso=8 + 14 * punch + 6 * jab - 26 * dodge,
            legs=[(28 + 6 * dodge, -10 - 6 * dodge), (-24 - 6 * punch, -40)], scale=0.84, arms=[
                (34 + 58 * punch, 150 - 58 * punch), (54 + 38 * jab, 144 - 52 * jab)])
        for hand in ("far_hand", "near_hand"):
            drawing.disc(hands[hand], 5.2, BACKGROUND)
            drawing.disc(hands[hand], 4.5, GOLD)
        if index == 1:
            drawing.mirror(start)
    drawing.ground(y=91, start=6, end=94)
    return drawing


def draw_high_jump(time: float) -> Drawing:
    """
    The athlete goes over the bar on the back, and falls on the mat.
    """
    drawing = Drawing()
    drawing.line([(56, 88), (56, 42)], 2.6, BLUE)
    shake = 0.7 * wave(time, 12) * max(0, 1 - abs(time - 0.62) * 8)
    drawing.line([(49, 42 + shake), (63, 40 + shake)], 3, GOLD)
    sink = 4 * keys(time, (0, 0), (0.76, 0), (0.82, 1), (0.92, 0.6), (1, 0))
    drawing.line([(69, 84 + sink / 2), (92, 84 + sink / 2)], 9, BLUE)

    if time < 0.4:
        x = -10 + 42 * time / 0.4
        drawing.athlete(hip=(x, 60 + 1.4 * cos(24 * pi * time)), torso=12, scale=0.84, **run(time * 6))
    elif time < 0.96:
        ratio = min(1, (time - 0.4) / 0.38)
        x = 32 + 40 * ratio
        y = 60 - 122 * ratio + 130 * ratio**2 + (sink if ratio == 1 else 0)
        angle = keys(ratio, (0, -8), (0.5, 100), (1, 104))
        start = len(drawing.shapes)
        arch = sin(pi * min(1, ratio * 1.1))
        drawing.athlete(
            hip=(x, y), torso=-16 * arch, scale=0.84,
            legs=[(8 - 40 * arch + 60 * max(0, ratio - 0.6) / 0.4, -20 - 60 * arch),
                  (24 - 40 * arch + 50 * max(0, ratio - 0.6) / 0.4, -10 - 60 * arch)],
            arms=[(150 - 120 * ratio, 165 - 130 * ratio), (-150 + 100 * ratio, -165 + 100 * ratio)])
        drawing.rotate(start, (x, y), angle)
    drawing.ground(y=91)
    return drawing


def draw_gymnastics(time: float) -> Drawing:
    """
    Giant swing around the horizontal bar.
    """
    drawing = Drawing()
    bar = (50, 50)
    for x in (12, 88):
        drawing.line([(x, 94), (x, 50)], 2.4, BLUE)
    drawing.line([(12, 50), (88, 50)], 2.8, GOLD)
    # Faster at the bottom than at the top
    angle = 360 * time + 34 * wave(time)
    bend = 26 * wave(time, 1, -0.2)
    start = len(drawing.shapes)
    neck = (50, 50 + 17)
    drawing.line([(52, 50), (51, 68)], 4.4, GREY)
    drawing.disc((50 + 4.5, neck[1] - 4), 5.2, WHITE)
    hip = go(neck, 0.4 * bend, 14.5)
    drawing.limb(hip, (bend - 9, bend - 14), (10.5, 11), 5, GREY)
    drawing.limb(hip, (bend, bend + 2), (10.5, 11), 5.4, WHITE)
    drawing.line([neck, hip], 7.6, WHITE)
    drawing.line([bar, neck], 6.8, BACKGROUND)
    drawing.line([bar, neck], 4.6, WHITE)
    drawing.transform(start, lambda point: rotate(
        (bar[0] + 0.8 * (point[0] - bar[0]), bar[1] + 0.8 * (point[1] - bar[1])), bar, angle))
    drawing.disc(bar, 3, GOLD)
    # The trail of the feet
    for index in range(1, 5):
        drawing.disc(rotate((50, 50 + 41), bar, angle - 11 * index - 10), 1.9 - 0.36 * index, GOLD)
    return drawing


def draw_archery(time: float) -> Drawing:
    drawing = Drawing()
    target = (84, 41)
    if time > 0.6:
        target = (84 + 1.6 * sin((time - 0.6) * 90) * max(0, 1 - (time - 0.6) * 9), 41)
    drawing.line([(84, 48), (78, 88)], 2.6, BLUE)
    drawing.line([(84, 48), (90, 88)], 2.6, BLUE)
    drawing.target(target)
    draw_archer(
        drawing, time=time, hip=(27, 60), torso=0, legs=[(18, 6), (-18, -10)], target=target)
    drawing.ground()
    return drawing


def draw_climbing(time: float) -> Drawing:
    drawing = Drawing()
    step = 16

    def get_wall(y: float) -> float:
        # The wall leans over the climber
        return 74 - 0.18 * (90 - y)

    drawing.line([(get_wall(2) + 3, 2), (get_wall(98) + 3, 98)], 3, BLUE)
    for index in range(-1, 7):
        y = 10 + index * step + (2 * step * time) % step
        if 5 < y < 95:
            drawing.disc((get_wall(y), y), 3.6, GOLD)
    hip = (47, 60 + 1.2 * wave(time, 2))
    drawing.line([(38, 2), (39, 30), go(hip, 180, 4)], 1.8, GREY)
    shoulder = go(go(hip, 174, TORSO), -6, 1.5)
    hands = [climb(time + shift, 10, step) for shift in (0, 0.5)]
    feet = [climb(time + shift, 58, step) for shift in (0.5, 0)]
    drawing.athlete(
        hip=hip, torso=6, head=-10,
        legs=[reach(hip, (get_wall(y) - 3, y), THIGH, SHIN, side=1) for y in feet],
        arms=[reach(shoulder, (get_wall(y) - 3, y), UPPER_ARM, FOREARM, side=-1) for y in hands])
    for index, x in enumerate((12, 22)):
        y = 24 + 26 * index + (time * 2 % 1) * 20
        drawing.line([(x, y), (x, y + 12)], 2.2, BLUE)
    return drawing


def draw_sprint(time: float) -> Drawing:
    drawing = Drawing()
    for y, length, shift in ((34, 16, 0), (47, 22, 0.4), (61, 13, 0.75)):
        x = 30 - ((time * 2 + shift) % 1) * 34
        if x > 4:
            drawing.line([(max(3, x - length), y), (x, y)], 2.6, GOLD)
    drawing.athlete(hip=(54, 54 + 1.8 * cos(4 * pi * time + 0.6)), torso=19, **run(time))
    drawing.moving_ground(time)
    return drawing

##################
### Pictograms ###
##################


# Function and duration of the loop, in seconds
PICTOGRAMS: dict[str, tuple[Callable[[float], Drawing], float]] = {
    "cheese-rolling": (draw_cheese_rolling, 0.8),
    "buoy-racing": (draw_buoy_racing, 1),
    "treadmill-choregraphy": (draw_treadmill, 4),
    "iron-toe": (draw_iron_toe, 2.4),
    "donuts-throwing": (draw_donuts_throwing, 2),
    "chess-boxing": (draw_chess_boxing, 1.9),
    "hopscotch": (draw_hopscotch, 1.6),
    "acrobatic-cup-and-ball": (draw_cup_and_ball, 2.2),
    "zipline-bow": (draw_zipline, 2.2),
    "ladder-race": (draw_ladder_race, 0.9),
    "aqua-jogging": (draw_aqua_jogging, 1.7),
    "mermaid-swimming": (draw_mermaid, 1.5),
    "musical-fencing": (draw_musical_fencing, 2),
    "umbrella-fight": (draw_umbrella_fight, 2.2),
    "tree-throwing": (draw_tree_throwing, 2.4),
    "jump-boxing": (draw_jump_boxing, 1.9),
    "slackline-gym": (draw_slackline, 2.6),
    "acrobatic-bow": (draw_acrobatic_bow, 2.2),
    "arc-escalation": (draw_arc_escalation, 3),
    "parkour": (draw_parkour, 1.7),
    "swim-100m": (draw_swimming, 1.2),
    "dance": (draw_dance, 2.6),
    "fencing": (draw_fencing, 1.8),
    "javelin-throwing": (draw_javelin, 2.2),
    "boxing": (draw_boxing, 1.7),
    "high-jump": (draw_high_jump, 2.2),
    "gymnastics": (draw_gymnastics, 1.5),
    "archery": (draw_archery, 2.4),
    "escalation": (draw_climbing, 1.3),
    "100m": (draw_sprint, 0.62)
}


def get_pictogram(sport_id: str, time: float) -> Drawing:
    """
    Get the drawing of a sport at a given moment.

    Parameters
    ----------
    sport_id : str
        Id of the sport.
    time : float
        Time since the beginning of the animation, in seconds.

    Returns
    -------
    Drawing
        Shapes to draw, from the back to the front.
    """
    function, duration = PICTOGRAMS[sport_id]
    return function((time / duration) % 1)
