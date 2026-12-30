/** Levels of the rooms described in the menu of the sports complex. */
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { getRoomLevels, SPORTS_COMPLEX_ID } from '../src/engine/rooms';
import { SportsComplex } from '../src/engine/sportsComplex';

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

test.each([1, 2, 3, 4])(
  'the level %i of the Hall of Champions gives access to the trainings until this level',
  level => {
    const game = new Game({
      last_time_played: 'x',
      sports_complex: {
        current_level: 5, rooms_bought: { sports_3_room: { id: 'sports_3_room', current_level: level } },
      },
      // A save of the previous version, whose levels unlocked other trainings
      unlocked_activities: ['sports_3_training_1', 'sports_3_training_2'],
    });
    const trainings = game.unlockedActivities.filter(id => id.startsWith('sports_3_training')).sort();
    expect(trainings).toEqual(
      [1, 2, 3, 4].slice(0, level).map(training => `sports_3_training_${training}`));
  });

test('the trainings already planned remain possible', () => {
  const athlete = generateAthlete(new Game({ last_time_played: 'x' }));
  athlete.currentPlanning = [2, 1, 3].map(level => `sports_3_boxing_training_${level}`);
  const { team } = new Game({
    last_time_played: 'x', team: [athlete.export()],
    sports_complex: {
      current_level: 5, rooms_bought: { sports_3_room: { id: 'sports_3_room', current_level: 1 } } },
    unlocked_activities: ['sports_3_training_1', 'sports_3_training_2'],
  });
  expect(team[0].currentPlanning).toEqual(Array(3).fill('sports_3_boxing_training_1'));
});

test('the four levels of the Hall of Champions are bought one after the other', () => {
  const complex = new SportsComplex({ current_level: 5 });
  for (const level of [1, 2, 3, 4]) {
    expect(complex.roomsUnlocked.sports_3_room.level).toBe(level);
    complex.buyRoom('sports_3_room');
  }
  expect(complex.roomsUnlocked.sports_3_room).toBeUndefined();
});
