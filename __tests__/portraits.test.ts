/** The faces must not change, even in the saves of the first version of the game. */
import references from './fixtures/portraits.json';
import type { Gender, Mood } from '../src/engine/types';
import { drawPortrait } from '../src/portraits/drawing';
import {
  ALL_CLOTHES_COLORS, ALL_EYES_COLORS, ALL_HAIR_COLORS, ALL_HAIRCUTS, chooseFeatures,
} from '../src/portraits/features';
import { generateId } from '../src/engine/random';
import layers from '../src/portraits/layers.json';

test.each(references)('portrait $id', ({ id, gender, age, features }) => {
  expect(chooseFeatures(id, gender as Gender, age)).toMatchObject(features);
});

test('the portraits depend on the mood', () => {
  const [{ id, gender, age }] = references;
  const [normal, tired, hurt] = (['normal', 'tired', 'hurt'] as Mood[]).map(
    mood => JSON.stringify(drawPortrait(id, gender as Gender, age, mood)));
  expect(new Set([normal, tired, hurt]).size).toBe(3);
});

test('the new athletes can have all the features, which are all drawn', () => {
  for (const gender of ['female', 'male'] as Gender[]) {
    const faces = Array.from({ length: 3000 }, () => chooseFeatures(generateId(), gender, 20));
    const getAll = (key: 'haircut' | 'hairColor' | 'eyesColor' | 'clothesColor') =>
      new Set(faces.map(face => face[key]));
    expect(getAll('haircut')).toEqual(new Set(ALL_HAIRCUTS[gender]));
    expect(getAll('eyesColor')).toEqual(new Set(ALL_EYES_COLORS));
    expect(getAll('clothesColor')).toEqual(new Set(ALL_CLOTHES_COLORS.map(([main]) => main)));
    ALL_HAIR_COLORS.forEach(color => expect(getAll('hairColor')).toContain(color));
    ALL_HAIRCUTS[gender].filter(haircut => haircut !== 'bald').forEach(
      haircut => expect(layers).toHaveProperty([`hair/${haircut}_front`]));
  }
});

test('the athletes of the previous versions keep their face', () => {
  const id = '0c1d2e3f-1111-4222-8333-444455556666';
  const countNew = (version: string) => Array.from({ length: 300 }, (_, index) =>
    chooseFeatures(`${id.slice(0, 14)}${version}${index + 100}${id.slice(18)}`, 'female', 20))
    .filter(({ haircut }) => ALL_HAIRCUTS.female.indexOf(haircut) >= 15).length;
  expect(countNew('4')).toBe(0);
  expect(countNew('8')).toBeGreaterThan(0);
});
