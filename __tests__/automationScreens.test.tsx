/** Buttons entrusting an athlete to a building, settings and groups. */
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
  expect(getTexts()).toContain(`${texts.rooms.job_room.name} (1)`);
  expect(getTexts()).not.toContain(texts.automation.total);
  await press(`${texts.rooms.job_room.name} (1)`);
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
