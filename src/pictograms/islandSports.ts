/** Pictograms of the sports of the island. */
import { modulo, range } from '../engine/math';
import {
  abs,
  climb,
  cos,
  curve,
  Drawing,
  floor,
  FOREARM,
  go,
  keys,
  max,
  min,
  PI,
  Point,
  reach,
  rotate,
  run,
  runArm,
  SHIN,
  sin,
  THIGH,
  TORSO,
  UPPER_ARM,
  wave,
} from './drawing';

export function drawCheeseRolling(time: number): Drawing {
  const drawing = new Drawing();
  const slope = 0.445;
  const getGround = (x: number): Point => {
    return [x, 46 + slope * x];
  };
  drawing.line([getGround(3), getGround(97)], 2.6, 'blue');
  for (const index of range(5)) {
    const [x, y] = getGround(index * 24 - modulo(time * 3, 1) * 24 + 4);
    if (4 < x && x < 90) {
      drawing.line(
        [
          [x, y + 6],
          [x + 6, y + 6 + 6 * slope],
        ],
        2.2,
        'blue',
      );
    }
  }
  // The cheese and its crumbs
  let [x, y] = getGround(76);
  const cheese: Point = [x + 5.3, y - 13.2 - 3.5 * abs(wave(time))];
  drawing.disc(cheese, 13, 'gold');
  for (const [angle, radius] of [
    [0, 3.2],
    [120, 2.4],
    [235, 2.8],
  ]) {
    drawing.disc(go(cheese, -(720 * time + angle), 7), radius, 'background');
  }
  for (const shift of [0, 0.5]) {
    const ratio = modulo(time * 2 + shift, 1);
    [x, y] = getGround(60 - 22 * ratio);
    drawing.disc([x, y - 4 - 9 * sin(PI * ratio)], 1.9 * (1 - ratio) + 0.4, 'gold');
  }
  drawing.athlete({
    hip: [31, getGround(31)[1] - 26 + 2 * cos(4 * PI * time)],
    torso: 29,
    legs: run(time).legs,
    scale: 0.86,
    arms: [
      [100 + 16 * wave(time, 2), 128 + 26 * wave(time, 2, 0.08)],
      [-112 + 18 * wave(time, 2, 0.16), -150 + 24 * wave(time, 2, 0.25)],
    ],
  });
  return drawing;
}

export function drawBuoyRacing(time: number): Drawing {
  const drawing = new Drawing();
  const bounce = 2.2 * wave(time, 2);
  const tilt = 4 * wave(time, 2, 0.13);
  const arms = [runArm(time + 0.5, 40), runArm(time, 40)].map(
    ([angle, end]): Point => [angle + 6, end + 36],
  );
  drawing.athlete({ hip: [47, 59 + bounce], torso: 13 + 0.6 * tilt, legs: run(time).legs, arms });
  // The duck and its outline
  const start = drawing.shapes.length;
  const center: Point = [48, 61 + bounce];
  const [x, y] = center;
  for (const [outline, color] of [
    [3, 'background'],
    [0, 'gold'],
  ] as const) {
    drawing.line(
      [
        [x - 18, y + 1],
        [x + 18, y + 1],
      ],
      11 + outline,
      color,
    );
    drawing.line(
      [
        [x + 20, y - 3],
        [x + 25, y - 15],
      ],
      8.5 + outline,
      color,
    );
    drawing.disc([x + 26, y - 19], 7 + outline / 2, color);
    drawing.polygon(
      [
        [x - 20, y - 4 - outline / 2],
        [x - 30 - outline, y - 10 - outline / 2],
        [x - 23, y + 3],
      ],
      color,
    );
  }
  drawing.polygon(
    [
      [x + 31.5, y - 21.5],
      [x + 40, y - 18],
      [x + 31.5, y - 15.5],
    ],
    'white',
  );
  drawing.disc([x + 28, y - 21], 1.3, 'background');
  drawing.line(
    [
      [x - 10, y + 2],
      [x + 6, y + 2],
    ],
    1.8,
    'background',
  );
  drawing.rotate(start, center, tilt);
  drawing.water(time, { y: 75, hides: true });
  drawing.water(time, { y: 84, start: 10, end: 90 });
  drawing.water(time, { y: 92, start: 24, end: 76 });
  for (const shift of [0, 0.5]) {
    const ratio = modulo(time * 2 + shift, 1);
    drawing.disc(
      [22 - 15 * ratio, 72 - 20 * ratio + 24 * ratio ** 2],
      2 * (1 - ratio) + 0.5,
      'blue',
    );
  }
  return drawing;
}

/** The dancer is carried backwards while posing, then runs back to the front. */
export function drawTreadmill(time: number): Drawing {
  const drawing = new Drawing();
  const half = modulo(time * 2, 1);
  const side = time < 0.5;
  // The disco ball and its rays
  const ball: Point = [46, 13];
  for (const index of range(4)) {
    const angle = -60 + 40 * index + 12 * wave(time);
    if (modulo(index, 2) === modulo(floor(time * 8), 2)) {
      drawing.line([go(ball, angle, 14), go(ball, angle, 21)], 1.8, 'gold');
    }
  }
  drawing.line([[46, 0], ball], 1.8, 'blue');
  drawing.disc(ball, 8.5, 'gold');
  for (const index of range(3)) {
    const x = modulo(time * 3 + index / 3, 1) * 2 - 1;
    const curvature = range(-8, 9, 4).map(
      (angle): Point => [ball[0] + 8 * x * cos(angle / 6), ball[1] + 8 * sin(angle / 6)],
    );
    drawing.line(curvature, 1.1, 'background');
  }
  for (const y of [-3.5, 3.5]) {
    drawing.line(
      [
        [ball[0] - 7, ball[1] + y],
        [ball[0] + 7, ball[1] + y],
      ],
      1.1,
      'background',
    );
  }
  // The treadmill
  drawing.line(
    [
      [88, 84],
      [84, 47],
      [74, 47],
    ],
    3.4,
    'blue',
  );
  drawing.line(
    [
      [10, 87],
      [88, 87],
    ],
    7,
    'blue',
  );
  for (const index of range(6)) {
    const x = 14 + (modulo(index * 13 - time * 6 * 13, 78) * 70) / 78;
    drawing.line(
      [
        [x, 87],
        [x + 4, 87],
      ],
      2,
      'background',
    );
  }
  let x = keys(half, [0, 62], [0.6, 26], [1, 62]);
  let lean: number;
  let legs: Point[];
  let hip: Point;
  let arms: Point[];
  if (half < 0.62) {
    // Disco: the arm points to the sky, then to the ground
    const up = curve(half / 0.62, 1, 0, 1, 0.1);
    const armUp: Point = [52 + 92 * up, 60 + 90 * up];
    const armHip: Point = [-52, 40];
    lean = 8 - 16 * up;
    legs = [
      [30, 14],
      [-26, -22],
    ];
    hip = [x, 58 + 1.5 * wave(half / 0.62, 4)];
    arms = [armUp, armHip];
  } else {
    const phase = ((half - 0.62) / 0.38) * 2;
    hip = [x, 55 + 1.5 * cos(4 * PI * phase)];
    lean = 18;
    ({ legs, arms } = run(phase));
  }
  const start = drawing.shapes.length;
  drawing.athlete({ hip, torso: lean, legs, arms });
  // The second pose is made in the other direction
  if (half < 0.62 && !side) {
    drawing.mirror(start, x);
  }
  return drawing;
}

/** Two athletes sitting on the ground, the big toes against each other. */
export function drawIronToe(time: number): Drawing {
  const drawing = new Drawing();
  const push = 5 * curve(time, 0, 0.7, -0.4, 1, 0.2, -1);
  const shake = 0.8 * wave(time, 9);
  const contact: Point = [50 + push, 58 + shake];
  for (const index of range(2)) {
    const start = drawing.shapes.length;
    const foot: Point = [index === 0 ? contact[0] : 100 - contact[0], contact[1]];
    const effort = index === 0 ? push : -push;
    const hip: Point = [25 + 0.3 * effort, 78];
    const lean = -24 + 1.6 * effort;
    const leg = reach(hip, [foot[0] - 3.4, foot[1]], THIGH, SHIN, 1);
    const shoulder = go(go(hip, 180 - lean, TORSO), -lean, 1.5);
    drawing.athlete({
      hip,
      torso: lean,
      legs: [leg, [112, 20]],
      head: lean + 14,
      arms: [reach(shoulder, [12, 83], UPPER_ARM, FOREARM, -1), [-60, -20]],
    });
    drawing.line(
      [
        [foot[0] - 3.4, foot[1] + 1],
        [foot[0] - 3.4, foot[1] - 5],
      ],
      5.5,
      'white',
    );
    drawing.disc([foot[0] - 2.6, foot[1] - 7], 3.7, 'gold');
    if (index === 1) {
      drawing.mirror(start);
    }
  }
  if (modulo(time * 6, 1) < 0.5) {
    for (const angle of [150, 180, 210]) {
      const center: Point = [contact[0], contact[1] - 9];
      drawing.line([go(center, angle, 5), go(center, angle, 10)], 2, 'gold');
    }
  }
  drawing.ground({ y: 86 });
  drawing.transform(0, point => [point[0], point[1] - 12]);
  return drawing;
}

export function drawDonutsThrowing(time: number): Drawing {
  const drawing = new Drawing();
  // The hoop on its pole
  drawing.line(
    [
      [82, 88],
      [82, 52],
    ],
    2.6,
    'blue',
  );
  drawing.line(
    range(6, 13).map(
      (angle): Point => [82 + 4.5 * sin((angle * PI) / 6), 40 + 12 * cos((angle * PI) / 6)],
    ),
    3,
    'blue',
  );
  const swing = keys(time, [0, 0], [0.28, -1], [0.42, 1], [0.6, 0.8], [1, 0]);
  const arm: Point = [
    30 + 95 * max(0, swing) + 85 * min(0, swing),
    60 + 45 * max(0, swing) + 80 * min(0, swing),
  ];
  const hands = drawing.athlete({
    hip: [27 + 3 * swing, 60],
    torso: 4 + 12 * swing,
    legs: [
      [26, 6],
      [-22 - 6 * swing, -30],
    ],
    arms: [arm, [50 - 70 * swing, 70 - 70 * swing]],
  });
  let x;
  let y;
  let angle;
  let size;
  if (time < 0.4 || time > 0.92) {
    [x, y] = go(hands.nearHand, arm[1], 5);
    [angle, size] = [0, time < 0.4 ? 1 : (time - 0.92) / 0.08];
  } else {
    const ratio = min(1, (time - 0.4) / 0.42);
    [x, y] = [50 + 50 * ratio, 34 - 60 * ratio + 108 * ratio ** 2];
    [angle, size] = [720 * ratio, 1];
  }
  if (x < 98) {
    drawDonut(drawing, [x, y], angle, size);
  }
  // The front of the hoop hides the donut
  drawing.line(
    range(0, 7).map(
      (angle): Point => [82 + 4.5 * sin((angle * PI) / 6), 40 + 12 * cos((angle * PI) / 6)],
    ),
    3,
    'blue',
  );
  drawing.ground();
  return drawing;
}

function drawDonut(drawing: Drawing, center: Point, angle: number, scale: number): void {
  drawing.disc(center, 7.5 * scale, 'gold');
  drawing.disc(center, 2.6 * scale, 'background');
  for (const index of range(5)) {
    const start = go(center, angle + 72 * index, 5 * scale);
    drawing.line([start, go(start, angle + 100 * index, 1.4 * scale)], 1.1, 'white');
  }
}

export function drawChessBoxing(time: number): Drawing {
  const drawing = new Drawing();
  const jab = keys(
    time,
    [0, 0],
    [0.12, 0],
    [0.19, 1],
    [0.3, 0],
    [0.42, 0],
    [0.49, 1],
    [0.6, 0],
    [1, 0],
  );
  const cross = keys(time, [0, 0], [0.6, 0], [0.68, -0.25], [0.75, 1], [0.9, 0], [1, 0]);
  const tilt = keys(
    time,
    [0, 0],
    [0.17, 0],
    [0.22, 9],
    [0.34, -3],
    [0.46, 0],
    [0.52, 12],
    [0.62, -3],
    [0.73, 0],
    [0.8, 24],
    [0.9, -6],
    [0.96, 2],
    [1, 0],
  );
  drawing.rook([77, 86], tilt, 1.12);
  if (
    (0.17 < time && time < 0.27) ||
    (0.47 < time && time < 0.57) ||
    (0.73 < time && time < 0.85)
  ) {
    drawing.impact([68, 43], 180);
  }
  const hands = drawing.athlete({
    hip: [33 + 5 * jab + 9 * max(0, cross), 58 + 1.3 * wave(time, 4)],
    torso: 8 + 7 * jab + 14 * max(0, cross),
    legs: [
      [24 - 4 * cross, -10],
      [-22 - 6 * cross, -40 + 6 * cross],
    ],
    arms: [
      [32 + 58 * cross, 150 - 60 * max(0, cross)],
      [52 + 41 * jab, 142 - 50 * jab],
    ],
  });
  for (const [hand, color] of [
    [hands.farHand, 'grey'],
    [hands.nearHand, 'white'],
  ] as const) {
    drawing.disc(hand, 5.6, 'background');
    drawing.disc(hand, 4.9, color);
  }
  drawing.ground({ y: 89 });
  return drawing;
}

/** One jump on one foot, then one jump on two feet. */
export function drawHopscotch(time: number): Drawing {
  const drawing = new Drawing();
  const step = 30;
  const scroll =
    (2 *
      step *
      (keys(modulo(time * 2, 1), [0, 0], [0.25, 0], [0.8, 1], [1, 1]) + floor(time * 2))) /
    2;
  for (const index of range(-1, 5)) {
    const x = 44 + index * step - scroll;
    if (14 < x && x < 90) {
      const numberTiles = modulo(index, 2) === 0 ? 1 : 2;
      for (const tile of range(numberTiles)) {
        const y = 88 - 7 * tile;
        const points: Point[] = [
          [x - 9, y],
          [x + 9, y],
          [x + 12, y - 5],
          [x - 6, y - 5],
          [x - 9, y],
        ];
        drawing.line(points, 1.8, 'gold');
      }
    }
  }
  const jump = modulo(time * 2, 1);
  const height = 17 * sin(PI * max(0, min(1, (jump - 0.25) / 0.55)));
  const bend = keys(jump, [0, 0.7], [0.12, 1], [0.28, 0], [0.75, 0], [0.88, 1], [1, 0.7]);
  const landsOnTwo = (time < 0.5 && jump > 0.6) || (time >= 0.5 && jump <= 0.6);
  const support: Point = [18 + 26 * bend, -4 - 26 * bend];
  const other: Point = landsOnTwo ? [support[0] - 12, support[1] - 4] : [52, -58];
  const arms: Point[] = [
    [60 + (70 * height) / 17, 90 + (70 * height) / 17],
    [-60 - (70 * height) / 17, -90 - (60 * height) / 17],
  ];
  drawing.athlete({
    hip: [46 - 3 * bend, 57 + 4.5 * bend - height],
    torso: 4 + 10 * bend,
    legs: [support, other],
    arms,
  });
  return drawing;
}

/** The ball is thrown, the athlete makes a backflip and catches it. */
export function drawCupAndBall(time: number): Drawing {
  const drawing = new Drawing();
  const flip = keys(time, [0, 0], [0.28, 0], [0.66, 360], [1, 360]);
  const height = 15 * sin(PI * max(0, min(1, (time - 0.26) / 0.42)));
  const tuck = sin(PI * max(0, min(1, (time - 0.26) / 0.42)));
  const bend = keys(
    time,
    [0, 0],
    [0.12, 0],
    [0.22, 1],
    [0.3, 0],
    [0.64, 0],
    [0.74, 1],
    [0.86, 0],
    [1, 0],
  );
  const hip: Point = [42, 60 - height + 5 * bend];
  let start = drawing.shapes.length;
  const hands = drawing.athlete({
    hip,
    torso: 6 + 8 * bend + 12 * tuck,
    legs: [
      [14 + 30 * bend + 95 * tuck, -4 - 30 * bend + 10 * tuck],
      [-10 + 40 * bend + 105 * tuck, -20 - 20 * bend + 20 * tuck],
    ],
    arms: [
      [70, 116],
      [-30 + 60 * tuck, -50 + 90 * tuck],
    ],
  });
  drawing.rotate(start, [hip[0], hip[1] - 8], -flip);
  const hand = rotate(hands.nearHand, [hip[0], hip[1] - 8], -flip);
  // The cup
  start = drawing.shapes.length;
  drawing.line(
    [
      [hand[0], hand[1] + 4],
      [hand[0], hand[1] - 5],
    ],
    2.6,
    'gold',
  );
  drawing.polygon(
    [
      [hand[0] - 3, hand[1] - 5],
      [hand[0] + 3, hand[1] - 5],
      [hand[0] + 6, hand[1] - 12],
      [hand[0] - 6, hand[1] - 12],
    ],
    'gold',
  );
  drawing.rotate(start, hand, -flip);
  // The ball falls back in the cup
  const cup: Point = [hand[0], hand[1] - 15];
  const ratio = max(0, min(1, (time - 0.2) / 0.56));
  const rest: Point = [62.5, 33.5];
  const ball: Point =
    ratio === 0 || ratio === 1
      ? cup
      : [rest[0] + 9 * sin(PI * ratio), rest[1] - 18 * sin(PI * ratio)];
  drawing.line([[hand[0], hand[1] - 5], ball], 0.9, 'white');
  drawing.disc(ball, 4.6, 'white');
  drawing.ground();
  if (0.76 < time && time < 0.94) {
    const size = 5 * sin((PI * (time - 0.76)) / 0.18);
    for (const center of [
      [78, 24],
      [84, 42],
      [52, 17],
    ] as Point[]) {
      drawing.star(center, size);
    }
  }
  return drawing;
}

export function drawZipline(time: number): Drawing {
  const drawing = new Drawing();
  const swing = 5 * wave(time);
  drawing.line(
    [
      [3, 12],
      [97, 26],
    ],
    2.4,
    'blue',
  );
  for (const index of range(6)) {
    const x = index * 20 - modulo(time * 3, 1) * 20;
    if (4 < x && x < 96) {
      drawing.disc([x, 12 + ((x - 3) * 14) / 94], 1.7, 'blue');
    }
  }
  const pulley: Point = [34, 16.6];
  const hip: Point = [34 + 0.35 * swing, 58];
  drawing.line([pulley, go(hip, 174, 0.45 * TORSO)], 2.2, 'grey');
  drawing.disc(pulley, 3.4, 'gold');
  let targetX = keys(time, [0, 112], [0.3, 84], [0.66, 82], [0.86, 84], [1, 112]);
  if (time > 0.6) {
    targetX += 1.6 * sin((time - 0.6) * 90) * max(0, 1 - (time - 0.6) * 9);
  }
  drawing.target([targetX, 60]);
  drawArcher(
    drawing,
    time,
    hip,
    6,
    [
      [62 + swing, 8 + swing],
      [44 + swing, swing - 12],
    ],
    [targetX, 60],
  );
  return drawing;
}

/** Draw an athlete who bends a bow then shoots an arrow in a target. */
export function drawArcher(
  drawing: Drawing,
  time: number,
  hip: Point,
  torso: number,
  legs: Point[],
  target: Point,
): void {
  const tension = keys(time, [0, 0], [0.12, 0], [0.42, 1], [0.5, 1], [0.53, 0], [1, 0]);
  const shoulder = go(go(hip, 180 - torso, TORSO), -torso, 1.5);
  const hand: Point = [shoulder[0] + 20.5, shoulder[1] - 1];
  const string: Point = [hand[0] - 5 - 12 * tension, hand[1]];
  const away = keys(time, [0, 0], [0.53, 0], [0.62, 1], [0.78, 1], [0.96, 0], [1, 0]);
  const arm = reach(shoulder, [string[0] - 9 * away, string[1] - 3 * away], UPPER_ARM, FOREARM, -1);
  drawing.athlete({ hip, torso, legs, arms: [arm, [91, 93]] });
  drawing.bow(hand, tension);
  drawing.limb(shoulder, arm, [UPPER_ARM, FOREARM], 5.6, 'white');
  if (time < 0.51 || time > 0.97) {
    drawing.arrow(string);
    return;
  }
  const end: Point = [target[0] - 20, target[1]];
  const ratio = min(1, (time - 0.51) / 0.09);
  const start: Point = [
    string[0] + ratio * (end[0] - string[0]),
    string[1] + ratio * (end[1] - string[1]),
  ];
  if (start[0] < 98) {
    drawing.arrow(start, 88);
  }
}

export function drawLadderRace(time: number): Drawing {
  const drawing = new Drawing();
  const step = 12;
  const tilt = 3 * wave(time);
  const x = 62;
  for (const side of [-9, 9]) {
    drawing.line(
      [
        [x + side, 2],
        [x + side, 98],
      ],
      3,
      'gold',
    );
  }
  for (const index of range(-1, 9)) {
    const y = 2 + index * step + modulo(2 * step * time, step);
    if (3 < y && y < 97) {
      // Some rungs are broken
      drawing.line(
        [
          [x - 9, y],
          [x + 9, y],
        ],
        2.6,
        'gold',
      );
    }
  }
  const hip: Point = [44, 55 + 0.8 * wave(time, 2)];
  const shoulder = go(go(hip, 172, TORSO), -8, 1.5);
  const hands = [0, 0.5].map((shift): Point => [x - 9, climb(time + shift, 14, step)]);
  const feet = [0.5, 0].map((shift): Point => [x - 9, climb(time + shift, 62, step)]);
  drawing.athlete({
    hip,
    torso: 8,
    legs: feet.map(foot => reach(hip, foot, THIGH, SHIN, 1)),
    arms: hands.map(hand => reach(shoulder, hand, UPPER_ARM, FOREARM, -1)),
  });
  drawing.rotate(0, [50, 98], tilt);
  for (const [index, y] of [...[30, 52, 74].entries()]) {
    const length = 8 + 5 * wave(time, 2, index / 3);
    drawing.line(
      [
        [14 + 6 * modulo(index, 2), y],
        [14 + 6 * modulo(index, 2), y + length],
      ],
      2.4,
      'blue',
    );
  }
  return drawing;
}
