/** Buttons entrusting an athlete to a building, settings and groups. */
import { ROUTER, ScreensParams } from '../src/app/router';
import { startAutomation } from '../src/engine/automation';
import { ROOMS } from '../src/engine/data';
import { TEXT } from '../src/i18n/text';
import { closeApp, createGame, getTexts, goTo, openApp, press } from './helpers/interface';

function createAgency() {
  const game = createGame({ year: 9, trimester: 1, money: 1e6 });
  game.unlockedModes.push('agency');
  game.sportsComplex.buyRoom('job_room');
  game.sportsComplex.buyRoom('job_room');
  game.unlockedActivities.push('vacation', 'basic_job', 'best_job');
  return game;
}

afterEach(closeApp);

test('an athlete is entrusted to the agency, then given back', async () => {
  const game = createAgency();
  await openApp(game);
  const [athlete] = game.team;
  const texts = TEXT.data;
  await goTo('schedule', { athlete });
  await press(texts.automation.start.agency);
  expect(athlete.automation).toBe('agency');
  // Two athletes still have their three months to choose
  await goTo('planification');
  expect(getTexts()).toContain(`${texts.navigation.team} (2)`);
  expect(getTexts()).not.toContain(athlete.fullName);
  expect(getTexts()).not.toContain(texts.automation.total);
  await press(`${texts.automation.filters.agency} (1)`);
  expect(getTexts()).toContain(athlete.fullName);
  expect(getTexts()).toContain(texts.automation.total);
  await goTo('schedule', { athlete });
  await expect(press(texts.schedule.change)).rejects.toThrow();
  await press(texts.automation.stop);
  expect(athlete.automation).toBeNull();
});

test('the limit of fatigue is chosen in the menu of the rooms', async () => {
  const game = createAgency();
  await openApp(game);
  await goTo('sports_complex');
  const { automation, accessibility, popup, rooms } = TEXT.data;
  await press(`${automation.settings}, ${rooms.job_room.name}`);
  await press(accessibility.increase.replace('@', automation.max_fatigue));
  await press(popup.validate);
  expect(game.agencyMaxFatigue).toBe(0.6);
});

test('an athlete is sent to the training center in a sport, as long as there is a place', async () => {
  const game = createGame({ year: 9, trimester: 1, money: 1e6 });
  game.sportsComplex.buyRoom('training_center');
  game.unlockedActivities.push('vacation', 'sports_1_training_1');
  const [athlete, other] = game.team;
  game.team.forEach(({ sports }) => { sports[game.firstSport] = { points: 5, learning_rate: 1 }; });
  await openApp(game);
  const { automation, popup, rooms } = TEXT.data;
  await goTo('schedule', { athlete });
  await press(automation.start.center);
  await press(popup.validate);
  expect(athlete.automation).toBe('center');
  expect(athlete.centerSport in athlete.sports).toBe(true);
  await goTo('planification');
  await press(`${automation.filters.center} (1)`);
  expect(getTexts()).toContain(rooms.training_center.name);

  ROOMS.training_center[1].places = 1;
  await goTo('schedule', { athlete: other });
  expect(getTexts()).toContain(automation.full.center);
  ROOMS.training_center[1].places = 5;
});

test('the arrows stay among the athletes of the same group', async () => {
  const game = createAgency();
  const [first, second, third] = game.team;
  startAutomation(game, second, 'agency');
  await openApp(game);
  const { next, previous } = TEXT.data.accessibility;
  const getDisplayed = () => (ROUTER.current.params as ScreensParams['schedule']).athlete;
  await goTo('schedule', { athlete: first });
  await press(next);
  expect(getDisplayed()).toBe(third);
  await press(previous);
  expect(getDisplayed()).toBe(first);
  await press(previous);
  expect(getDisplayed()).toBe(third);
  // The next one is still reachable just after having entrusted an athlete
  await press(TEXT.data.automation.start.agency);
  await press(next);
  expect(getDisplayed()).toBe(first);
  // There is nobody else to manage
  await expect(press(next)).rejects.toThrow();
  // From the agency, only its athletes are displayed, even if one of them is taken back
  await goTo('schedule', { athlete: second });
  await press(next);
  expect(getDisplayed()).toBe(third);
  await press(TEXT.data.automation.stop);
  await press(next);
  expect(getDisplayed()).toBe(second);
  await expect(press(next)).rejects.toThrow();
});
