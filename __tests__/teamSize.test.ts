/** Maximal size of the team. */
import { SPORTS_COMPLEX_LEVELS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { range } from '../src/engine/math';
import { createGame } from './helpers/interface';

test('the team never has more than 20 athletes', () => {
  const sizes = Object.values(SPORTS_COMPLEX_LEVELS).map(level => level.max_number_athletes);
  expect(sizes).toEqual([...sizes].sort((first, second) => first - second));
  expect(sizes.at(-1)).toBe(20);
});

test('nobody leaves a bigger team of an old save, but nobody can join it', () => {
  const game = createGame({ money: 1e7, sports_complex: { current_level: 5 } });
  game.team.push(...range(22).map(() => generateAthlete(game)));
  game.objectives = [{ type: 'team_size', target: 28, done: false }] as typeof game.objectives;
  const loaded = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(loaded.team).toHaveLength(25);
  expect(loaded.objectives[0].target).toBe(20);
  expect(loaded.canRecruitAthlete(loaded.recrutableAthletes[0])).toBe(false);
  loaded.team.splice(19);
  expect(loaded.canRecruitAthlete(loaded.recrutableAthletes[0])).toBe(true);
});
