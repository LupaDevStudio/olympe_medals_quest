/** Pictograms of the official sports. */
import { modulo, range } from '../engine/math';
import {
  abs,
  climb,
  cos,
  Drawing,
  FOREARM,
  go,
  HEAD,
  keys,
  max,
  min,
  NECK,
  PI,
  Point,
  radians,
  reach,
  rotate,
  run,
  SHIN,
  sin,
  THIGH,
  TORSO,
  UPPER_ARM,
  wave,
} from './drawing';
import { drawArcher } from './islandSports';

/** Front crawl seen from the side. */
export function drawSwimming(time: number): Drawing {
  const drawing = new Drawing();
  const bounce = 0.8 * wave(time, 2);
  const hip: Point = [38, 58 + bounce];
  const neck: Point = [57, 55.5 + bounce];
  const angle = 360 * time;
  const getArm = (phase: number): Point => {
    // The arm is straight in the water, bent outside
    const direction = 90 - phase;
    const outside = max(0, -cos(radians(direction)));
    return [direction + 22 * outside, direction - 58 * outside];
  };
  drawing.limb(neck, getArm(angle + 180), [11, 11], 5.4, 'grey');
  for (const [shift, width, color] of [
    [0.5, 6, 'grey'],
    [0, 6.4, 'white'],
  ] as const) {
    const kick = 13 * wave(time, 3, shift);
    drawing.limb(hip, [-88 + kick, -86 + 1.4 * kick], [13, 13], width, color);
  }
  drawing.line([hip, neck], 9.5, 'white');
  const head: Point = [69, 53 + bounce];
  drawing.disc(head, HEAD, 'white');
  drawing.line(
    [
      [head[0] - 5, head[1] - 3.4],
      [head[0] + 3, head[1] - 5.4],
    ],
    3.4,
    'gold',
  );
  drawing.limb(neck, getArm(angle), [11, 11], 8.4, 'background');
  drawing.limb(neck, getArm(angle), [11, 11], 5.6, 'white');
  drawing.water(time, { y: 66 });
  // The lane rope
  for (const index of range(8)) {
    const x = index * 14 - modulo(time * 3, 1) * 14;
    if (5 < x && x < 95) {
      drawing.line(
        [
          [max(4, x - 3), 82],
          [min(96, x + 3), 82],
        ],
        4.4,
        'gold',
      );
    }
  }
  for (const shift of [0, 0.33, 0.66]) {
    const ratio = modulo(time * 2 + shift, 1);
    drawing.disc(
      [12 - 6 * ratio + 10 * shift, 56 - 14 * sin(PI * ratio)],
      1.9 * (1 - ratio) + 0.4,
      'blue',
    );
  }
  return drawing;
}

/** A couple dances, one of the dancers turns under the arm of the other one. */
export function drawDance(time: number): Drawing {
  const drawing = new Drawing();
  const sway = 3 * wave(time, 2);
  const turn = keys(time, [0, 0], [0.42, 0], [0.84, 1], [1, 1]);
  const raised = keys(time, [0, 0], [0.34, 0], [0.48, 1], [0.78, 1], [0.92, 0], [1, 0]);
  const joined: Point = [52 + 0.5 * sway, 47 - 20 * raised];
  // The dancer with the dress, who becomes thin during the turns
  const width = cos(4 * PI * turn);
  const center = 69 + sway;
  let hip: Point = [center, 58];
  let shoulder = go(go(hip, 184, TORSO * 0.92), 4, 1.5);
  const step = 14 * wave(time, 2);
  drawing.limb(hip, [-8 + step, -4 + step], [THIGH, SHIN], 6, 'grey');
  drawing.limb(hip, [8 - step, 4 - step], [THIGH, SHIN], 6.2, 'white');
  const flare = 6 * abs(sin(4 * PI * turn));
  drawing.polygon(
    [
      [center - 3.5, 52],
      [center + 3.5, 52],
      [center + 13 + flare, 72 - 0.7 * flare],
      [center - 13 - flare, 72 - 0.7 * flare],
    ],
    'gold',
  );
  drawing.line([hip, go(hip, 184, TORSO * 0.92)], 8.5, 'white');
  const head = go(hip, 184, TORSO * 0.92 + NECK);
  drawing.disc(head, HEAD * 0.95, 'white');
  drawing.disc([head[0] + 6 * width, head[1] - 4], 3.2, 'white');
  const otherHand = 60 + 50 * raised;
  drawing.limb(shoulder, [otherHand, otherHand + 40], [9, 9], 5.2, 'grey');
  drawing.nearArm(shoulder, reach(shoulder, joined, UPPER_ARM * 1.15, FOREARM * 1.15, 1), 1.15);
  hip = [34 + sway, 60];
  shoulder = go(go(hip, 178, TORSO), -2, 1.5);
  drawing.athlete({
    hip,
    torso: 2 + 0.6 * sway,
    legs: [
      [16 + step, 2 + step],
      [-14 - step, -18 - step],
    ],
    arms: [reach(shoulder, joined, UPPER_ARM, FOREARM, -1), [-46, 30]],
  });
  drawing.notes(time, [12, 34], [90, 30]);
  drawing.ground();
  return drawing;
}

export function drawFencing(time: number): Drawing {
  const drawing = new Drawing();
  for (const index of range(2)) {
    const phase = modulo(time + 0.5 * index, 1);
    const lunge = keys(phase, [0, 0], [0.1, 0], [0.2, 1], [0.28, 1], [0.42, 0], [1, 0]);
    const retreat = keys(phase, [0, 0], [0.58, 0], [0.7, 1], [0.8, 1], [0.95, 0], [1, 0]);
    const start = drawing.shapes.length;
    const hands = drawing.athlete({
      hip: [19 + 11 * lunge - 4 * retreat, 63 + 5 * lunge],
      torso: 2 + 16 * lunge - 8 * retreat,
      legs: [
        [38 + 28 * lunge, -12 + 12 * lunge],
        [-34 - 24 * lunge, -14 - 40 * lunge],
      ],
      scale: 0.8,
      arms: [
        [50 + 40 * lunge, 104 - 14 * lunge + 24 * retreat],
        [-116 + 20 * lunge, -168 + 66 * lunge],
      ],
    });
    drawing.foil(hands.nearHand, 98 - 8 * lunge + 34 * retreat, 22);
    if (index === 1) {
      drawing.mirror(start);
    }
  }
  for (const impactTime of [0.18, 0.68]) {
    if (0 < time - impactTime && time - impactTime < 0.12) {
      drawing.star([50, 40], 9 * sin((PI * (time - impactTime)) / 0.12), 'white');
    }
  }
  drawing.ground();
  return drawing;
}

export function drawJavelin(time: number): Drawing {
  const drawing = new Drawing();
  const launch = keys(time, [0, 0], [0.42, 0], [0.55, -0.3], [0.64, 1], [0.8, 1], [1, 0]);
  const isRunning = time < 0.45 || time > 0.92;
  let limbs: { legs: Point[]; arms: Point[] };
  let hip: Point;
  let torso: number;
  if (isRunning) {
    limbs = run(time * 4);
    limbs.arms = [
      [-150, -172],
      [62, 84],
    ];
    hip = [38, 57 + 1.6 * cos(16 * PI * time)];
    torso = 6;
  } else {
    limbs = {
      legs: [
        [38 - 6 * launch, 6 - 10 * launch],
        [-34 - 8 * launch, -22 - 26 * launch],
      ],
      arms: [
        [-150 - 72 * max(0, launch), -172 - 90 * max(0, launch)],
        [62 - 92 * launch, 84 - 110 * launch],
      ],
    };
    hip = [38 + 6 * launch, 59];
    torso = 2 + 24 * launch;
  }
  const hands = drawing.athlete({ hip, torso, ...limbs });
  if (time < 0.6 || time > 0.92) {
    const hand = hands.nearHand;
    const angle = 104;
    const ratio = time < 0.6 ? 1 : (time - 0.92) / 0.08;
    if (ratio > 0.5) {
      drawing.line([go(hand, angle, -20), go(hand, angle, 24)], 2.6, 'gold');
    }
  } else {
    const ratio = (time - 0.6) / 0.32;
    const center: Point = [52 + 70 * ratio, 27 - 26 * ratio + 20 * ratio ** 2];
    const angle = 106 - 16 * ratio;
    const ends: Point[] = [go(center, angle, -22), go(center, angle, 22)];
    if (ends[0][0] < 97) {
      ends[1] =
        ends[1][0] < 98
          ? ends[1]
          : [
              98,
              ends[0][1] +
                ((ends[1][1] - ends[0][1]) * (98 - ends[0][0])) / (ends[1][0] - ends[0][0]),
            ];
      drawing.line(ends, 2.6, 'gold');
    }
  }
  if (isRunning) {
    drawing.movingGround(time, { speed: 8 });
  } else {
    drawing.ground();
  }
  return drawing;
}

export function drawBoxing(time: number): Drawing {
  const drawing = new Drawing();
  // The ring
  for (const x of [6, 94]) {
    drawing.line(
      [
        [x, 90],
        [x, 40],
      ],
      3.4,
      'blue',
    );
  }
  for (const y of [50, 64]) {
    drawing.line(
      [
        [6, y],
        [94, y],
      ],
      1.4,
      'blue',
    );
  }
  for (const index of range(2)) {
    const phase = modulo(time + 0.5 * index, 1);
    const punch = keys(phase, [0, 0], [0.1, -0.2], [0.18, 1], [0.32, 0], [1, 0]);
    const jab = keys(phase, [0, 0], [0.3, 0], [0.36, 1], [0.44, 0], [1, 0]);
    const dodge = keys(
      phase,
      [0, 0],
      [0.6, 0],
      [0.68, 1],
      [0.8, 0.2],
      [0.86, 0.8],
      [0.95, 0],
      [1, 0],
    );
    const start = drawing.shapes.length;
    const hands = drawing.athlete({
      hip: [31 + 6 * punch + 3 * jab - 2 * dodge, 63 + 3 * dodge + wave(time, 4, index / 2)],
      torso: 8 + 14 * punch + 6 * jab - 26 * dodge,
      legs: [
        [28 + 6 * dodge, -10 - 6 * dodge],
        [-24 - 6 * punch, -40],
      ],
      scale: 0.84,
      arms: [
        [34 + 58 * punch, 150 - 58 * punch],
        [54 + 38 * jab, 144 - 52 * jab],
      ],
    });
    for (const hand of [hands.farHand, hands.nearHand]) {
      drawing.disc(hand, 5.2, 'background');
      drawing.disc(hand, 4.5, 'gold');
    }
    if (index === 1) {
      drawing.mirror(start);
    }
  }
  drawing.ground({ y: 91, start: 6, end: 94 });
  return drawing;
}

/** The athlete goes over the bar on the back, and falls on the mat. */
export function drawHighJump(time: number): Drawing {
  const drawing = new Drawing();
  drawing.line(
    [
      [56, 88],
      [56, 42],
    ],
    2.6,
    'blue',
  );
  const shake = 0.7 * wave(time, 12) * max(0, 1 - abs(time - 0.62) * 8);
  drawing.line(
    [
      [49, 42 + shake],
      [63, 40 + shake],
    ],
    3,
    'gold',
  );
  const sink = 4 * keys(time, [0, 0], [0.76, 0], [0.82, 1], [0.92, 0.6], [1, 0]);
  drawing.line(
    [
      [69, 84 + sink / 2],
      [92, 84 + sink / 2],
    ],
    9,
    'blue',
  );
  if (time < 0.4) {
    const x = -10 + (42 * time) / 0.4;
    drawing.athlete({
      hip: [x, 60 + 1.4 * cos(24 * PI * time)],
      torso: 12,
      scale: 0.84,
      ...run(time * 6),
    });
  } else if (time < 0.96) {
    const ratio = min(1, (time - 0.4) / 0.38);
    const x = 32 + 40 * ratio;
    const y = 60 - 122 * ratio + 130 * ratio ** 2 + (ratio === 1 ? sink : 0);
    const angle = keys(ratio, [0, -8], [0.5, 100], [1, 104]);
    const start = drawing.shapes.length;
    const arch = sin(PI * min(1, ratio * 1.1));
    drawing.athlete({
      hip: [x, y],
      torso: -16 * arch,
      scale: 0.84,
      legs: [
        [8 - 40 * arch + (60 * max(0, ratio - 0.6)) / 0.4, -20 - 60 * arch],
        [24 - 40 * arch + (50 * max(0, ratio - 0.6)) / 0.4, -10 - 60 * arch],
      ],
      arms: [
        [150 - 120 * ratio, 165 - 130 * ratio],
        [-150 + 100 * ratio, -165 + 100 * ratio],
      ],
    });
    drawing.rotate(start, [x, y], angle);
  }
  drawing.ground({ y: 91 });
  return drawing;
}

/** Giant swing around the horizontal bar. */
export function drawGymnastics(time: number): Drawing {
  const drawing = new Drawing();
  const bar: Point = [50, 50];
  for (const x of [12, 88]) {
    drawing.line(
      [
        [x, 94],
        [x, 50],
      ],
      2.4,
      'blue',
    );
  }
  drawing.line(
    [
      [12, 50],
      [88, 50],
    ],
    2.8,
    'gold',
  );
  // Faster at the bottom than at the top
  const angle = 360 * time + 34 * wave(time);
  const bend = 26 * wave(time, 1, -0.2);
  const start = drawing.shapes.length;
  const neck: Point = [50, 50 + 17];
  drawing.line(
    [
      [52, 50],
      [51, 68],
    ],
    4.4,
    'grey',
  );
  drawing.disc([50 + 4.5, neck[1] - 4], 5.2, 'white');
  const hip = go(neck, 0.4 * bend, 14.5);
  drawing.limb(hip, [bend - 9, bend - 14], [10.5, 11], 5, 'grey');
  drawing.limb(hip, [bend, bend + 2], [10.5, 11], 5.4, 'white');
  drawing.line([neck, hip], 7.6, 'white');
  drawing.line([bar, neck], 6.8, 'background');
  drawing.line([bar, neck], 4.6, 'white');
  drawing.transform(start, point =>
    rotate([bar[0] + 0.8 * (point[0] - bar[0]), bar[1] + 0.8 * (point[1] - bar[1])], bar, angle),
  );
  drawing.disc(bar, 3, 'gold');
  // The trail of the feet
  for (const index of range(1, 5)) {
    drawing.disc(rotate([50, 50 + 41], bar, angle - 11 * index - 10), 1.9 - 0.36 * index, 'gold');
  }
  return drawing;
}

export function drawArchery(time: number): Drawing {
  const drawing = new Drawing();
  let target: Point = [84, 41];
  if (time > 0.6) {
    target = [84 + 1.6 * sin((time - 0.6) * 90) * max(0, 1 - (time - 0.6) * 9), 41];
  }
  drawing.line(
    [
      [84, 48],
      [78, 88],
    ],
    2.6,
    'blue',
  );
  drawing.line(
    [
      [84, 48],
      [90, 88],
    ],
    2.6,
    'blue',
  );
  drawing.target(target);
  drawArcher(
    drawing,
    time,
    [27, 60],
    0,
    [
      [18, 6],
      [-18, -10],
    ],
    target,
  );
  drawing.ground();
  return drawing;
}

export function drawClimbing(time: number): Drawing {
  const drawing = new Drawing();
  const step = 16;
  const getWall = (y: number): number => {
    // The wall leans over the climber
    return 74 - 0.18 * (90 - y);
  };
  drawing.line(
    [
      [getWall(2) + 3, 2],
      [getWall(98) + 3, 98],
    ],
    3,
    'blue',
  );
  for (const index of range(-1, 7)) {
    const y = 10 + index * step + modulo(2 * step * time, step);
    if (5 < y && y < 95) {
      drawing.disc([getWall(y), y], 3.6, 'gold');
    }
  }
  const hip: Point = [47, 60 + 1.2 * wave(time, 2)];
  drawing.line([[38, 2], [39, 30], go(hip, 180, 4)], 1.8, 'grey');
  const shoulder = go(go(hip, 174, TORSO), -6, 1.5);
  const hands = [0, 0.5].map(shift => climb(time + shift, 10, step));
  const feet = [0.5, 0].map(shift => climb(time + shift, 58, step));
  drawing.athlete({
    hip,
    torso: 6,
    head: -10,
    legs: feet.map(y => reach(hip, [getWall(y) - 3, y], THIGH, SHIN, 1)),
    arms: hands.map(y => reach(shoulder, [getWall(y) - 3, y], UPPER_ARM, FOREARM, -1)),
  });
  for (const [index, x] of [...[12, 22].entries()]) {
    const y = 24 + 26 * index + modulo(time * 2, 1) * 20;
    drawing.line(
      [
        [x, y],
        [x, y + 12],
      ],
      2.2,
      'blue',
    );
  }
  return drawing;
}

export function drawSprint(time: number): Drawing {
  const drawing = new Drawing();
  for (const [y, length, shift] of [
    [34, 16, 0],
    [47, 22, 0.4],
    [61, 13, 0.75],
  ]) {
    const x = 30 - modulo(time * 2 + shift, 1) * 34;
    if (x > 4) {
      drawing.line(
        [
          [max(3, x - length), y],
          [x, y],
        ],
        2.6,
        'gold',
      );
    }
  }
  drawing.athlete({ hip: [54, 54 + 1.8 * cos(4 * PI * time + 0.6)], torso: 19, ...run(time) });
  drawing.movingGround(time);
  return drawing;
}
