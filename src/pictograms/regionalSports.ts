/** Pictograms of the sports of the region. */
import { modulo, range } from '../engine/math';
import {
  abs,
  atan2,
  cos,
  curve,
  degrees,
  Drawing,
  FOREARM,
  go,
  HEAD,
  keys,
  max,
  min,
  PI,
  Point,
  reach,
  run,
  SHIN,
  sin,
  THIGH,
  TORSO,
  UPPER_ARM,
  wave,
} from './drawing';
import { drawArcher } from './islandSports';

/** The whole race takes place under water, only the head is outside. */
export function drawAquaJogging(time: number): Drawing {
  const drawing = new Drawing();
  const hip: Point = [50, 58 + 2 * cos(4 * PI * time)];
  const slow = run(time);
  drawing.athlete({ hip, torso: 14, ...slow });
  // The floating belt
  drawing.line([go(hip, 76, 5.5), go(hip, -104, 5.5)], 6.5, 'gold');
  drawing.water(time, { y: 33 });
  drawing.bubbles(time, 20, 74, 34);
  drawing.bubbles(time + 0.4, 76, 80, 40, 2);
  drawing.movingGround(time, { speed: 2 });
  return drawing;
}

export function drawMermaid(time: number): Drawing {
  const drawing = new Drawing();
  // The movement goes from the head to the tail
  const points: Point[] = [];
  for (const index of range(9)) {
    const x = 74 - 6.2 * index;
    points.push([x, 54 + (1.5 + 1.05 * index) * wave(time, 1, -index / 11)]);
  }
  drawing.line(
    [points[0], [points[0][0] + 12, points[0][1] - 1], [points[0][0] + 21, points[0][1] + 1]],
    5,
    'grey',
  );
  drawing.line(points.slice(2), 8, 'gold');
  for (const index of range(3, 8)) {
    drawing.disc(points[index], 1.1, 'background');
  }
  drawing.line(points.slice(0, 4), 9.5, 'white');
  drawing.line(points.slice(3, 5), 9.5, 'gold');
  // The fin
  const end = points.at(-1)!;
  const previous = points.at(-2)!;
  const angle = degrees(atan2(end[0] - previous[0], end[1] - previous[1]));
  const beat = 16 * wave(time, 1, -0.95);
  for (const side of [-1, 1]) {
    drawing.polygon(
      [
        go(end, angle + 180, 2),
        go(end, angle + side * 62 + beat, 9),
        go(end, angle + side * 34 + beat, 18),
        go(end, angle + side * 8 + beat, 8),
      ],
      'gold',
    );
  }
  const head: Point = [points[0][0] + 9, points[0][1] - 5];
  drawing.disc(head, 6.8, 'background');
  drawing.disc(head, 6.2, 'white');
  // The hair
  const hair = range(0, 5).map(
    (index): Point => [
      head[0] - 1 - 4 * index,
      head[1] - 5.5 + 0.5 * index * wave(time, 2, -index / 5),
    ],
  );
  drawing.line(hair, 3, 'white');
  drawing.bubbles(time, 84, 38, 22);
  drawing.water(time, { y: 12 });
  for (const [index, x] of [...[14, 88].entries()]) {
    drawing.line(
      range(0, 20 + 6 * index, 4).map((y): Point => [x + 2.5 * wave(time, 1, y / 40), 94 - y]),
      2.6,
      'blue',
    );
  }
  return drawing;
}

export function drawMusicalFencing(time: number): Drawing {
  const drawing = new Drawing();
  let lunge = curve(time, 0, 0.1, 1, 0.9, 0, 0.05, 0.6, 0.2);
  lunge = max(0, min(1, lunge));
  const hands = drawing.athlete({
    hip: [32 + 12 * lunge, 60 + 7 * lunge],
    torso: 2 + 16 * lunge,
    legs: [
      [38 + 32 * lunge, -12 + 14 * lunge],
      [-34 - 26 * lunge, -14 - 44 * lunge],
    ],
    arms: [
      [48 + 42 * lunge, 108 - 18 * lunge],
      [-120 + 20 * lunge, -170 + 70 * lunge],
    ],
  });
  drawing.foil(hands.nearHand, 96 - 6 * lunge);
  // The staff
  for (const index of range(4)) {
    const y = 6 + 4 * index;
    drawing.line(
      [
        [6, y + 2 * wave(time, 1, 0)],
        [50, y],
        [94, y - 2 * wave(time)],
      ],
      1.1,
      'blue',
    );
  }
  for (const [index, x] of [...[18, 48, 78].entries()]) {
    const beat = max(0, wave(time, 2, index / 3));
    drawing.note([x, 23 - 4 * index - 2 * beat], 0.75 + 0.25 * beat);
  }
  drawing.ground();
  return drawing;
}

/** Draw an umbrella held by its handle, opened or not. */
function drawUmbrella(drawing: Drawing, hand: Point, angle: number, opening: number): void {
  const end = go(hand, angle, 25);
  drawing.line([go(hand, angle, -4), end], 1.8, 'white');
  const base = go(hand, angle, 25 - 17 + 7 * opening);
  const width = 2.6 + 14 * opening;
  const border: Point[] = [go(base, angle + 90, width), go(base, angle - 90, width)];
  const side = go(end, angle, -4 * (1 - opening) - 3 * opening);
  drawing.polygon(
    [
      end,
      go(side, angle + 90, 0.72 * width),
      border[0],
      border[1],
      go(side, angle - 90, 0.72 * width),
    ],
    'gold',
  );
  if (opening > 0.4) {
    drawing.line([end, base], 1, 'background');
  }
}

/** One athlete attacks with a closed umbrella, the other one opens it as a shield. */
export function drawUmbrellaFight(time: number): Drawing {
  const drawing = new Drawing();
  for (const index of range(2)) {
    const phase = modulo(time + 0.5 * index, 1);
    const attack = keys(phase, [0, 0], [0.1, -0.3], [0.2, 1], [0.34, 0], [1, 0]);
    const shield = keys(phase, [0, 0], [0.55, 0], [0.65, 1], [0.84, 1], [0.95, 0], [1, 0]);
    const start = drawing.shapes.length;
    const hands = drawing.athlete({
      hip: [20 + 5 * attack - 2 * shield, 65],
      torso: 4 + 14 * attack - 10 * shield,
      legs: [
        [30 + 8 * attack, -6],
        [-26 - 6 * attack, -34],
      ],
      scale: 0.8,
      arms: [
        [56 + 30 * attack + 10 * shield, 112 - 22 * attack - 8 * shield],
        [-50, -110],
      ],
    });
    drawUmbrella(drawing, hands.nearHand, 128 - 38 * max(attack, shield), shield);
    if (index === 1) {
      drawing.mirror(start);
    }
  }
  for (const [impactTime, angle] of [
    [0.2, 180],
    [0.7, 180],
  ]) {
    if (0 < time - impactTime && time - impactTime < 0.1) {
      drawing.impact([50, 40], angle);
    }
  }
  drawing.ground();
  return drawing;
}

export function drawTreeThrowing(time: number): Drawing {
  const drawing = new Drawing();
  const heave = keys(time, [0, 0], [0.18, 1], [0.34, -1], [0.6, -0.8], [1, 0]);
  const squat = max(0, heave);
  const lift = max(0, -heave);
  const hip: Point = [30, 61 + 6 * squat - 2 * lift];
  const legs: Point[] = [
    [24 + 34 * squat, -6 - 28 * squat],
    [-22 + 34 * squat, -30 - 12 * squat],
  ];
  const arms: Point[] = [
    [42 + 70 * lift, 96 + 60 * lift],
    [58 + 66 * lift, 100 + 52 * lift],
  ];
  // The trunk is carried vertically, thrown, and turns in the air
  let center: Point;
  let angle: number;
  if (time < 0.3 || time > 0.9) {
    const hide = time < 0.3 ? 0 : 1 - (time - 0.9) / 0.1;
    center = [55, 40 + 5 * squat - 60 * hide];
    angle = 2 * wave(time, 3);
  } else {
    const ratio = (time - 0.3) / 0.6;
    center = [55 + 60 * ratio, 40 - 62 * ratio + 95 * ratio ** 2];
    angle = 260 * ratio;
  }
  const trunk: Point[] = [go(center, -angle, 28), go(center, -angle, -28)];
  if (center[0] < 112) {
    drawing.line(trunk, 11, 'gold');
    for (const shift of [-16, -3, 11]) {
      const position = go(center, -angle, shift);
      drawing.line([position, go(position, -angle, 5)], 1.6, 'background');
    }
  }
  drawing.athlete({ hip, torso: 2 + 12 * squat - 16 * lift, legs, arms });
  if (0.74 < time && time < 0.84) {
    drawing.impact([92, 84], 180, 'gold');
  }
  drawing.ground();
  return drawing;
}

/** Two jumps with a rope, then a flying punch. */
export function drawJumpBoxing(time: number): Drawing {
  const drawing = new Drawing();
  const punch = keys(time, [0, 0], [0.55, 0], [0.7, 1], [0.8, 1], [0.92, 0], [1, 0]);
  let height;
  if (time < 0.5) {
    height = 7 * abs(sin(2 * PI * time * 2));
  } else {
    height = 17 * sin(PI * min(1, (time - 0.5) / 0.42));
  }
  const bend = max(0, 1 - height / 7) * 0.8;
  const hip: Point = [42 + 10 * punch, 59 + 4 * bend - height];
  const guard = time > 0.5 ? 1 : 0;
  const hands = drawing.athlete({
    hip,
    torso: 4 + 18 * punch,
    legs: [
      [14 + 24 * bend + 60 * punch, -6 - 24 * bend - 70 * punch],
      [6 + 24 * bend - 40 * punch, -12 - 24 * bend - 40 * punch],
    ],
    arms: [
      [20 + 30 * guard + 40 * punch, 60 + 90 * guard - 60 * punch],
      [-20 + 70 * guard, 10 + 130 * guard],
    ],
  });
  for (const hand of [hands.farHand, hands.nearHand]) {
    drawing.disc(hand, 5.8, 'background');
    drawing.disc(hand, 5, 'gold');
  }
  if (time < 0.5) {
    // The rope turns around the athlete
    const angle = 2 * PI * (time * 4 + 0.25);
    const middle: Point = [hip[0] + 30 * cos(angle), 54 + 37 * sin(angle)];
    let points: Point[] = [];
    for (const [hand, side] of [
      [hands.farHand, 1],
      [hands.nearHand, -1],
    ] as const) {
      const half = range(9)
        .map(index => index / 8)
        .map(
          (ratio): Point => [
            hand[0] + ratio * (middle[0] - hand[0]) - side * 9 * sin(angle) * sin(PI * ratio),
            hand[1] + ratio * (middle[1] - hand[1]) + side * 9 * cos(angle) * sin(PI * ratio),
          ],
        );
      points = [...points, ...(side === 1 ? half : [...half].reverse())];
    }
    points = points.map(([x, y]): Point => [x, min(91, y)]);
    drawing.line(points, 1.8, 'white');
  } else if (0.66 < time && time < 0.84) {
    drawing.impact([76, 36], 100);
  }
  drawing.ground({ y: 92 });
  return drawing;
}

export function drawSlackline(time: number): Drawing {
  const drawing = new Drawing();
  const jump = max(0, min(1, (time - 0.4) / 0.36));
  const height = 11 * sin(PI * jump);
  const inAir = 0 < jump && jump < 1;
  const balance = !inAir ? wave(time, 3) : 0;
  const vibration = time > 0.76 ? 5 * wave(time, 7) * max(0, 1 - (time - 0.76) * 6) : 0;
  const sag = !inAir ? 6 : 0;
  const middle: Point = [50, 76 + sag + vibration];
  for (const x of [8, 92]) {
    drawing.line(
      [
        [x, 92],
        [x, 70],
      ],
      4,
      'blue',
    );
  }
  drawing.line([[8, 75], middle, [92, 75]], 2.6, 'gold');
  const split = sin(PI * jump);
  drawing.athlete({
    hip: [50 + 2 * balance, 48 + sag + (!inAir ? vibration : 0) - height],
    torso: 9 * balance,
    head: -6 * balance,
    legs: [
      [8 + 84 * split, -6 + 96 * split],
      [-4 - 86 * split, -8 - 80 * split],
    ],
    arms: [
      [94 + 28 * balance + 30 * split, 100 + 34 * balance + 36 * split],
      [-94 + 28 * balance - 30 * split, -100 + 34 * balance - 36 * split],
    ],
  });
  drawing.ground({ y: 94, start: 3, end: 97 });
  return drawing;
}

/** The bow is held with the feet, while standing on the hands. */
export function drawAcrobaticBow(time: number): Drawing {
  const drawing = new Drawing();
  const tension = keys(time, [0, 0], [0.12, 0], [0.42, 1], [0.52, 1], [0.55, 0], [1, 0]);
  const hip: Point = [32 + 0.8 * wave(time, 2), 45];
  const neck = go(hip, 6, TORSO);
  // The two hands on the ground
  for (const [x, width, color] of [
    [41, 5.4, 'grey'],
    [33, 5.8, 'white'],
  ] as const) {
    drawing.limb(
      neck,
      reach(neck, [x, 86], UPPER_ARM * 1.12, FOREARM * 1.12, 1),
      [UPPER_ARM * 1.12, FOREARM * 1.12],
      width,
      color,
    );
  }
  drawing.disc(go(neck, 40, 9.5), HEAD, 'white');
  // One foot holds the bow, the other one the string
  const front: Point = [hip[0] + 24, 25];
  const string: Point = [front[0] - 5 - 12 * tension, front[1]];
  drawing.limb(hip, reach(hip, front, THIGH, SHIN, 1), [THIGH, SHIN], 6.4, 'grey');
  drawing.line([hip, neck], 9.5, 'white');
  drawing.bow(front, tension);
  drawing.limb(hip, reach(hip, string, THIGH, SHIN, 1), [THIGH, SHIN], 6.8, 'white');
  let target: Point = [86, 40];
  if (time > 0.61) {
    target = [86 + 1.6 * sin((time - 0.61) * 90) * max(0, 1 - (time - 0.61) * 9), 40];
  }
  drawing.line(
    [
      [86, 88],
      [86, 50],
    ],
    2.6,
    'blue',
  );
  drawing.target(target);
  if (time < 0.54 || time > 0.96) {
    drawing.arrow(string);
  } else {
    const ratio = min(1, (time - 0.54) / 0.08);
    drawing.arrow(
      [
        string[0] + ratio * (target[0] - 20 - string[0]),
        string[1] + ratio * (target[1] - 4 - string[1]),
      ],
      84,
    );
  }
  drawing.ground();
  return drawing;
}

/** Two holds are climbed, then an arrow is shot. */
export function drawArcEscalation(time: number): Drawing {
  const drawing = new Drawing();
  const climbing = keys(time, [0, 0], [0.34, 1], [1, 1]);
  const scroll = 24 * climbing;
  drawing.line(
    [
      [13, 2],
      [13, 98],
    ],
    3,
    'blue',
  );
  for (const index of range(-1, 5)) {
    const y = 14 + 24 * index + scroll;
    if (4 < y && y < 96) {
      drawing.disc([16, y], 3.8, 'gold');
    }
  }
  const hip: Point = [30, 60 + 1.5 * wave(climbing)];
  drawing.line([[24, 2], go(hip, 180, 8)], 1.8, 'grey');
  const legs: Point[] = [
    reach(hip, [18, 74 + 12 * abs(wave(climbing, 1)) * -1 + 6], THIGH, SHIN, 1),
    reach(hip, [18, 88 - 14 * abs(wave(climbing, 1))], THIGH, SHIN, 1),
  ];
  let target: Point = [84, 32 + keys(time, [0, 24], [0.34, 0], [1, 0])];
  target = [target[0], target[1] + 24 * keys(time, [0, 0], [0.86, 0], [1, 1])];
  drawing.target(target, 0.9);
  if (time < 0.34) {
    const shoulder = go(go(hip, 180, TORSO), 0, 1.5);
    const hands: Point[] = [
      [18, 24 + 14 * wave(climbing, 1, 0.1)],
      [18, 24 - 14 * wave(climbing, 1, 0.1)],
    ];
    drawing.athlete({
      hip,
      torso: 0,
      legs,
      arms: hands.map(hand => reach(shoulder, hand, UPPER_ARM, FOREARM, 1)),
    });
    // The bow is carried on the back
    const start = drawing.shapes.length;
    drawing.bow([44, 48], 0);
    drawing.rotate(start, [42, 48], 12);
  } else {
    drawArcher(drawing, 0.1 + ((time - 0.34) / 0.66) * 0.87, hip, 0, legs, target);
  }
  return drawing;
}

export function drawParkour(time: number): Drawing {
  const drawing = new Drawing();
  // The blocks come from the right
  const blockX = 130 - 130 * time;
  if (blockX < 98) {
    const left = max(3, blockX - 13);
    const right = min(97, blockX + 13);
    if (right > left) {
      drawing.polygon(
        [
          [left, 87],
          [right, 87],
          [right, 66],
          [left, 66],
        ],
        'gold',
      );
      if (left < blockX - 7 && blockX - 7 < 94) {
        drawing.line(
          [
            [max(left, blockX - 8) + 1, 76],
            [min(right, blockX + 8) - 1, 76],
          ],
          1.8,
          'background',
        );
      }
    }
  }
  const jump = max(0, min(1, (time - 0.38) / 0.44));
  const air = sin(PI * jump);
  const phase = time * 3;
  let limbs = run(phase);
  if (air > 0) {
    const mix = min(1, 1.6 * air);
    const tucked: typeof limbs = {
      legs: [
        [92, 62],
        [74, 40],
      ],
      arms: [
        [20, 6],
        [-150, -170],
      ],
    };
    const mixLimbs = (first: Point[], last: Point[]) =>
      first.map(
        ([a, b], index): Point => [
          (1 - mix) * a + mix * last[index][0],
          (1 - mix) * b + mix * last[index][1],
        ],
      );
    limbs = { legs: mixLimbs(limbs.legs, tucked.legs), arms: mixLimbs(limbs.arms, tucked.arms) };
  }
  drawing.athlete({
    hip: [40 + 2 * air, 57 + 1.6 * cos(4 * PI * phase) * (1 - air) - 17 * air],
    torso: 17 + 12 * air,
    ...limbs,
  });
  if (air > 0.3) {
    for (const y of [46, 56, 66]) {
      drawing.line(
        [
          [6, y],
          [6 + 13 * air, y],
        ],
        2.2,
        'blue',
      );
    }
  }
  drawing.movingGround(time, { y: 91, speed: 5 });
  return drawing;
}
