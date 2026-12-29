/**
 * Tools to draw the athletes of the pictograms.
 *
 * The coordinates are between 0 and 100, from the top left corner. The angles are in degrees:
 * 0 is below, and 90 on the right.
 */
import { modulo, range } from '../engine/math';

export type Point = [number, number];
/** The limbs behind the body are gray, the accessories gold and the scenery blue. */
export type Color = 'white' | 'grey' | 'gold' | 'blue' | 'background';
export type Shape =
  | { kind: 'line'; points: Point[]; width: number; color: Color }
  | { kind: 'disc'; center: Point; radius: number; color: Color }
  | { kind: 'polygon'; points: Point[]; color: Color };

/* Proportions of the athletes */
export const THIGH = 13.5;
export const SHIN = 14;
export const UPPER_ARM = 10;
export const FOREARM = 10;
export const TORSO = 19;
export const NECK = 10.5;
export const HEAD = 6.6;
const GROUND = 88;

export const { sin, cos, abs, max, min, floor, atan2, hypot, PI } = Math;
export const radians = (angle: number) => angle * PI / 180;
export const degrees = (angle: number) => angle * 180 / PI;

/* Animation */

/** Smooth curve going through several values during a loop. */
export function curve(time: number, ...values: number[]): number {
  const position = modulo(time, 1) * values.length;
  const index = floor(position);
  const ratio = position - index;
  const [a, b, c, d] = [-1, 0, 1, 2].map(shift => values[modulo(index + shift, values.length)]);
  return b + 0.5 * ratio * (
    c - a + ratio * (2 * a - 5 * b + 4 * c - d + ratio * (3 * (b - c) + d - a)));
}

/** Smooth transitions between several steps, made of a moment and a value. */
export function keys(time: number, ...steps: Point[]): number {
  for (const [index, [end, last]] of steps.slice(1).entries()) {
    const [start, first] = steps[index];
    if (start <= time && time <= end) {
      const ratio = (time - start) / (end - start);
      return first + (last - first) * ratio ** 2 * (3 - 2 * ratio);
    }
  }
  return steps[steps.length - 1][1];
}

export const wave = (time: number, number = 1, shift = 0) => sin(2 * PI * (number * time + shift));

/** Height of a hand or of a foot on a ladder which goes down, `step` being the gap of the rungs. */
export function climb(time: number, start: number, step: number): number {
  const position = modulo(time, 1);
  const hold = 0.7;
  if (position < hold) {
    return start + 2 * step * position;
  }
  const ratio = (position - hold) / (1 - hold);
  return start + 2 * step * hold * (1 - ratio ** 2 * (3 - 2 * ratio));
}

/* Geometry */

export const go = ([x, y]: Point, angle: number, length: number): Point =>
  [x + length * sin(radians(angle)), y + length * cos(radians(angle))];

/** Angles of the two parts of a limb whose end is at a given place. */
export function reach(
  start: Point, end: Point, first: number, second: number, side = 1,
): Point {
  const x = end[0] - start[0];
  const y = end[1] - start[1];
  const distance = max(min(hypot(x, y), first + second - 0.01), abs(first - second) + 0.01);
  const ratio = (first ** 2 + distance ** 2 - second ** 2) / (2 * first * distance);
  const angle = degrees(atan2(x, y)) + side * degrees(Math.acos(max(-1, min(1, ratio))));
  const middle = go(start, angle, first);
  return [angle, degrees(atan2(end[0] - middle[0], end[1] - middle[1]))];
}

export function rotate(point: Point, center: Point, angle: number): Point {
  const x = point[0] - center[0];
  const y = point[1] - center[1];
  const cosinus = cos(radians(angle));
  const sinus = sin(radians(angle));
  return [center[0] + x * cosinus - y * sinus, center[1] + x * sinus + y * cosinus];
}

/* Drawing */

type Athlete = {
  hip: Point;
  /** Angle of the body, 0 being vertical. */
  torso: number;
  /** Angles of the two parts of each limb, the first one being the nearest. */
  legs: Point[];
  arms: Point[];
  scale?: number;
  head?: number;
};
type Water = {
  y: number; start?: number; end?: number; height?: number; speed?: number;
  /** Whether everything below is hidden. */
  hides?: boolean;
};

export class Drawing {
  shapes: Shape[] = [];

  line(points: Point[], width: number, color: Color): void {
    this.shapes.push({ kind: 'line', points, width, color });
  }

  disc(center: Point, radius: number, color: Color): void {
    if (radius > 0) {
      this.shapes.push({ kind: 'disc', center, radius, color });
    }
  }

  polygon(points: Point[], color: Color): void {
    this.shapes.push({ kind: 'polygon', points, color });
  }

  /** Move the last shapes, from the index `start`. */
  transform(start: number, move: (point: Point) => Point): void {
    this.shapes = this.shapes.map((shape, index) => {
      if (index < start) {
        return shape;
      }
      return shape.kind === 'disc'
        ? { ...shape, center: move(shape.center) } : { ...shape, points: shape.points.map(move) };
    });
  }

  mirror(start: number, axis = 50): void {
    this.transform(start, ([x, y]) => [2 * axis - x, y]);
  }

  rotate(start: number, center: Point, angle: number): void {
    this.transform(start, point => rotate(point, center, angle));
  }

  /* Athletes */

  /** Returns the position of the end of the limb. */
  limb(start: Point, angles: Point, lengths: Point, width: number, color: Color): Point {
    const middle = go(start, angles[0], lengths[0]);
    const end = go(middle, angles[1], lengths[1]);
    this.line([start, middle, end], width, color);
    return end;
  }

  athlete({ hip, torso, legs, arms, scale = 1, head = torso }: Athlete) {
    const neck = go(hip, 180 - torso, TORSO * scale);
    const shoulder = go(neck, -torso, 1.5 * scale);
    const armSize: Point = [UPPER_ARM * scale, FOREARM * scale];
    const legSize: Point = [THIGH * scale, SHIN * scale];
    const farHand = this.limb(shoulder, arms[1], armSize, 5.4 * scale, 'grey');
    this.limb(hip, legs[1], legSize, 6.4 * scale, 'grey');
    this.limb(hip, legs[0], legSize, 6.8 * scale, 'white');
    this.line([hip, neck], 9.5 * scale, 'white');
    this.disc(go(neck, 180 - head, NECK * scale), HEAD * scale, 'white');
    return { nearHand: this.nearArm(shoulder, arms[0], scale), farHand };
  }

  /** Arm before the body, with an outline. */
  nearArm(shoulder: Point, angles: Point, scale = 1): Point {
    const size: Point = [UPPER_ARM * scale, FOREARM * scale];
    this.limb(shoulder, angles, size, 8.6 * scale, 'background');
    return this.limb(shoulder, angles, size, 5.6 * scale, 'white');
  }

  /* Scenery */

  ground({ y = GROUND, start = 6, end = 94 } = {}): void {
    this.line([[start, y], [end, y]], 2.2, 'blue');
  }

  movingGround(time: number, { y = GROUND, speed = 4 } = {}): void {
    for (const index of range(-1, 5)) {
      const x = index * 28 - modulo(time * speed * 28, 28);
      const start = max(4, x);
      const end = min(96, x + 13);
      if (end > start) {
        this.line([[start, y], [end, y]], 2.2, 'blue');
      }
    }
  }

  water(
    time: number, { y, start = 3, end = 97, height = 2, speed = 2, hides = false }: Water,
  ): void {
    const points = range(31).map((index): Point => {
      const x = start + (end - start) * index / 30;
      return [x, y + height * wave(x / 24 + speed * time)];
    });
    if (hides) {
      this.polygon([...points, [end, 100], [start, 100]], 'background');
    }
    this.line(points, 2.6, 'blue');
  }

  bubbles(time: number, x: number, y: number, height: number, number = 3): void {
    for (const index of range(number)) {
      const ratio = modulo(time + index / number, 1);
      this.disc(
        [x + 5 * index - 3 * ratio + 1.5 * wave(ratio, 2), y - height * ratio],
        2.2 * sin(PI * ratio), 'blue');
    }
  }

  star(center: Point, radius: number, color: Color = 'gold'): void {
    if (radius > 0.4) {
      for (const angle of [0, 90]) {
        this.polygon(range(4).map(index =>
          go(center, angle + 90 * index, index % 2 === 0 ? radius : 0.25 * radius)), color);
      }
    }
  }

  impact(center: Point, angle: number, color: Color = 'white'): void {
    for (const shift of [-38, 0, 38]) {
      this.line([go(center, angle + shift, 4.5), go(center, angle + shift, 9)], 2, color);
    }
  }

  note(center: Point, scale: number, color: Color = 'gold'): void {
    const x = center[0] + 2.2 * scale;
    const y = center[1];
    this.disc(center, 2.9 * scale, color);
    this.line(
      [[x, y], [x, y - 11 * scale], [x + 4.8 * scale, y - 8.5 * scale]], 1.7 * scale, color);
  }

  notes(time: number, ...positions: Point[]): void {
    for (const [index, [x, y]] of positions.entries()) {
      const ratio = modulo(time + 0.43 * index, 1);
      const size = sin(PI * ratio);
      if (size > 0.15) {
        this.note([x + 3 * wave(ratio, 2), y - 18 * ratio], 0.95 * size);
      }
    }
  }

  /* Accessories */

  target(center: Point, scale = 1): void {
    this.disc(center, 11.5 * scale, 'gold');
    this.disc(center, 8 * scale, 'background');
    this.disc(center, 4.8 * scale, 'gold');
  }

  /** Returns the position of the hand pulling the string. */
  bow(hand: Point, tension: number): Point {
    const points = range(13).map((index): Point => {
      const angle = index / 6 - 1;
      return [
        hand[0] - 5 + 7 * cos(PI / 2 * 0.98 * angle), hand[1] + 16 * sin(PI / 2 * angle)];
    });
    const string: Point = [hand[0] - 5 - 12 * tension, hand[1]];
    this.line(points, 2.8, 'gold');
    this.line([points[0], string, points[points.length - 1]], 1.3, 'white');
    return string;
  }

  arrow(start: Point, angle = 90, length = 22): void {
    const end = go(start, angle, length);
    const back = go(end, angle, -6);
    this.line([start, go(start, angle, length - 4)], 2, 'white');
    this.polygon([end, go(back, angle + 90, 3.4), go(back, angle - 90, 3.4)], 'white');
  }

  rook(base: Point, angle: number, scale: number): void {
    const start = this.shapes.length;
    const parts: Point[][] = [
      [[-10, 0], [10, 0], [10, -5], [6.5, -8], [-6.5, -8], [-10, -5]],
      [[-6.6, -7.9], [6.6, -7.9], [5.5, -24], [-5.5, -24]],
      [[-5.5, -23.8], [5.5, -23.8], [9, -27], [9, -33.2], [-9, -33.2], [-9, -27]],
      [[-9, -33], [-5, -33], [-5, -37], [-9, -37]],
      [[-2, -33], [2, -33], [2, -37], [-2, -37]],
      [[5, -33], [9, -33], [9, -37], [5, -37]]];
    for (const part of parts) {
      this.polygon(
        part.map(([x, y]) => [base[0] + scale * x, base[1] + scale * y]), 'gold');
    }
    this.rotate(start, base, angle);
  }

  /** Returns the position of the end of the sword. */
  foil(hand: Point, angle: number, length = 24): Point {
    const end = go(hand, angle, length);
    const guard = go(hand, angle, 3);
    this.line([hand, end], 2, 'gold');
    this.line([go(guard, angle + 90, 3.4), go(guard, angle - 90, 3.4)], 2.4, 'gold');
    return end;
  }
}

/* Movements */

const runLeg = (phase: number): Point => [
  curve(phase, 32, 8, -18, -34, -12, 38, 66, 56),
  curve(phase, 16, -4, -34, -72, -104, -72, -14, 22)];

export function runArm(phase: number, amplitude = 46): Point {
  const angle = amplitude * cos(2 * PI * phase);
  return [angle - 8, angle + 78];
}

export const run = (time: number) => ({
  legs: [runLeg(time), runLeg(time + 0.5)],
  arms: [runArm(time + 0.5), runArm(time)],
});
