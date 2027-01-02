/** Fatigue of the athletes taking part in several events of the FIGHT. */
import { SPORTS_IDS } from '../src/engine/data';
import { finishEvent, finishFight, getOtherEvents, playRound, startFight } from '../src/engine/fight';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { createGame } from './helpers/interface';

const [FIRST, SECOND, THIRD] = SPORTS_IDS;

/** The first athlete takes part in the first two events, and the other one in the last two. */
function beginFight(): Game {
  const game = createGame({
    year: 8, trimester: 3, unlocked_modes: ['fatigue', 'injury'],
    sports_unlocking_progress: Object.fromEntries([FIRST, SECOND, THIRD].map(id => [id, 1])),
  });
  game.team = [generateAthlete(game), generateAthlete(game)];
  for (const athlete of game.team) {
    [FIRST, SECOND, THIRD].forEach(id => { athlete.sports[id] = { points: 40, learning_rate: 1 }; });
  }
  const [first, second] = game.team.map(({ id }) => id);
  Object.assign(game.selectedAthletesSummer, {
    [FIRST]: [first], [SECOND]: [first, second], [THIRD]: [second] });
  startFight(game);
  return game;
}

test('the fatigue of an event is kept during the next one', () => {
  const game = beginFight();
  const [first, second] = game.team.map(({ id }) => id);
  expect(getOtherEvents(game, FIRST, first)).toEqual({ previous: [], next: [SECOND] });
  game.fightState[FIRST].injured = [];
  for (let index = 0; index < 3; index++) {
    playRound(game, FIRST, { [first]: 'risky' });
  }
  expect(getOtherEvents(game, SECOND, first)).toEqual({ previous: [FIRST], next: [] });
  expect(game.fightState[SECOND].efforts[first]).toBe(2);
  expect(game.fightState[SECOND].injured).toEqual(game.fightState[FIRST].injured);
  // Only for this athlete
  expect(game.fightState[SECOND].efforts[second]).toBe(0);
  expect(game.fightState[THIRD].efforts[first]).toBeUndefined();

  // The next event is an occasion to recover
  playRound(game, SECOND, { [first]: 'careful', [second]: 'balanced' });
  expect(game.fightState[SECOND].efforts[first]).toBe(1);
  finishEvent(game, SECOND);
  expect(game.fightState[THIRD].efforts[second]).toBe(0);
});

test('an injured athlete is still injured during the next event', () => {
  const game = beginFight();
  const [first] = game.team.map(({ id }) => id);
  game.fightState[FIRST].injured.push(first);
  finishEvent(game, FIRST);
  expect(game.fightState[SECOND].injured).toEqual([first]);
  [SECOND, THIRD].forEach(id => finishEvent(game, id));
  finishFight(game);
  expect(game.team[0].isInjured).toBe(true);
});
