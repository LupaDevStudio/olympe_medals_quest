/** Choice of the face of an athlete, which only depends on their id, gender and age. */
import { ID_VERSION } from '../engine/random';
import type { Gender } from '../engine/types';
import { SeededRandom } from './seededRandom';

/* Colors */

export const SKIN_COLORS = [
  '#f7d7c0', '#f3cba9', '#eebd94', '#e2ab7d', '#d19a6b',
  '#bd8458', '#a87149', '#91603d', '#7b4f33', '#66402a'];
/** From this index, the skin is considered as dark. */
const INDEX_DARK_SKIN = 6;
const NATURAL_HAIR_COLORS = [
  '#2a2430', '#35272a', '#4a3027', '#6b4229', '#8b5a35', '#a8683a',
  '#c4552d', '#a23b26', '#d59a4a', '#e6bf6d', '#f0d894'];
const DARK_HAIR_COLORS = ['#2a2430', '#35272a', '#3b2a25', '#4a3027'];
const FANCY_HAIR_COLORS = [
  '#2f7fa3', '#3d5bb5', '#7a4fb0', '#d9548f', '#e98aa8', '#38a08a', '#b9c4d6', '#c43a4e'];
const OLD_HAIR_COLORS = ['#8d8f98', '#b5b7bf', '#d3d3d6'];
const WHITE_HAIR_COLOR = '#f2f1f6';
const PROBABILITY_FANCY_HAIR = 0.22;
const EYES_COLORS = [
  '#6b4226', '#7f5530', '#4b3224', '#3f7d4e', '#5f8f4a', '#3a76b8', '#4fa3cf', '#7a8794',
  '#b07a32'];
const PURPLE_EYES_COLOR = '#8a68bd';
/** Main fabric and details. */
const CLOTHES_COLORS = [
  ['#247a91', '#f4f6f8'], ['#1f3a5f', '#e8b84a'], ['#c8403f', '#f6f1e7'], ['#f1f3f6', '#247a91'],
  ['#2f9e76', '#f4f6f8'], ['#e98a35', '#27364a'], ['#6a4c9c', '#e9d9f7'], ['#2b2f3a', '#e0564f'],
  ['#e8b93f', '#2a4a73'], ['#d9628f', '#fbe9f0'], ['#5aa7d6', '#1f3a5f'], ['#8fae3f', '#2f3d2a']];
const NEW_CLOTHES_COLORS = [
  ['#8ccbee', '#ffffff'], ['#f8f8fa', '#d8433f'], ['#1b1e27', '#f4f6f8'], ['#7d2c3c', '#ecd2a0'],
  ['#8ed3bd', '#ffffff'], ['#f2b5c6', '#7a3b5a'], ['#f6cf3f', '#1b1e27'], ['#c9b8ec', '#5b3f94']];
export const HEADBAND_COLORS = ['#e0564f', '#f4f6f8', '#247a91', '#e8b84a', '#2b2f3a'];

/* Shapes, some of them being more frequent */

export const HEADS: Record<Gender, string[]> = {
  female: ['oval', 'round', 'heart', 'oval', 'long'],
  male: ['oval', 'square', 'round', 'long', 'square'],
};
export const EYES = ['almond', 'round', 'narrow', 'hooded', 'monolid', 'downturned'];
export const EYEBROWS: Record<Gender, string[]> = {
  female: ['arched', 'thin', 'soft', 'straight'],
  male: ['straight', 'thick', 'angled', 'soft'],
};
export const NOSES = ['button', 'straight', 'wide', 'pointed', 'aquiline', 'small'];
export const MOUTHS: Record<Gender, string[]> = {
  female: ['smile', 'grin', 'teeth', 'smirk', 'neutral', 'full', 'full'],
  male: ['smile', 'grin', 'teeth', 'smirk', 'neutral'],
};
export const BEARDS = ['full', 'stubble', 'goatee', 'moustache', 'chin'];
const PROBABILITY_BEARD = 0.4;
export const CLOTHES = ['tshirt', 'vneck', 'tracksuit', 'tank', 'hoodie', 'polo'];
const HAIRCUTS: Record<Gender, string[]> = {
  female: [
    'long_straight', 'long_fringe', 'wavy', 'bob', 'ponytail', 'pigtails', 'bun', 'afro',
    'curly_long', 'braids', 'pixie', 'side_swept', 'half_up', 'curly_short', 'undercut'],
  male: [
    'crew', 'buzz', 'side_part', 'spiky', 'undercut', 'messy', 'curly_short', 'slick_back',
    'mohawk', 'quiff', 'fade_curls', 'bowl', 'afro', 'braids', 'bun', 'bald'],
};
const NEW_HAIRCUTS: Record<Gender, string[]> = {
  female: ['wide_bob', 'bob_fringe', 'wavy_bob', 'space_buns', 'side_braid', 'locs'],
  male: ['curtains', 'mullet', 'locs'],
};
export const GLASSES = ['glasses_round', 'glasses_square'];
export const EARRINGS = ['earrings', 'studs'];
/** Haircuts which do not leave enough space for a headband. */
export const HAIRCUTS_WITHOUT_HEADBAND = [
  'long_fringe', 'bowl', 'bald', 'buzz', 'mohawk', 'messy', 'side_swept', 'pixie', 'spiky',
  'bob_fringe', 'side_braid', 'curtains', 'mullet'];

/* Everything which can be chosen randomly, the last items being only given to the recent athletes */

export const ALL_HAIR_COLORS = [...NATURAL_HAIR_COLORS, ...FANCY_HAIR_COLORS, WHITE_HAIR_COLOR];
export const ALL_EYES_COLORS = [...EYES_COLORS, PURPLE_EYES_COLOR];
export const ALL_CLOTHES_COLORS = [...CLOTHES_COLORS, ...NEW_CLOTHES_COLORS];
/** The user has more choices: adding them above would change the faces of the other athletes. */
export const CUSTOM_HAIR_COLORS = [...ALL_HAIR_COLORS, '#b5e0f7'];
export const CUSTOM_EYES_COLORS = [...ALL_EYES_COLORS, '#e3ac1c', '#c42a2e', '#e2562a'];
export const CUSTOM_CLOTHES_COLORS = [
  ...ALL_CLOTHES_COLORS, ['#b07d2e', '#f6e6bd'], ['#7c5422', '#e2b54c'], ['#e0492a', '#1b1e27']];
export const ALL_HAIRCUTS: Record<Gender, string[]> = {
  female: [...HAIRCUTS.female, ...NEW_HAIRCUTS.female],
  male: [...HAIRCUTS.male, ...NEW_HAIRCUTS.male],
};

/* Accessories */

const PROBABILITY_ACCESSORIES = {
  glasses: 0.12, headband: 0.18, earrings: 0.35, freckles: 0.18, mole: 0.08, scar: 0.05,
};
type Accessory = keyof typeof PROBABILITY_ACCESSORIES;

/** Ages from which the athletes have a beard, lines on the face or gray hair. */
const AGE_BEARD = 20;
const AGE_LINES = 36;
const AGE_GRAY_HAIR = 42;

type Features = ReturnType<typeof chooseRandomFeatures>;
/** Part of the face which can be chosen by the user, the rest depending on the age. */
const APPEARANCE_KEYS = [
  'skinColor', 'hairColor', 'eyesColor', 'clothesColor', 'detailsColor', 'headbandColor', 'head',
  'eyes', 'eyebrows', 'nose', 'mouth', 'haircut', 'clothes', 'beard', 'hasFreckles', 'hasMole',
  'hasScar', 'glasses', 'earrings', 'hasHeadband'] as const;
export type Appearance = Pick<Features, typeof APPEARANCE_KEYS[number]>;

/** The portrait does not change between two of these stages. */
export const getAgeStage = (age: number) =>
  [AGE_BEARD, AGE_LINES, AGE_GRAY_HAIR].filter(limit => age >= limit).length;

/**
 * Whether an athlete can have the features added after the version 1.1.3.
 *
 * The version of the id, which is a UUID, gives this information without changing the other faces.
 */
const isRecentAthlete = (id: string) => id[14] === ID_VERSION;

/** The order of the choices must not change, otherwise all the faces would be different. */
function chooseRandomFeatures(id: string, gender: Gender, age: number) {
  const random = new SeededRandom(id);
  const isRecent = isRecentAthlete(id);
  // The gender was chosen here in the first version
  random.choose(['male', 'female']);

  const skinIndex = random.below(SKIN_COLORS.length);
  const isDark = skinIndex >= INDEX_DARK_SKIN;
  const naturalColor = random.choose(isDark ? DARK_HAIR_COLORS : NATURAL_HAIR_COLORS);
  const fancyColor = random.choose(
    isRecent ? [...FANCY_HAIR_COLORS, WHITE_HAIR_COLOR] : FANCY_HAIR_COLORS);
  const oldColor = random.choose(
    isRecent ? [...OLD_HAIR_COLORS, WHITE_HAIR_COLOR] : OLD_HAIR_COLORS);
  const youngColor = random.random() < PROBABILITY_FANCY_HAIR ? fancyColor : naturalColor;
  const eyesColor = random.choose(
    isDark ? EYES_COLORS.slice(0, 3) : isRecent ? ALL_EYES_COLORS : EYES_COLORS);
  const [clothesColor, detailsColor] = random.choose(
    isRecent ? ALL_CLOTHES_COLORS : CLOTHES_COLORS);
  const headbandColor = random.choose(HEADBAND_COLORS);

  const head = random.choose(HEADS[gender]);
  const eyes = random.choose(EYES);
  const eyebrows = random.choose(EYEBROWS[gender]);
  const nose = random.choose(NOSES);
  const mouth = random.choose(MOUTHS[gender]);
  const haircut = random.choose((isRecent ? ALL_HAIRCUTS : HAIRCUTS)[gender]);
  const clothes = random.choose(CLOTHES);
  const beard = random.choose(BEARDS);
  const hasBeard = random.random() < PROBABILITY_BEARD && gender === 'male' && age >= AGE_BEARD;

  // Small variations of position
  const eyesOffset = random.integer(-3, 3);
  const eyebrowsOffset = random.integer(-3, 3);
  const noseOffset = random.integer(-2, 3);
  const mouthOffset = random.integer(-2, 3);

  const accessories = (Object.keys(PROBABILITY_ACCESSORIES) as Accessory[])
    .filter(accessory => random.random() < PROBABILITY_ACCESSORIES[accessory]);
  const glasses = random.choose(GLASSES);
  const earrings = random.choose(EARRINGS);

  return {
    gender,
    skinColor: SKIN_COLORS[skinIndex],
    hasBlush: !isDark,
    hairColor: age >= AGE_GRAY_HAIR ? oldColor : youngColor,
    eyesColor, clothesColor, detailsColor, headbandColor,
    head, eyes, eyebrows, nose, mouth, haircut, clothes,
    beard: hasBeard ? beard : null,
    hasLines: age >= AGE_LINES,
    eyesOffset, eyebrowsOffset, noseOffset, mouthOffset,
    hasFreckles: accessories.includes('freckles'),
    hasMole: accessories.includes('mole'),
    hasScar: accessories.includes('scar'),
    glasses: accessories.includes('glasses') ? glasses : null,
    earrings: accessories.includes('earrings') && gender === 'female' ? earrings : null,
    hasHeadband: accessories.includes('headband') && !HAIRCUTS_WITHOUT_HEADBAND.includes(haircut),
  };
}

/** Appearance of an athlete, partly chosen by the user for the custom ones. */
export function chooseFeatures(
  id: string, gender: Gender, age: number, appearance: Appearance | null = null,
): Features {
  const features = chooseRandomFeatures(id, gender, age);
  if (appearance === null) {
    return features;
  }
  return {
    ...features,
    ...appearance,
    hairColor: age >= AGE_GRAY_HAIR ? features.hairColor : appearance.hairColor,
    hasBlush: SKIN_COLORS.indexOf(appearance.skinColor) < INDEX_DARK_SKIN,
    hasHeadband: appearance.hasHeadband && !HAIRCUTS_WITHOUT_HEADBAND.includes(appearance.haircut),
    eyesOffset: 0, eyebrowsOffset: 0, noseOffset: 0, mouthOffset: 0,
  };
}

/** Choose an appearance randomly, as the one of the other athletes. */
export function generateAppearance(id: string, gender: Gender): Appearance {
  const features = chooseRandomFeatures(id, gender, AGE_BEARD);
  return Object.fromEntries(APPEARANCE_KEYS.map(key => [key, features[key]])) as Appearance;
}
