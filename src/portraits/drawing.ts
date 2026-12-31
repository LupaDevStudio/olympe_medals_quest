/** Shapes of the portrait of an athlete, from the back to the front. */
import type { Gender, Mood } from '../engine/types';
import { Appearance, chooseFeatures } from './features';
import layersData from './layers.json';

export type Shape = {
  d: string;
  fill?: string;
  fillOpacity?: number;
  fillRule?: 'evenodd';
  stroke?: string;
  strokeWidth?: number;
  strokeOpacity?: number;
  transform?: string;
  /** Path outside of which nothing is displayed. */
  clip?: string;
};
/** The layers in gray levels are colored: the darker levels are shadows, the others are lights. */
type Layer = { isGray: boolean; shapes: Shape[] };
const LAYERS = layersData as Record<string, Layer>;

/** Area displayed, around the head and the shoulders. */
export const VIEW_BOX = '8 18 384 384';
/** Size of one pixel of the first version of the portraits. */
const PIXEL = 0.96;
/** Color replaced by a gradient. */
export const BLUSH = 'blush';

const GRAY_MIDDLE = 128;
const SHADOW_COLOR = '#140b1e';
const LIGHT_COLOR = '#fff8e8';
const HAIR_SHADOW_COLOR = '#5a1f2e';
const HAIR_SHADOW_OFFSET = 7 * PIXEL;
const HAIR_SHADOW_OPACITY = 0.45;

type Rgb = number[];
const readColor = (color: string): Rgb =>
  [1, 3, 5].map(index => parseInt(color.slice(index, index + 2), 16));
const mixColors = (first: Rgb, second: Rgb, ratio: number): Rgb =>
  first.map((value, index) => value * (1 - ratio) + second[index] * ratio);
const writeColor = (color: Rgb) => `rgb(${color.map(Math.round).join(', ')})`;

/** Color replacing a gray level. */
function colorGray(gray: string, color: string): string {
  const [level] = readColor(gray);
  const middle = readColor(color);
  return writeColor(level <= GRAY_MIDDLE
    ? mixColors(mixColors(middle, readColor(SHADOW_COLOR), 0.86), middle, level / GRAY_MIDDLE)
    : mixColors(
      middle, mixColors(middle, readColor(LIGHT_COLOR), 0.85),
      (level - GRAY_MIDDLE) / (255 - GRAY_MIDDLE)));
}

/** Move a path made of absolute coordinates down. */
const movePath = (path: string, offset: number) => path.replace(
  /(-?[\d.]+)([ ,]+)(-?[\d.]+)/g,
  (_, x, space, y) => `${x}${space}${Number(y) + offset}`);

const isGrayLevel = (color?: string): color is string =>
  color !== undefined && /^#(..)\1\1$/.test(color);

export function drawPortrait(
  id: string, gender: Gender, age: number, mood: Mood, appearance: Appearance | null = null,
): Shape[] {
  const features = chooseFeatures(id, gender, age, appearance);
  const { skinColor, hairColor, eyesOffset } = features;
  const result: Shape[] = [];
  const add = (name: string, color = '', offset = 0, clip?: string) => {
    const layer = LAYERS[name];
    if (layer === undefined) {
      return;
    }
    const getColor = (value?: string) =>
      layer.isGray && isGrayLevel(value) ? colorGray(value, color) : value;
    for (const shape of layer.shapes) {
      result.push({
        ...shape,
        fill: getColor(shape.fill),
        stroke: getColor(shape.stroke),
        transform: offset === 0 ? shape.transform : `translate(0 ${offset * PIXEL})`,
        clip: clip ?? shape.clip,
      });
    }
  };
  // The head is drawn after the ears
  const headPath = LAYERS[`head/${features.head}`].shapes
    .find(shape => shape.clip !== undefined)?.clip ?? '';

  /* Body */
  add(`hair/${features.haircut}_back`, hairColor);
  add('body/neck', skinColor);
  add(`body/${features.clothes}_primary`, features.clothesColor);
  add(`body/${features.clothes}_secondary`, features.detailsColor);

  /* Head */
  // Hair behind the ears, but before the shoulders
  add(`hair/${features.haircut}_middle`, hairColor);
  add(`head/${features.head}`, skinColor);
  const frontHair = LAYERS[`hair/${features.haircut}_front`];
  if (frontHair !== undefined) {
    // Shadow of the hair on the face
    result.push({
      d: movePath(
        frontHair.shapes.filter(shape => shape.fill !== undefined && shape.clip === undefined)
          .map(shape => shape.d).join(' '), HAIR_SHADOW_OFFSET),
      fill: writeColor(mixColors(readColor(skinColor), readColor(HAIR_SHADOW_COLOR), 0.6)),
      fillOpacity: HAIR_SHADOW_OPACITY,
      clip: headPath,
    });
  }
  if (features.hasBlush) {
    add('mouth/blush');
  }
  if (features.hasFreckles) {
    add('extra/freckles', skinColor);
  }
  if (features.hasMole) {
    add('extra/mole', skinColor);
  }
  if (features.hasLines) {
    add('extra/age_lines', skinColor);
  }
  if (mood === 'tired') {
    add('extra/eye_bags', skinColor, eyesOffset);
  }

  /* Face */
  if (features.beard !== null) {
    add(`beard/${features.beard}`, hairColor, 0, headPath);
  }
  add(`nose/${features.nose}`, skinColor, features.noseOffset);
  add(`mouth/${mood === 'normal' ? features.mouth : mood}`, '', features.mouthOffset);
  if (mood === 'hurt') {
    add('eye/closed', skinColor, eyesOffset);
  } else {
    add(`eye/${features.eyes}_white`, '', eyesOffset);
    add(`eye/${features.eyes}_iris`, features.eyesColor, eyesOffset);
    add(`eye/${features.eyes}_line`, '', eyesOffset);
    if (mood === 'tired') {
      add('eye/eyelid', skinColor, eyesOffset);
    } else if (gender === 'female') {
      add('eye/lashes', '', eyesOffset);
    }
  }
  add(`eyebrow/${features.eyebrows}`, hairColor, features.eyebrowsOffset);
  if (features.hasScar) {
    add('extra/scar', skinColor);
  }

  /* Before the head */
  if (features.glasses !== null) {
    add(`extra/${features.glasses}`, '', eyesOffset);
  }
  add(`hair/${features.haircut}_front`, hairColor);
  if (features.earrings !== null) {
    add(`extra/${features.earrings}`);
  }
  if (mood === 'hurt') {
    add('extra/bandage');
    add('extra/plaster');
  } else if (features.hasHeadband) {
    add('extra/headband', features.headbandColor);
  }
  if (mood === 'tired') {
    add('extra/sweat');
  }
  return result;
}
