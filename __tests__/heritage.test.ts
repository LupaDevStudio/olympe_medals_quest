/** Bonus chosen when a new game begins after an ending. */
import { SUBSIDY_PER_LEVEL } from '../src/engine/constants';
import { Game } from '../src/engine/game';
import type { Heritage } from '../src/engine/types';
import { USER_DATA } from '../src/engine/userData';
import { TEXT } from '../src/i18n/text';

/** Subsidy received at the beginning of the next year. */
function getSubsidy(heritage: string, year: number): number {
  const game = new Game({ heritage, year, trimester: 4 });
  game.goToNextTrimester();
  return game.money;
}

test('the yearly subsidies are doubled, only once the first years are over', () => {
  expect(getSubsidy('', 4)).toBe(SUBSIDY_PER_LEVEL.medium);
  expect(getSubsidy('subsidies', 4)).toBe(2 * SUBSIDY_PER_LEVEL.medium);
  expect(getSubsidy('subsidies', 3)).toBe(0);
  // The previous heritage was given at the beginning of the game
  expect(getSubsidy('money', 4)).toBe(SUBSIDY_PER_LEVEL.medium);
});

test('the coffers are always empty at the beginning', () => {
  const heritages = Object.keys(TEXT.data.save.heritages);
  expect(heritages).toEqual(['subsidies', 'experience', 'network', 'none']);
  for (const heritage of heritages) {
    USER_DATA.load({});
    const id = USER_DATA.startGame('medium', heritage as Heritage);
    expect(USER_DATA.games[id]!.money).toBe(0);
  }
});
