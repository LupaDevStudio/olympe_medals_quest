/** Athletes entrusted to the job agency. */
import { ACTIVITIES } from '../src/engine/activities';
import { getAgencyPlanning } from '../src/engine/agency';
import type { Athlete } from '../src/engine/athlete';
import {
  getAutomationBalance, getTotalBalance, isPlanningAutomatic, startAutomation, stopAutomation,
  updateAutomaticPlannings,
} from '../src/engine/automation';
import { Game } from '../src/engine/game';
import { range, sum } from '../src/engine/math';
import { launchNewPhase } from '../src/engine/phases';
import { getSeasonCompetitions, register } from '../src/engine/season';
import { createGame } from './helpers/interface';

const RESTS = ['vacation', 'massage', 'cryotherapy_1', 'cryotherapy_2'];
const TREATMENTS = ['convalescence_1', 'convalescence_2', 'reeducation_1', 'reeducation_2'];

function createTeam(activities: string[] = []): { game: Game; athlete: Athlete } {
  const game = createGame({ year: 9, trimester: 1, money: 1e6 });
  game.unlockedModes.push('agency');
  game.sportsComplex.buyRoom('job_room');
  game.unlockedActivities = ['vacation', 'basic_job', 'best_job', ...activities];
  const [athlete] = game.team;
  athlete.trait = '';
  athlete.reputation = 0;
  athlete.salary = 1000;
  return { game, athlete };
}

test('the athletes work, then rest before being exhausted', () => {
  const { game, athlete } = createTeam(RESTS);
  startAutomation(game, athlete, 'agency');
  expect(athlete.currentPlanning).toEqual(Array(3).fill('best_job'));
  const activities = range(40).flatMap(() => {
    updateAutomaticPlannings(game, [athlete]);
    const planning = [...athlete.currentPlanning];
    athlete.getEffectivePlanning().forEach(activity => activity.apply(athlete, game));
    expect(athlete.fatigue).toBeLessThanOrEqual(game.agencyMaxFatigue);
    return planning;
  });
  const numberJobs = activities.filter(id => id === 'best_job').length;
  expect(numberJobs / activities.length).toBeGreaterThan(0.85);
  expect(numberJobs).toBeLessThan(activities.length);
});

test('the limit of fatigue is chosen by the user', () => {
  const { game, athlete } = createTeam(['massage']);
  athlete.fatigue = 0.05;
  game.agencyMaxFatigue = 0.1;
  expect(getAgencyPlanning(game, athlete, 1e6)).not.toEqual(Array(3).fill('best_job'));
  game.agencyMaxFatigue = 1;
  expect(getAgencyPlanning(game, athlete, 1e6)).toEqual(Array(3).fill('best_job'));
});

test('the famous athletes prefer the sponsors', () => {
  const { game, athlete } = createTeam([...RESTS, 'sponsor']);
  expect(getAgencyPlanning(game, athlete, 1e6)).toEqual(Array(3).fill('best_job'));
  athlete.reputation = 900;
  expect(getAgencyPlanning(game, athlete, 1e6)).toEqual(Array(3).fill('sponsor'));
});

describe('care', () => {
  test('a long illness is treated when the work is worth it', () => {
    const { game, athlete } = createTeam([...RESTS, ...TREATMENTS]);
    game.hurtAthlete(athlete, 'illness', 4);
    expect(getAgencyPlanning(game, athlete, 1e6)).toEqual(Array(3).fill('convalescence_2'));
    // A free rest is enough when the athlete is about to be cured
    athlete.health.time_absent = 1;
    expect(getAgencyPlanning(game, athlete, 1e6)).not.toContain('convalescence_2');
  });

  test('the treatments never cause any debt', () => {
    const { game, athlete } = createTeam([...RESTS, ...TREATMENTS]);
    game.hurtAthlete(athlete, 'injury', 4);
    expect(getAgencyPlanning(game, athlete, 1e6)).toEqual(Array(3).fill('reeducation_2'));
    const price = sum(getAgencyPlanning(game, athlete, 0).map(id => ACTIVITIES[id].price));
    expect(price).toBe(0);
  });
});

test('the usual planning is given back to the user', () => {
  const { game, athlete } = createTeam(RESTS);
  const planning = ['vacation', 'basic_job', 'vacation'];
  athlete.currentPlanning = [...planning];
  startAutomation(game, athlete, 'agency');
  game.hurtAthlete(athlete, 'illness', 1);
  launchNewPhase(game);
  expect(athlete.isHurt).toBe(false);
  expect(isPlanningAutomatic(athlete)).toBe(true);
  stopAutomation(game, athlete);
  expect(athlete.currentPlanning).toEqual(planning);
});

test('a competition interrupts the work of the agency during one trimester', () => {
  const { game, athlete } = createTeam([...RESTS, 'competition_national_1']);
  game.trimester = 3;
  athlete.sports[game.firstSport] ??= { points: 50, learning_rate: 1 };
  startAutomation(game, athlete, 'agency');
  register(athlete, getSeasonCompetitions(game, game.firstSport)[0]);
  updateAutomaticPlannings(game);
  expect(isPlanningAutomatic(athlete)).toBe(false);
  athlete.injuryRisk = 0;
  game.goToNextTrimester();
  expect(isPlanningAutomatic(athlete)).toBe(true);
});

test('the balance of the last trimesters is saved', () => {
  const { game, athlete } = createTeam(RESTS);
  startAutomation(game, athlete, 'agency');
  const balance = getAutomationBalance(game, 'agency');
  expect(getTotalBalance(balance)).toBe(athlete.getTrimesterMoney());
  expect(balance.salaries).toBe(athlete.salary);
  range(5).forEach(() => {
    game.year = 9;
    game.goToNextTrimester();
  });
  const loaded = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(loaded.automationBalances.agency).toHaveLength(4);
  expect(loaded.automationBalances.agency![0]).toEqual(game.automationBalances.agency![0]);
  expect(loaded.getAthlete(athlete.id)!.automation).toBe('agency');
});
