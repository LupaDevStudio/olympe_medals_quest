/** Sports displayed on the portraits. */
import { MAX_PINNED_SPORTS } from '../src/engine/constants';
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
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
