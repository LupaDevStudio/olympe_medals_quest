/** Sports displayed on the portraits. */
import { act } from 'react-test-renderer';

import { MAX_PINNED_SPORTS } from '../src/engine/constants';
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { USER_DATA } from '../src/engine/userData';
import { GUIDES } from '../src/guides/steps';
import { TEXT } from '../src/i18n/text';
import { closeApp, createGame, getTexts, goTo, openApp, press } from './helpers/interface';

function createAthlete() {
  const game = createGame();
  const sports = [game.firstSport, ...SPORTS_IDS.filter(id => id !== game.firstSport).slice(0, 4)];
  sports.forEach(id => { game.sportsUnlockingProgress[id] = 1; });
  const [athlete] = game.team;
  athlete.sports = Object.fromEntries(sports.map(
    (id, index) => [id, { points: 40 - 5 * index, learning_rate: 1 }]));
  return { game, athlete, sports };
}

function getStep() {
  let step: ReturnType<typeof GUIDES.getStep> = null;
  act(() => { step = GUIDES.getStep(); });
  return step;
}

test('only the best sport is displayed by default, even when it changes', () => {
  const { game, athlete, sports } = createAthlete();
  expect(athlete.getDisplayedSports(game.unlockedSports)).toEqual([sports[0]]);
  athlete.sports[sports[2]].points = 80;
  expect(athlete.getDisplayedSports(game.unlockedSports)).toEqual([sports[2]]);
});

test('up to four sports are pinned, and saved', () => {
  const { game, athlete, sports } = createAthlete();
  const toggle = (index: number) => athlete.togglePinnedSport(sports[index], game.unlockedSports);
  expect([1, 2, 3].map(toggle)).toEqual([true, true, true]);
  expect(toggle(4)).toBe(false);
  const loaded = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(loaded.team[0].getDisplayedSports(game.unlockedSports)).toEqual(sports.slice(0, 4));
  [0, 1, 2, 3].forEach(toggle);
  expect(athlete.getDisplayedSports(game.unlockedSports)).toEqual([]);
  // The best sport alone is the default choice again
  toggle(0);
  expect(athlete.pinnedSports).toBeNull();
});

test('the sports are pinned from the profile', async () => {
  const { game, athlete, sports } = createAthlete();
  await openApp(game);
  await goTo('athlete', { athlete });
  const { sports: texts, athlete: athleteTexts } = TEXT.data;
  for (const id of sports.slice(1)) {
    await press(new RegExp(`^${texts[id].name}, `));
  }
  expect(athlete.pinnedSports).toHaveLength(MAX_PINNED_SPORTS);
  expect(getTexts()).toContain(athleteTexts.pin_full_title);
  await closeApp();
});

test('the guide shows how to pin a sport, only once', async () => {
  const { game, athlete, sports } = createAthlete();
  game.team.push(createGame().team[0]);
  game.team[1].sports = { [sports[0]]: { points: 10, learning_rate: 1 } };
  await openApp(game);
  USER_DATA.settings.tutorial = true;
  await goTo('athlete', { athlete: game.team[1] });
  // This athlete only practises one sport
  expect(getStep()).toBeNull();
  await goTo('athlete', { athlete });
  expect(getStep()).toMatchObject({ messageId: 'pin_portrait', isExplanation: true });
  GUIDES.closeExplanation('pin_portrait');
  const { name } = TEXT.data.sports[sports[1]];
  expect(getStep()).toMatchObject({
    messageId: 'pin_sport', targets: [`pin_${sports[1]}`], activityName: name,
    isExplanation: false });
  await press(new RegExp(`^${name}, `));
  expect(athlete.pinnedSports).toEqual(sports.slice(0, 2));
  expect(getStep()).toMatchObject({ messageId: 'pin_end', isExplanation: true });
  GUIDES.closeExplanation('pin_end');
  expect(getStep()).toBeNull();
  expect(game.finishedGuides).toContain('pin');
  await closeApp();
});

test('the guide is useless for the users who have already pinned a sport', async () => {
  const { game, athlete, sports } = createAthlete();
  athlete.togglePinnedSport(sports[1], game.unlockedSports);
  await openApp(game);
  USER_DATA.settings.tutorial = true;
  await goTo('athlete', { athlete });
  expect(getStep()).toBeNull();
  await closeApp();
});
