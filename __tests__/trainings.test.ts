/** Trainings which are too hard for the athletes. */
import { ACTIVITIES, SportsActivity, StatsActivity } from '../src/engine/activities';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';
import { getRankLimits } from '../src/engine/skills';
import { getTooHardSkills } from '../src/engine/trainings';
import { getPlanningsWarnings } from '../src/engine/warnings';
import { SPORTS_IDS } from '../src/engine/data';

const [RANK_F] = getRankLimits('F', 'F');
const TRAINING = 'stats_strength_2';

function createAthlete(points: number) {
  const game = new Game({ first_sport: SPORTS_IDS[0] });
  addFirstAthlete(game, SPORTS_IDS[0]);
  const athlete = game.team[0];
  athlete.stats.strength.points = points;
  return { game, athlete };
}

test('a training is too hard below its first rank', () => {
  expect(getTooHardSkills(createAthlete(0).athlete, TRAINING, 0))
    .toEqual([{ id: 'strength', rank: 'H', requiredRank: 'F' }]);
  expect(getTooHardSkills(createAthlete(RANK_F).athlete, TRAINING, 0)).toEqual([]);
  expect(getTooHardSkills(createAthlete(0).athlete, 'vacation', 0)).toEqual([]);
});

test('the previous trainings of the trimester are taken into account', () => {
  const { athlete } = createAthlete(RANK_F - 0.1);
  athlete.currentPlanning = ['stats_strength_1', TRAINING, TRAINING];
  expect(getTooHardSkills(athlete, TRAINING, 0)).toHaveLength(1);
  expect(getTooHardSkills(athlete, TRAINING, 1)).toEqual([]);
});

test('the trainings which are too hard are exactly the ones without any effect', () => {
  const { athlete } = createAthlete(0);
  for (const activity of Object.values(ACTIVITIES)) {
    if (activity instanceof StatsActivity) {
      const gains = activity.getGainStats(athlete, 0);
      const ids = getTooHardSkills(athlete, activity.id, 0).map(({ id }) => id);
      ids.forEach(id => expect(gains[id]).toBe(0));
    } else if (activity instanceof SportsActivity && activity.sportId in athlete.sports) {
      const isTooHard = getTooHardSkills(athlete, activity.id, 0).length > 0;
      expect(isTooHard).toBe(activity.getGainSports(athlete, 0)[activity.sportId] === 0);
    }
  }
});

test('the user is warned once before the validation', () => {
  const { game, athlete } = createAthlete(0);
  athlete.currentPlanning = [TRAINING, TRAINING, TRAINING];
  const warnings = getPlanningsWarnings(game).filter(text => text.includes(athlete.fullName));
  expect(warnings).toHaveLength(1);
  expect(warnings[0]).toContain('F');
});
