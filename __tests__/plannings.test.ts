/** Planning given to the athletes who do not have any. */
import { ACTIVITIES, TribuneActivity } from '../src/engine/activities';
import { TRIMESTER_COMPETITIONS } from '../src/engine/constants';
import { SPORTS, SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';
import { getDefaultPlanning } from '../src/engine/plannings';
import { getRankLimits } from '../src/engine/skills';
import { startResearch } from '../src/engine/sportsMenu';
import { createGame } from './helpers/interface';

const SPORT = SPORTS_IDS.find(id => SPORTS[id].category === 1)!;
const COMPETITION = `competition_national_${SPORT}_1`;
const getPlanning = (level: number) => Array(3).fill(`sports_1_${SPORT}_training_${level}`);

/** Athlete at the beginning of a rank, whose competition is finished. */
function createAthlete(rank: string, money = 1e6) {
  const game = new Game({ first_sport: SPORT });
  addFirstAthlete(game, SPORT);
  game.money = money;
  game.trimester = TRIMESTER_COMPETITIONS % 4 + 1;
  game.unlockedActivities = [1, 2, 3].map(level => `sports_1_training_${level}`);
  const athlete = game.team[0];
  [athlete.sports[SPORT].points] = getRankLimits(rank, rank);
  athlete.currentPlanning = Array(3).fill(COMPETITION);
  return { game, athlete };
}

test.each([['H', 1], ['G', 1], ['F', 2], ['E', 2], ['D', 3], ['B', 3]])(
  'after a competition, an athlete of rank %s follows the trainings of level %i', (rank, level) => {
    const { game, athlete } = createAthlete(rank);
    game.cleanPlannings();
    expect(athlete.currentPlanning).toEqual(getPlanning(level));
  });

test('the trainings are not too expensive for the team', () => {
  const { game, athlete } = createAthlete('F', 1000);
  expect(getDefaultPlanning(game, athlete)).toEqual(getPlanning(1));
});

test('an injured athlete rests', () => {
  const { game, athlete } = createAthlete('F');
  athlete.makeUnavailable('injury_1', 2);
  expect(getDefaultPlanning(game, athlete)).toEqual(Array(3).fill('vacation'));
});

test('the months next to an activity which replaces a competition are suitable too', () => {
  const { game, athlete } = createAthlete('F');
  athlete.changeActivity(1, 'vacation', getDefaultPlanning(game, athlete));
  const [training] = getPlanning(2);
  expect(athlete.currentPlanning).toEqual([training, 'vacation', training]);
});

describe('tribune', () => {
  const SPORT_LEVEL_2 = SPORTS_IDS.find(id => SPORTS[id].category === 2)!;

  test.each([[1, SPORTS_IDS[1], 1 / 12], [2, SPORT_LEVEL_2, 1 / 20]])(
    'the same activity helps the negotiation of a sport of the level %i', (_, sportId, progress) => {
      const game = createGame({ sports_unlocking_progress: { [SPORTS_IDS[0]]: 1 } });
      const tribune = ACTIVITIES.tribune as TribuneActivity;
      expect(tribune.getResearchProgress(game)).toBe(0);
      startResearch(game, sportId);
      expect(tribune.getResearchProgress(game)).toBeCloseTo(progress);
    });

  test('the two levels of the old saves are replaced', () => {
    const athlete = createGame().team[0].export();
    const game = createGame({
      team: [{
        ...athlete, current_planning: Array(3).fill('tribune_2'),
        saved_planning: Array(3).fill('tribune_1'),
      }],
      unlocked_activities: ['interview', 'tribune_1', 'tribune_2'],
    });
    expect(game.unlockedActivities).toEqual(['interview', 'tribune']);
    expect(game.team[0].currentPlanning).toEqual(Array(3).fill('tribune'));
    expect(game.team[0].previousPlanning).toEqual(Array(3).fill('tribune'));
  });
});

describe('usual planning', () => {
  const USUAL = [`sports_1_${SPORT}_training_1`, 'vacation', 'basic_job'];

  /** Athlete of rank D, whose usual planning is not the one chosen by the game. */
  function createUsualAthlete() {
    const { game, athlete } = createAthlete('D');
    game.unlockedActivities.push('vacation', 'basic_job', 'competition_national_1');
    athlete.currentPlanning = [...USUAL];
    return { game, athlete };
  }

  test('the athlete goes back to it after a competition, even in a loaded save', () => {
    const { game, athlete } = createUsualAthlete();
    athlete.changeActivity(0, COMPETITION);
    expect(athlete.currentPlanning).toEqual(Array(3).fill(COMPETITION));
    // Another competition does not replace it
    athlete.changeActivity(0, COMPETITION);
    const loadedGame = new Game(JSON.parse(JSON.stringify(game.export())));
    for (const currentGame of [game, loadedGame]) {
      currentGame.cleanPlannings();
      expect(currentGame.team[0].currentPlanning).toEqual(USUAL);
    }
  });

  test('the last planning is the usual one', () => {
    const { game, athlete } = createUsualAthlete();
    athlete.changeActivity(0, COMPETITION);
    game.cleanPlannings();
    athlete.changeActivity(1, 'basic_job');
    const planning = [USUAL[0], 'basic_job', 'basic_job'];
    athlete.changeActivity(0, COMPETITION);
    game.cleanPlannings();
    expect(athlete.currentPlanning).toEqual(planning);
  });

  test('the athlete goes back to it once healed, even after a competition', () => {
    for (const hasCompetition of [false, true]) {
      const { game, athlete } = createUsualAthlete();
      if (hasCompetition) {
        athlete.changeActivity(0, COMPETITION);
      }
      athlete.makeUnavailable('illness_flu', 2);
      athlete.changeActivity(0, 'convalescence_1');
      athlete.heal();
      game.cleanPlannings();
      expect(athlete.currentPlanning).toEqual(USUAL);
    }
  });

  test('an impossible planning is not given back', () => {
    const { game, athlete } = createUsualAthlete();
    game.unlockedActivities = game.unlockedActivities.filter(id => id !== 'basic_job');
    athlete.changeActivity(0, COMPETITION);
    game.cleanPlannings();
    expect(athlete.currentPlanning).toEqual(getDefaultPlanning(game, athlete));
  });

  test('the planning saved in the version 1.1.2 is kept', () => {
    const { game, athlete } = createUsualAthlete();
    const data = { ...athlete.export(), saved_planning: USUAL, previous_planning: [] };
    const [loaded] = new Game({ ...game.export(), team: [data] }).team;
    expect(loaded.previousPlanning).toEqual(USUAL);
    expect('saved_planning' in loaded.export()).toBe(false);
  });
});
