/** Registrations to the yearly competitions. */
import { ROUTER } from '../src/app/router';
import { SESSION } from '../src/app/session';
import type { Athlete } from '../src/engine/athlete';
import type { Game } from '../src/engine/game';
import {
  cancelRegistration, canRegister, getRegisteredAthletes, getRegistration, getSeasonCompetitions,
  isSeasonOpen, register, registerBestAthletes,
} from '../src/engine/season';
import { TEXT } from '../src/i18n/text';
import { closeApp, createGame, getTexts, goTo, openApp, press } from './helpers/interface';

const setLevel = (athlete: Athlete, sportId: string, points: number) => {
  athlete.sports[sportId] = { points, learning_rate: 1 };
  Object.values(athlete.stats).forEach(skill => { skill.points = points; });
};

function createSeason(): { game: Game; sportId: string } {
  const game = createGame({ year: 7, trimester: 3 });
  // Otherwise, the user has to choose another sport first
  game.unlockedModes = game.unlockedModes.filter(id => id !== 'unlock_sports');
  game.unlockedActivities.push(
    'vacation', 'basic_job', 'competition_national_1', 'competition_continental_1',
    'competition_world_1');
  game.team.forEach(athlete => setLevel(athlete, game.firstSport, 10));
  return { game, sportId: game.firstSport };
}

test('the registrations are only open in summer, except for the FIGHT', () => {
  const { game } = createSeason();
  expect(isSeasonOpen(game)).toBe(true);
  game.year = 8;
  expect(isSeasonOpen(game)).toBe(false);
  game.year = 7;
  game.trimester = 2;
  expect(isSeasonOpen(game)).toBe(false);
});

test('one athlete per competition, who then finds the previous planning again', () => {
  const { game, sportId } = createSeason();
  const [first, second] = game.team;
  const [national, continental] = getSeasonCompetitions(game, sportId);
  first.currentPlanning = ['basic_job', 'vacation', 'basic_job'];
  register(first, national);
  expect(getRegistration(first)).toBe(national);
  expect(canRegister(game, second, national)).toBe(false);
  expect(canRegister(game, second, continental)).toBe(true);
  cancelRegistration(game, first);
  expect(first.currentPlanning).toEqual(['basic_job', 'vacation', 'basic_job']);
  // The registrations are paid with the money of the team
  game.money = continental.price - 1;
  expect(canRegister(game, second, continental)).toBe(false);
});

test('the best athletes are registered in the most profitable competitions', () => {
  const { game, sportId } = createSeason();
  registerBestAthletes(game);
  expect(getRegisteredAthletes(game)).toEqual([]);
  setLevel(game.team[1], sportId, 90);
  registerBestAthletes(game);
  expect(getRegisteredAthletes(game)).toEqual([game.team[1]]);
  expect(getRegistration(game.team[1])!.type).toBe('world');
});

describe('screen', () => {
  afterEach(closeApp);

  test('the registrations come before the plannings of the other athletes', async () => {
    const { game } = createSeason();
    await openApp(game);
    const texts = TEXT.data;
    await press(texts.game.season_inscriptions);
    expect(ROUTER.current.id).toBe('season_inscriptions');
    await press(new RegExp(`^${texts.competition_inscriptions.select}`));
    expect(getRegisteredAthletes(SESSION.game)).toHaveLength(1);
    await press(texts.season_inscriptions.plan);
    expect(ROUTER.current.id).toBe('planification');
    expect(getTexts()).toContain(`${texts.planification.group_competitions} (1)`);
  });

  test('the competitions are not in the other activities anymore', async () => {
    const { game } = createSeason();
    await openApp(game);
    await goTo('schedule', { athlete: game.team[0] });
    await press(TEXT.data.schedule.change);
    expect(getTexts()).not.toContain(TEXT.data.activity_categories.competition.name);
  });
});
