/** Activities which are almost useless for the athletes. */
import { ACTIVITIES, SportsActivity, StatsActivity } from '../src/engine/activities';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';
import { MAX_XP, RANKS_TRAININGS } from '../src/engine/constants';
import { getRankLimits } from '../src/engine/skills';
import {
  getActivityProblem, getBetterTraining, getTrainingProblem, getUselessSkills, isRestLost,
} from '../src/engine/activityProblems';
import { getPlanningsWarnings } from '../src/engine/warnings';
import { SPORTS, SPORTS_IDS } from '../src/engine/data';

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
  expect(getUselessSkills(createAthlete(0).athlete, TRAINING, 0))
    .toEqual([{ id: 'strength', problem: 'too_hard', rank: 'H', limitRank: 'F' }]);
  expect(getUselessSkills(createAthlete(RANK_F).athlete, TRAINING, 0)).toEqual([]);
  expect(getUselessSkills(createAthlete(0).athlete, 'vacation', 0)).toEqual([]);
});

test('a training is too easy after its last rank', () => {
  const [, endRankD] = getRankLimits('D', 'D');
  expect(getUselessSkills(createAthlete(endRankD).athlete, 'stats_strength_1', 0))
    .toEqual([{ id: 'strength', problem: 'too_easy', rank: 'C', limitRank: 'D' }]);
  expect(getUselessSkills(createAthlete(endRankD - 0.1).athlete, 'stats_strength_1', 0)).toEqual([]);
});

test('a training is useless once the maximum is reached', () => {
  const ids = ['stats_strength_1', 'stats_strength_4'];
  const maximum = [{ id: 'strength', problem: 'at_maximum', rank: 'S', limitRank: 'S' }];
  const { game, athlete } = createAthlete(MAX_XP);
  ids.forEach(id => expect(getUselessSkills(athlete, id, 0)).toEqual(maximum));
  athlete.currentPlanning = Array(3).fill('stats_strength_4');
  expect(getPlanningsWarnings(game).filter(text => text.includes(athlete.fullName)))
    .toHaveLength(1);
  // The first training of the trimester is still useful, contrary to the next ones
  athlete.stats.strength.points = MAX_XP - 0.1;
  expect([0, 1, 2].map(position => getActivityProblem(game, athlete, ids[1], position)))
    .toEqual([null, 'at_maximum', 'at_maximum']);
});

test('the maximum depends on the age', () => {
  const { athlete } = createAthlete(MAX_XP);
  athlete.age = 45;
  athlete.limitToPotential();
  expect(athlete.stats.strength.points).toBeLessThan(MAX_XP);
  expect(getTrainingProblem(athlete, 'stats_strength_4', 0)?.problem).toBe('at_maximum');
  athlete.stats.strength.points -= 1;
  expect(getTrainingProblem(athlete, 'stats_strength_4', 0)?.problem).not.toBe('at_maximum');
});

test('a training is not too easy if one of its two skills can progress', () => {
  const { athlete } = createAthlete(MAX_XP - 0.1);
  const id = Object.keys(ACTIVITIES).find(name => /^stats_strength_[a-z]+$/.test(name))!;
  const { secondStat, level } = ACTIVITIES[id] as StatsActivity;
  const [minimum] = getRankLimits(...RANKS_TRAININGS[level]);
  athlete.stats[secondStat!].points = minimum;
  expect(getUselessSkills(athlete, id, 0)).toHaveLength(1);
  expect(getTrainingProblem(athlete, id, 0)).toBeNull();
  athlete.stats[secondStat!].points = MAX_XP - 0.1;
  expect(getTrainingProblem(athlete, id, 0)?.problem).toBe('too_easy');
  athlete.stats[secondStat!].points = 0;
  expect(getTrainingProblem(athlete, id, 0)?.problem).toBe('too_hard');
});

test('the previous trainings of the trimester are taken into account', () => {
  const { athlete } = createAthlete(RANK_F - 0.1);
  athlete.currentPlanning = ['stats_strength_1', TRAINING, TRAINING];
  expect(getUselessSkills(athlete, TRAINING, 0)).toHaveLength(1);
  expect(getUselessSkills(athlete, TRAINING, 1)).toEqual([]);
});

test('the reported trainings are exactly the ones without any effect', () => {
  const { athlete } = createAthlete(0);
  athlete.stats.speed.points = MAX_XP - 0.1;
  for (const activity of Object.values(ACTIVITIES)) {
    if (activity instanceof StatsActivity) {
      const gains = activity.getGainStats(athlete, 0);
      const ids = getUselessSkills(athlete, activity.id, 0).map(({ id }) => id);
      ids.forEach(id => expect(gains[id]).toBe(0));
    } else if (activity instanceof SportsActivity && activity.sportId in athlete.sports) {
      const isTooHard = getUselessSkills(athlete, activity.id, 0).length > 0;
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

describe('rest', () => {
  const createTiredAthlete = (fatigue: number, injuryRisk = 0) => {
    const { game, athlete } = createAthlete(0);
    game.unlockedModes = ['fatigue', 'injury'];
    athlete.fatigue = fatigue;
    athlete.injuryRisk = injuryRisk;
    athlete.currentPlanning = Array(3).fill('massage');
    return { game, athlete };
  };

  test('it is useless if the athlete is hardly tired', () => {
    const { game, athlete } = createTiredAthlete(0.1);
    expect(getActivityProblem(game, athlete, 'massage', 0)).toBe('low_fatigue');
    expect(getPlanningsWarnings(game).filter(text => text.includes(athlete.fullName)))
      .toHaveLength(1);
  });

  test('a small part can be lost', () => {
    const { game, athlete } = createTiredAthlete(0.2);
    expect(isRestLost(game, athlete, 'massage', 0)).toBe(true);
    expect(getActivityProblem(game, athlete, 'massage', 0)).toBeNull();
    // The first massage is enough
    expect(getActivityProblem(game, athlete, 'massage', 1)).toBe('low_fatigue');
  });

  test('it is still useful to avoid an injury, or for the absent athletes', () => {
    const { game, athlete } = createTiredAthlete(0, 0.2);
    expect(getActivityProblem(game, athlete, 'massage', 0)).toBeNull();
    athlete.injuryRisk = 0;
    expect(getActivityProblem(game, athlete, 'vacation', 0)).toBe('low_fatigue');
    athlete.makeUnavailable('injury_1', 2);
    expect(getActivityProblem(game, athlete, 'vacation', 0)).toBeNull();
  });
});

describe('better training', () => {
  const createRichAthlete = (points: number) => {
    const { game, athlete } = createAthlete(points);
    game.money = 1000000;
    game.unlockedActivities = ['stats_strength_1', 'stats_strength_2', 'stats_strength_3'];
    athlete.currentPlanning = Array(3).fill('stats_strength_1');
    return { game, athlete };
  };
  const getLevel = (game: Game, id = 'stats_strength_1') =>
    getBetterTraining(game, game.team[0], id, 0)?.level;

  test('it is the available level bringing the best progress', () => {
    const [rankD] = getRankLimits('D', 'D');
    expect(getLevel(createRichAthlete(0).game)).toBeUndefined();
    expect(getLevel(createRichAthlete(RANK_F).game)).toBe(2);
    const { game } = createRichAthlete(rankD);
    expect(getLevel(game)).toBe(3);
    expect(getLevel(game, 'stats_strength_3')).toBeUndefined();
    expect(getLevel(game, 'vacation')).toBeUndefined();
    game.unlockedActivities = ['stats_strength_1'];
    expect(getLevel(game)).toBeUndefined();
  });

  test('it also concerns the sports', () => {
    const { game, athlete } = createRichAthlete(0);
    const [sport] = Object.keys(athlete.sports);
    const { category } = SPORTS[sport];
    athlete.sports[sport].points = RANK_F;
    expect(getLevel(game, `sports_${category}_${sport}_training_1`)).toBeUndefined();
    game.unlockedActivities.push(`sports_${category}_training_2`);
    expect(getLevel(game, `sports_${category}_${sport}_training_1`)).toBe(2);
  });

  test('a team without enough money is not concerned, nor the absent athletes', () => {
    const { game, athlete } = createRichAthlete(RANK_F);
    game.money = 0;
    expect(getLevel(game)).toBeUndefined();
    game.money = 1000000;
    athlete.makeUnavailable('injury_1', 2);
    expect(getLevel(game)).toBeUndefined();
  });

  test('the user is not interrupted before the validation', () => {
    const { game, athlete } = createRichAthlete(RANK_F);
    expect(getPlanningsWarnings(game).filter(text => text.includes(athlete.fullName))).toEqual([]);
  });
});
