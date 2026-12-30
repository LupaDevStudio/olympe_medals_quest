/** Activities selected first in the popup. */
import { ACTIVITIES } from '../src/engine/activities';
import { SPORTS, SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { addFirstAthlete, generateAthlete } from '../src/engine/generation';
import { getRankLimits } from '../src/engine/skills';
import { suggestActivity } from '../src/engine/suggestions';

const SPORT = SPORTS_IDS.find(id => SPORTS[id].category === 1)!;
const BREAKS = ['vacation', 'massage', 'therapeutic_massage'];

function createAthlete(money = 50000) {
  const game = new Game({ first_sport: SPORT });
  addFirstAthlete(game, SPORT);
  game.money = money;
  return { game, athlete: game.team[0] };
}

test('a tired athlete gets a massage if the team can pay it', () => {
  const { game, athlete } = createAthlete();
  athlete.fatigue = 0.5;
  athlete.injuryRisk = 0.2;
  expect(suggestActivity(game, athlete, BREAKS, 0)).toBe('massage');
  // The best massage is only worth its price for a rich team
  game.money = 1e5;
  expect(suggestActivity(game, athlete, BREAKS, 0)).toBe('massage');
  game.money = 1e6;
  expect(suggestActivity(game, athlete, BREAKS, 0)).toBe('therapeutic_massage');
  game.money = 0;
  expect(suggestActivity(game, athlete, BREAKS, 0)).toBe('vacation');
});

test('the free holidays are enough for an athlete who is almost rested', () => {
  const { game, athlete } = createAthlete();
  athlete.fatigue = 0.05;
  athlete.injuryRisk = 0;
  expect(suggestActivity(game, athlete, BREAKS, 0)).toBe('vacation');
});

test('the treatment depends on the length of the absence', () => {
  const { game, athlete } = createAthlete();
  const ids = ['vacation', 'reeducation_1', 'reeducation_2'];
  for (const [time, id] of [[1, 'vacation'], [2, 'reeducation_1'], [4, 'reeducation_2']] as const) {
    athlete.makeUnavailable('injury_1', time);
    expect(suggestActivity(game, athlete, ids, 0)).toBe(id);
  }
});

test('the best paid job is chosen', () => {
  const { game, athlete } = createAthlete();
  expect(suggestActivity(game, athlete, ['basic_job', 'best_job', 'strength_job'], 0)).toBe('best_job');
  expect(suggestActivity(game, athlete, ['basic_job', 'strength_job'], 0)).toBe('strength_job');
});

test('the best useful training of the main sport is chosen', () => {
  const { game, athlete } = createAthlete();
  [athlete.sports[SPORT].points] = getRankLimits('F', 'F');
  const ids = [1, 2, 3].map(level => `sports_1_${SPORT}_training_${level}`);
  expect(suggestActivity(game, athlete, ids, 0)).toBe(ids[1]);
  game.money = 0;
  expect(suggestActivity(game, athlete, ids, 0)).toBe(ids[0]);
});

test('the weakest skill of the main sport is trained first', () => {
  const { game, athlete } = createAthlete();
  const [stat] = SPORTS[SPORT].stats;
  const ids = ['strength', 'speed', 'technique', 'precision', 'charm'].map(id => `stats_${id}_1`);
  expect(suggestActivity(game, athlete, ids, 0)).toBe(`stats_${stat}_1`);
});

test('the press is used for the reputation, then for the money', () => {
  const { game, athlete } = createAthlete();
  const ids = ['interview', 'sponsor', 'tribune'];
  athlete.reputation = 0;
  expect(suggestActivity(game, athlete, ids, 0)).toBe('interview');
  athlete.reputation = 1e9;
  expect(suggestActivity(game, athlete, ids, 0)).toBe('sponsor');
});

test('the most profitable competition is chosen', () => {
  const { game, athlete } = createAthlete();
  const ids = ['national', 'continental', 'world'].map(type => `competition_${type}_${SPORT}_1`);
  athlete.sports[SPORT].points = 0;
  Object.values(athlete.stats).forEach(skill => { skill.points = 0; });
  expect(suggestActivity(game, athlete, ids, 0)).toBe(ids[0]);
  athlete.sports[SPORT].points = 90;
  Object.values(athlete.stats).forEach(skill => { skill.points = 90; });
  expect(suggestActivity(game, athlete, ids, 0)).toBe(ids[2]);
});

test('a new recruit follows suitable trainings', () => {
  const { game } = createAthlete(1e6);
  game.unlockedActivities = ['sports_1_training_1', 'sports_1_training_2'];
  const athlete = generateAthlete(game, { mainSport: SPORT, secondSport: null });
  [athlete.sports[SPORT].points] = getRankLimits('E', 'E');
  game.recruitAthlete(athlete);
  expect(athlete.currentPlanning).toEqual(Array(3).fill(`sports_1_${SPORT}_training_2`));
});

test('the sponsors pay more than the best jobs to the famous athletes only', () => {
  const { athlete } = createAthlete();
  athlete.trait = '';
  const getSponsorGain = (reputation: number) => {
    athlete.reputation = reputation;
    return ACTIVITIES.sponsor.getGain(athlete, 0);
  };
  const jobGain = 3 * ACTIVITIES.best_job.getGain(athlete, 0);
  expect(getSponsorGain(440)).toBe(39600);
  expect(getSponsorGain(200)).toBeLessThan(jobGain);
  expect(getSponsorGain(300)).toBeGreaterThan(jobGain);
});
