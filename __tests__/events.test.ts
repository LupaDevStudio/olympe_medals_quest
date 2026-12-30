/** Dialogs of the story, depending on the progress of the user. */
import { EVENTS, SPORTS_IDS } from '../src/engine/data';
import { updateNotifications } from '../src/engine/events';
import { getAchievementsProgress } from '../src/engine/achievements';
import { createGame } from './helpers/interface';

test.each([[99, false], [100, true]])('with %i medals, the pavilion is too small: %s', (number, isFull) => {
  const game = createGame({
    trimester: 4, unlocked_characters: ['simon', 'narcisse', 'ariane'],
    seen_dialogs: ['olympe_medals_pavilion'],
  });
  for (let index = 0; index < number; index++) {
    game.winMedal(SPORTS_IDS[0], game.team[0].id, 'bronze', 1 + index);
  }
  updateNotifications(game);
  expect(game.notificationsList.includes('simon_bigger_pavilion')).toBe(isFull);
  const { value, target } = getAchievementsProgress(game).medals_100;
  expect(value >= target).toBe(isFull);
});

test.each([[8, 1, true], [8, 3, false], [16, 1, false]])(
  'year %i, trimester %i, the team buys a ferry before its second FIGHT: %s',
  (year, trimester, isBought) => {
    const game = createGame({
      year, trimester, unlocked_characters: ['simon', 'narcisse', 'ariane', 'diana'],
      // The other scenes have already been seen
      seen_dialogs: Object.keys(EVENTS.story).filter(id => id !== 'olympe_ferry'),
    });
    updateNotifications(game);
    expect(game.notificationsList.includes('olympe_ferry')).toBe(isBought);
  });

test('nothing else is planned when the team buys its ferry', () => {
  const { year, trimester } = EVENTS.story.olympe_ferry;
  const others = Object.entries(EVENTS.story).filter(([id, event]) =>
    id !== 'olympe_ferry' && event.year === year && (event.trimester ?? 1) === trimester);
  expect(others).toEqual([]);
});
