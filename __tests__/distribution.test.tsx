/** Board with the athletes of each sport. */
import { ROUTER } from '../src/app/router';
import { SPORTS_IDS } from '../src/engine/data';
import { applyDialog, isStoryEventPossible, updateNotifications } from '../src/engine/events';
import { isMenuUnlocked } from '../src/engine/tasks';
import { TEXT } from '../src/i18n/text';
import { act } from 'react-test-renderer';
import { USER_DATA } from '../src/engine/userData';
import { GUIDES } from '../src/guides/steps';
import { closeApp, createGame, getTexts, goTo, openApp, press } from './helpers/interface';

const DIALOG = 'narcisse_distribution';

test('the board is introduced with the fifth sport', () => {
  const game = createGame({ unlocked_characters: ['narcisse'] });
  SPORTS_IDS.slice(0, 4).forEach(id => game.unlockSport(id));
  while (game.unlockedSports.length > 4) {
    delete game.sportsUnlockingProgress[game.unlockedSports.at(-1)!];
  }
  expect(isStoryEventPossible(game, DIALOG)).toBe(true);
  updateNotifications(game);
  expect(game.notificationsList).not.toContain(DIALOG);
  game.unlockSport(SPORTS_IDS.find(id => !game.unlockedSports.includes(id))!);
  updateNotifications(game);
  expect(game.notificationsList).toContain(DIALOG);
  expect(isMenuUnlocked(game, 'distribution')).toBe(false);
  applyDialog(game, DIALOG);
  expect(isMenuUnlocked(game, 'distribution')).toBe(true);
});

describe('shortcuts', () => {
  afterEach(closeApp);

  test('a sport shows its athletes, the recruits, or an advice', async () => {
    const game = createGame();
    const [first, second, third] = SPORTS_IDS;
    [first, second, third].forEach(id => game.unlockSport(id));
    const skill = { points: 10, learning_rate: 1 };
    game.team.forEach(athlete => { athlete.sports = { [first]: skill }; });
    game.recrutableAthletes.forEach(athlete => { athlete.sports = { [second]: skill }; });
    await openApp(game);
    const { sports, distribution: texts } = TEXT.data;
    const touch = async (id: string) => {
      await goTo('distribution');
      await press(new RegExp(`^${sports[id].name}, `));
    };
    await touch(first);
    expect(ROUTER.current).toMatchObject({ id: 'team', params: { filters: { sportId: first } } });
    await touch(second);
    expect(ROUTER.current).toMatchObject({ id: 'recruit', params: { sportId: second } });
    await touch(third);
    expect(ROUTER.current.id).toBe('distribution');
    expect(getTexts()).toContain(texts.nobody_text.split('\n')[0]);
  });
});

test('the guide goes from the dialog to the board, by the menu of the team', async () => {
  const game = createGame({ unlocked_characters: ['narcisse'] });
  SPORTS_IDS.slice(0, 5).forEach(id => game.unlockSport(id));
  const [first, second] = game.unlockedSports;
  game.team.forEach(athlete => { athlete.sports = { [second]: { points: 10, learning_rate: 1 } }; });
  game.finishedGuides = ['talk', 'sport', 'sponsors', 'pin'];
  game.pendingTutorials = [];
  applyDialog(game, DIALOG);
  await openApp(game);
  USER_DATA.settings.tutorial = true;
  const expectStep = (messageId: string, target: string, isExplanation: boolean) => {
    let step: ReturnType<typeof GUIDES.getStep> = null;
    act(() => { step = GUIDES.getStep(); });
    expect(step).toMatchObject({
      messageId, targets: [target], characterId: 'narcisse', isExplanation });
  };
  await goTo('game');
  expectStep('distribution_menu', 'menu_team', false);
  await goTo('team');
  expectStep('distribution_tab', 'tab_distribution', false);
  await goTo('distribution');
  expect(first).not.toBe(second);
  expectStep('distribution_covered', 'distribution_covered', true);
  GUIDES.closeExplanation('distribution_covered');
  expectStep('distribution_tile', 'distribution_tile', true);
  GUIDES.closeExplanation('distribution_tile');
  act(() => { GUIDES.getStep(); });
  act(() => { expect(GUIDES.getStep()).toBeNull(); });
  expect(game.finishedGuides).toContain('distribution');
  await closeApp();
});
