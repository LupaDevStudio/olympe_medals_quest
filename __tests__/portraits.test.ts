/** The faces must not change, even in the saves of the first version of the game. */
import references from './fixtures/portraits.json';
import type { Gender, Mood } from '../src/engine/types';
import { drawPortrait } from '../src/portraits/drawing';
import { chooseFeatures } from '../src/portraits/features';

test.each(references)('portrait $id', ({ id, gender, age, features }) => {
  expect(chooseFeatures(id, gender as Gender, age)).toMatchObject(features);
});

test('the portraits depend on the mood', () => {
  const [{ id, gender, age }] = references;
  const [normal, tired, hurt] = (['normal', 'tired', 'hurt'] as Mood[]).map(
    mood => JSON.stringify(drawPortrait(id, gender as Gender, age, mood)));
  expect(new Set([normal, tired, hurt]).size).toBe(3);
});
