/** Warnings displayed before the end of a trimester. */
import { startFight } from '../src/engine/fight';
import { getFightWarnings } from '../src/engine/warnings';
import { TEXT } from '../src/i18n/text';
import { createGame } from './helpers/interface';

test('the salaries are announced before the FIGHT, and paid just after it', () => {
  const game = createGame({ trimester: 3 });
  game.toggleSelection(game.team[0].id, game.firstSport);
  const { totalSalaries } = game;
  const expected = game.getMoneyAfterFight();
  expect(expected).toBe(game.money - game.computeSelectionPrice() - totalSalaries);
  expect(getFightWarnings(game)[0]).toContain(TEXT.formatNumber(totalSalaries));
  startFight(game);
  game.goToNextTrimester(true);
  expect(game.money).toBe(expected);
});

test('the debts are announced too', () => {
  const game = createGame({ trimester: 3 });
  expect(getFightWarnings(game)).toHaveLength(1);
  game.money = game.totalSalaries - 100;
  expect(getFightWarnings(game).join()).toContain(TEXT.formatNumber(-100));
});
