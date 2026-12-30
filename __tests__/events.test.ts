/** Dialogs of the story, depending on the progress of the user. */
import { SPORTS_IDS } from '../src/engine/data';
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
