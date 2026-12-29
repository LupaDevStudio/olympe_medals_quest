/** Levels of the rooms described in the menu of the sports complex. */
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { getRoomLevels, SPORTS_COMPLEX_ID } from '../src/engine/rooms';

const game = new Game({ first_sport: SPORTS_IDS[0] });
const getLevels = (id: string, level: number, isOwned: boolean) =>
  getRoomLevels(game, { id, level, isOwned, title: '', price: 0, image: '' });

test.each([true, false])('all the levels of a room are described (bought: %s)', isOwned => {
  const levels = getLevels('multisports_room', 3, isOwned);
  expect(levels.map(({ level }) => level)).toEqual([3, 2, 1]);
  expect(levels.map(({ details }) => details.map(({ activityId }) => activityId))).toEqual([
    ['sports_1_training_4', 'sports_2_training_3'], ['sports_1_training_3', 'sports_2_training_2'],
    ['sports_1_training_2', 'sports_2_training_1']]);
});

test('the effects which have been replaced are hidden', () => {
  expect(getLevels('canteen', 3, true).map(({ level }) => level)).toEqual([3]);
  // The current effect is compared to the next one
  expect(getLevels('canteen', 3, false).map(({ level }) => level)).toEqual([3, 2]);
});

test('a new room only has one level', () => {
  expect(getLevels('multisports_room', 1, false)).toHaveLength(1);
});

test('the sports complex is compared to its previous level', () => {
  expect(getLevels(SPORTS_COMPLEX_ID, 3, false).map(({ level }) => level)).toEqual([3, 2]);
  expect(getLevels(SPORTS_COMPLEX_ID, 3, true)).toHaveLength(1);
});
