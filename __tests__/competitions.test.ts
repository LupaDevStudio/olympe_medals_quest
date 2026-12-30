/** Competitions of each level of sport. */
import { ACTIVITIES, CompetitionActivity } from '../src/engine/activities';
import { REWARD_COMPETITION } from '../src/engine/constants';
import { SPORTS, SPORTS_IDS } from '../src/engine/data';
import { finishDialog } from '../src/engine/phases';
import type { CompetitionType, SportCategory } from '../src/engine/types';
import { createGame } from './helpers/interface';

const TYPES: CompetitionType[] = ['national', 'continental', 'world'];

test.each([1, 2, 3] as SportCategory[])(
  'the sports of the level %i have three competitions, harder and harder', category => {
    const game = createGame({ year: 9, trimester: 1 });
    const sportId = SPORTS_IDS.find(id => SPORTS[id].category === category)!;
    const competitions = TYPES.map(
      type => ACTIVITIES[`competition_${type}_${sportId}_${category}`] as CompetitionActivity);
    const isGrowing = (values: number[]) =>
      values.slice(1).every((value, index) => value > values[index]);
    expect(isGrowing(competitions.map(({ price }) => price))).toBe(true);
    expect(isGrowing(TYPES.map(type => REWARD_COMPETITION[type][category]![1]))).toBe(true);
    expect(isGrowing(competitions.map(
      activity => activity.getRivalsLevels(game)[1]))).toBe(true);
  });

test('all the competitions are available, even in the old saves', () => {
  const game = createGame();
  expect(game.unlockedActivities).not.toContain('competition_national_2');
  finishDialog(game, 'hector_competitions');
  expect(game.unlockedActivities.filter(id => id.startsWith('competition_'))).toHaveLength(9);
  expect(createGame({ unlocked_activities: ['competition_continental_2'] }).unlockedActivities)
    .toContain('competition_national_2');
});
