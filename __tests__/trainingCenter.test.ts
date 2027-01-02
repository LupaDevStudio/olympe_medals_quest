/** Athletes trained automatically. */
import { ACTIVITIES } from '../src/engine/activities';
import type { Athlete } from '../src/engine/athlete';
import {
  isPlanningAutomatic, startAutomation, updateAutomaticPlannings,
} from '../src/engine/automation';
import { MAX_XP, STATS } from '../src/engine/constants';
import { SPORTS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { range, sum } from '../src/engine/math';
import { getSeasonSports } from '../src/engine/season';
import {
  getAthletesWithoutTraining, getCenterPlaces, getCenterSports,
} from '../src/engine/trainingCenter';
import { getPlanningsWarnings } from '../src/engine/warnings';
import { createGame } from './helpers/interface';

const LEVELS = [1, 2, 3, 4];

function createCenter(points: number, levels = LEVELS): { game: Game; sportId: string } {
  const game = createGame({ year: 9, trimester: 1, money: 1e7 });
  game.sportsComplex.buyRoom('training_center');
  game.unlockedActivities = [
    'vacation', 'massage', 'cryotherapy_2', 'convalescence_1', 'convalescence_2', 'basic_job',
    ...levels.flatMap(level => [
      `sports_1_training_${level}`, ...STATS.map(stat => `stats_${stat}_${level}`)])];
  for (const athlete of game.team) {
    athlete.trait = '';
    athlete.age = 20;
    athlete.sports = { [game.firstSport]: { points, learning_rate: 1 } };
    Object.values(athlete.stats).forEach(skill => { skill.points = points; });
  }
  return { game, sportId: game.firstSport };
}

const getPrice = (athletes: Athlete[], position: number) =>
  sum(athletes.map(athlete => ACTIVITIES[athlete.currentPlanning[position]].price));

test('the economy is cheaper, and the performance is faster', () => {
  const plan = (mode: Game['centerMode']) => {
    const { game, sportId } = createCenter(35);
    const [athlete] = game.team;
    game.centerMode = mode;
    startAutomation(game, athlete, 'center', sportId);
    const price = athlete.getTrimesterPriceActivities();
    athlete.getEffectivePlanning().forEach(activity => activity.apply(athlete, game));
    return { price, performance: athlete.computePerformance(sportId, false) };
  };
  const economy = plan('economy');
  const performance = plan('performance');
  expect(economy.price).toBeLessThan(performance.price);
  expect(economy.performance).toBeLessThan(performance.performance);
});

test('only the sport and its skills are trained, until the end', () => {
  const { game, sportId } = createCenter(60);
  const [athlete] = game.team;
  game.team = [athlete];
  game.unlockedModes = game.unlockedModes.filter(id => id !== 'injury' && id !== 'illness');
  game.centerMode = 'performance';
  startAutomation(game, athlete, 'center', sportId);
  const others = STATS.filter(stat => !(SPORTS[sportId].stats as string[]).includes(stat));
  const trimesters = range(100).findIndex(() => {
    athlete.age = 20;
    game.year = 9;
    game.goToNextTrimester();
    expect(athlete.fatigue).toBeLessThan(0.5);
    return athlete.automation === null;
  });
  expect(trimesters).toBeGreaterThan(5);
  expect(athlete.sports[sportId].points).toBeCloseTo(MAX_XP, 1);
  expect(SPORTS[sportId].stats.every(stat => athlete.stats[stat].points > MAX_XP - 0.1)).toBe(true);
  expect(others.every(stat => athlete.stats[stat].points === 60)).toBe(true);
  expect(game.trimesterReport.map(({ code }) => code)).toContain('training_finished');
});

test('an athlete leaves when the rooms are not good enough, even with an indirect progress', () => {
  // The first level is useless after the rank D
  const { game, sportId } = createCenter(45, [1]);
  const [athlete] = game.team;
  startAutomation(game, athlete, 'center', sportId);
  expect(ACTIVITIES[athlete.currentPlanning[0]].price).toBe(0);
  SPORTS[sportId].stats.forEach(stat => { athlete.stats[stat].points = 55; });
  athlete.sports[sportId].points = 55;
  expect(getCenterSports(game, athlete)).toEqual([]);
  game.cleanPlannings();
  expect(athlete.automation).toBeNull();
});

describe('budget', () => {
  test('it is shared, and never exceeded', () => {
    const { game, sportId } = createCenter(35);
    game.centerMode = 'performance';
    game.centerBudget = 10000;
    game.team.forEach(athlete => startAutomation(game, athlete, 'center', sportId));
    range(3).forEach(position => {
      const price = getPrice(game.team, position);
      expect(price).toBeLessThanOrEqual(10000);
      expect(price).toBeGreaterThan(0);
    });
    game.centerBudget = 0;
    updateAutomaticPlannings(game);
    expect(range(3).map(position => getPrice(game.team, position))).toEqual([0, 0, 0]);
  });

  test('the user is told when nobody can be trained', () => {
    const { game, sportId } = createCenter(80);
    game.team.forEach(athlete => startAutomation(game, athlete, 'center', sportId));
    expect(getAthletesWithoutTraining(game)).toEqual([]);
    game.centerBudget = 1000;
    updateAutomaticPlannings(game);
    expect(getAthletesWithoutTraining(game)).toHaveLength(3);
    expect(getPlanningsWarnings(game).join()).toContain('3');
  });

  test('the center never causes any debt', () => {
    const { game, sportId } = createCenter(80);
    game.centerMode = 'performance';
    game.money = game.totalSalaries + 20000;
    game.team.forEach(athlete => startAutomation(game, athlete, 'center', sportId));
    expect(game.money + game.getTrimesterTotalMoney()).toBeGreaterThanOrEqual(0);
  });
});

test('the ill athletes are treated in the center', () => {
  const { game, sportId } = createCenter(35);
  const [athlete] = game.team;
  startAutomation(game, athlete, 'center', sportId);
  game.hurtAthlete(athlete, 'illness', 4);
  updateAutomaticPlannings(game);
  expect(athlete.currentPlanning[0]).toBe('convalescence_1');
  game.centerMode = 'performance';
  updateAutomaticPlannings(game);
  expect(athlete.currentPlanning[0]).toBe('convalescence_2');
  // They stay in the center once healed
  game.cleanPlannings();
  game.goToNextTrimester();
  expect(athlete.isHurt).toBe(false);
  expect(isPlanningAutomatic(athlete)).toBe(true);
});

test('nobody comes back for the competitions, and the places are saved', () => {
  const { game, sportId } = createCenter(35);
  game.unlockedActivities.push('competition_national_1');
  expect(getSeasonSports(game)).toEqual([sportId]);
  game.team.forEach(athlete => startAutomation(game, athlete, 'center', sportId));
  expect(getSeasonSports(game)).toEqual([]);
  const loaded = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(loaded.team.map(({ centerSport }) => centerSport)).toEqual(Array(3).fill(sportId));
  expect(getCenterPlaces(loaded)).toBe(5);
});
