/** Refusal of the athletes who want to join the team. */
import { TEXT } from '../src/i18n/text';
import { closeApp, createGame, findAll, getTexts, goTo, openApp, press } from './helpers/interface';

afterEach(closeApp);

test('a refused athlete leaves the list, without any cost', async () => {
  const game = createGame();
  const [refused, other] = game.recrutableAthletes;
  const { money } = game;
  await openApp(game);
  await goTo('recruit');
  await press(refused.fullName);
  await press(TEXT.data.recruit.refuse);
  expect(game.recrutableAthletes).toEqual([other]);
  expect(game.money).toBe(money);
  expect(getTexts()).not.toContain(refused.fullName);
});

test('an empty team can not refuse the athletes that it needs', async () => {
  const game = createGame();
  game.team = [];
  await openApp(game);
  await goTo('recruit');
  await press(game.recrutableAthletes[0].fullName);
  expect(findAll(TEXT.data.recruit.refuse)).toEqual([]);
});
