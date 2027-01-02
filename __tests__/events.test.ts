/** Dialogs of the story, depending on the progress of the user. */
import { getAchievementsProgress } from '../src/engine/achievements';
import { ACTIVITIES } from '../src/engine/activities';
import { DILEMMAS, EVENTS, SPORTS, SPORTS_IDS } from '../src/engine/data';
import { isDilemmaPossible } from '../src/engine/dilemmas';
import {
  addImmediateNotifications, applyDialog, getKnownTutorials, updateNotifications,
} from '../src/engine/events';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { finishDialog } from '../src/engine/phases';
import { isTeamAtFight } from '../src/engine/tasks';
import { TEXT } from '../src/i18n/text';
import { getDialogFrames } from '../src/screens/dialog/frames';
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

describe('official sports', () => {
  // The two sports of the second level which make the dance, and another one
  const [FIRST, SECOND] = SPORTS.dance.requirements;
  const OTHER = SPORTS.boxing.requirements[0];
  const getGame = (sports: string[], data = {}) => createGame({
    year: 12, trimester: 4, unlocked_characters: ['simon', 'narcisse'],
    sports_unlocking_progress: Object.fromEntries(
      [...SPORTS_IDS.slice(0, 10), ...sports].map(id => [id, 1])),
    seen_dialogs: Object.keys(EVENTS.story).filter(id => id !== 'olympe_official_sports'), ...data,
  });

  test.each([[[FIRST], false], [[FIRST, OTHER], false], [[FIRST, SECOND], true]])(
    'they are introduced with the sports %j: %s', (sports, isIntroduced) => {
      const game = getGame(sports);
      expect(game.isRoomIntroduced('sports_3_room')).toBe(false);
      updateNotifications(game);
      expect(game.notificationsList.includes('olympe_official_sports')).toBe(isIntroduced);
    });

  test('the dialog names the sports, and gives access to the Hall of Champions', () => {
    const game = getGame([FIRST, SECOND]);
    const text = getDialogFrames(game, 'olympe_official_sports', '').map(frame => frame.text).join();
    for (const id of [FIRST, SECOND]) {
      expect(text).toContain(TEXT.data.sports[id].the_name);
    }
    expect(text).not.toContain('[');
    finishDialog(game, 'olympe_official_sports');
    expect(game.isRoomIntroduced('sports_3_room')).toBe(true);
  });

  test('the room remains accessible in the old saves', () => {
    const game = getGame([FIRST, SECOND], {
      seen_dialogs: ['olympe_medal_2_gold'], notifications_list: [] });
    expect(game.isRoomIntroduced('sports_3_room')).toBe(true);
    updateNotifications(game);
    expect(game.notificationsList).not.toContain('olympe_official_sports');
    expect(getGame([], { notifications_list: ['olympe_medal_2_gold'] }).notificationsList)
      .toEqual(['olympe_medal_2']);
  });
});

const SHADY_ACTIVITIES = ['secret_bribe', 'secret_files', 'secret_pizzas'];
const HONEST_IDS = ['secret_letter', 'secret_praise', 'secret_feast'];

/** Game whose story is ready for the ending of Ariane. */
function createHonestGame(): Game {
  return createGame({
    year: 24, trimester: 4, money: 1e6, last_time_played: 'x',
    unlocked_characters: ['simon', 'narcisse', 'ariane', 'midas'],
    seen_dialogs: Object.keys(EVENTS.story).filter(id => ![
      'ariane_secret_room_built', 'ariane_secret_room', 'ariane_secret_room_after_ending',
      'narcisse_honest_secret_room', 'narcisse_first_bribe'].includes(id)),
    dialogs_dates: { narcisse_lobbying: 50 },
    sports_complex: { current_level: 3 },
  });
}

test('the room of Narcisse built after the ending of Ariane is honest', () => {
  const game = createHonestGame();
  finishDialog(game, 'ariane_ending');
  expect(game.notificationsList).toEqual([]);
  // Nobody asks for a shady room anymore
  updateNotifications(game);
  expect(game.notificationsList).not.toContain('ariane_secret_room');

  game.buyRoom('secret_affairs_room');
  expect(addImmediateNotifications(game)).toEqual(['ariane_secret_room_after_ending']);
  finishDialog(game, 'ariane_secret_room_after_ending');
  game.buyRoom('secret_affairs_room');
  game.buyRoom('secret_affairs_room');
  expect(addImmediateNotifications(game)).toEqual([]);
  expect(game.unlockedActivities).toEqual(expect.arrayContaining(HONEST_IDS));
  expect(game.unlockedActivities.filter(id => SHADY_ACTIVITIES.includes(id))).toEqual([]);

  // These activities are useful, and they are not a way to cheat
  for (const id of HONEST_IDS) {
    ACTIVITIES[id].apply(game.team[0], game);
  }
  expect(game.rivalsMalus).toBeCloseTo(0.11);
  expect(game.hasCheated).toBe(false);
});

test('the unused room of Narcisse becomes honest after the ending of Ariane', () => {
  const game = createHonestGame();
  game.buyRoom('secret_affairs_room');
  expect(addImmediateNotifications(game)).toEqual(['ariane_secret_room_built']);
  finishDialog(game, 'ariane_secret_room_built');
  game.buyRoom('secret_affairs_room');
  game.team[0].currentPlanning = ['secret_bribe', 'secret_files', 'secret_bribe'];
  game.team[0].previousPlanning = ['secret_files', 'secret_bribe', 'secret_bribe'];

  finishDialog(game, 'ariane_ending');
  expect(game.notificationsList).toEqual(['narcisse_honest_secret_room']);
  const check = ({ unlockedActivities, team }: Game) => {
    expect(unlockedActivities.filter(id => id.startsWith('secret_')))
      .toEqual(['secret_letter', 'secret_praise']);
    expect(team[0].currentPlanning).toEqual(['secret_letter', 'secret_praise', 'secret_letter']);
    expect(team[0].previousPlanning).toEqual(['secret_praise', 'secret_letter', 'secret_letter']);
  };
  check(game);
  // The activities do not come back when the game is loaded
  check(new Game(JSON.parse(JSON.stringify(game.export()))));
  finishDialog(game, 'narcisse_honest_secret_room');
  updateNotifications(game);
  expect(game.notificationsList).not.toContain('ariane_secret_room_after_ending');
});

test('the room of Narcisse remains shady after the ending of Olympe', () => {
  const game = createHonestGame();
  finishDialog(game, 'olympe_ending');
  game.buyRoom('secret_affairs_room');
  expect(addImmediateNotifications(game)).toEqual([]);
  expect(game.unlockedActivities).toContain('secret_bribe');
});

test('Narcisse does not suggest anything dishonest after the ending of Ariane', () => {
  const game = createHonestGame();
  const arePossible = () => ['narcisse_photo', 'narcisse_spy'].map(id => isDilemmaPossible(game, id));
  game.year = 23;
  while (game.team.length < 3) {
    game.team.push(generateAthlete(game));
  }
  expect(arePossible()).toEqual([true, true]);
  game.ending = 'ariane';
  expect(arePossible()).toEqual([false, false]);
  // The other effects of the decisions are never a way to cheat
  for (const [id, { choices }] of Object.entries(DILEMMAS)) {
    if (JSON.stringify(choices).includes('cheating')) {
      expect(isDilemmaPossible(game, id)).toBe(false);
    }
  }
});

test.each([
  [4, 3, ['olympe_first_trip', 'clerk_inscription'], false], [4, 3, ['clerk_inscription'], true],
  [20, 3, ['theresa_blackout'], false], [20, 3, [], true], [16, 3, ['midas_hotel'], true],
  [20, 4, [], false], [20, 1, [], false],
])('year %i, trimester %i, with the dialogs %j, the team is at the FIGHT: %s',
  (year, trimester, dialogs, isAtFight) => {
    expect(isTeamAtFight(createGame({ year, trimester, notifications_list: dialogs })))
      .toBe(isAtFight);
  });

test('there is no music in the canteen as long as there is no electricity', () => {
  let volume = 1;
  for (const frame of TEXT.dialogs.theresa_blackout) {
    volume = frame.volume ?? volume;
    expect(volume).toBe(frame.background === 'canteen_candles' ? 0 : 1);
  }
});

test('the athletes retire when they turn 46, as announced by Hector', () => {
  const game = new Game({ first_sport: SPORTS_IDS[0], year: 10, trimester: 4, money: 10000000 });
  const ages = [30, 44, 45, 47];
  ages.forEach(age => game.recruitAthlete(generateAthlete(game, { age, mainSport: SPORTS_IDS[0] })));
  // Nobody leaves before the dialog
  game.goToNextTrimester();
  expect(game.team.map(({ age }) => age)).toEqual([31, 45, 46, 48]);
  finishDialog(game, 'hector_retirement');
  game.trimester = 4;
  game.goToNextTrimester();
  expect(game.team.map(({ age }) => age)).toEqual([32]);
  expect(JSON.stringify(game.trimesterReport).match(/"retirement"/g)).toHaveLength(3);
});

test('a dialog which has been removed does not block the games where it was waiting', () => {
  const save = createGame({
    notifications_list: ['simon_planning_board', 'olympe_missions'],
    seen_dialogs: ['simon_planning_board'],
  });
  const game = new Game(JSON.parse(JSON.stringify(save.export())));
  expect(game.notificationsList).toEqual(['olympe_missions']);
  // What it explained is still in the menu
  expect(getKnownTutorials([game])).toContain('templates');
  expect(getKnownTutorials([createGame()])).not.toContain('templates');
  expect(getKnownTutorials([createGame({ seen_dialogs: ['hector_competitions'] })]))
    .toContain('templates');
});

test('the failed potion only makes about half of the healthy athletes ill', () => {
  let [ill, total] = [0, 0];
  for (let index = 0; index < 100; index += 1) {
    const game = createGame();
    const [injured, ...healthy] = game.team;
    game.hurtAthlete(injured, 'injury', 3);
    const { health } = injured;
    applyDialog(game, 'diana_potions_bad');
    expect(injured.health).toEqual(health);
    ill += healthy.filter(({ isHurt }) => isHurt).length;
    total += healthy.length;
  }
  expect(ill / total).toBeGreaterThan(0.3);
  expect(ill / total).toBeLessThan(0.7);
});

describe('the gold medal in an official sport', () => {
  const GOLD = 'olympe_medal_3_gold';
  const CAKE = 'midas_defeat';

  const createGoldGame = (isHotelSeen: boolean) => {
    const sportId = SPORTS_IDS.find(id => SPORTS[id].category === 3)!;
    const game = createGame({
      year: 16, trimester: 4,
      unlocked_characters: ['simon', 'narcisse', 'ariane', 'diana', 'theresa', 'midas'],
      seen_dialogs: Object.keys(EVENTS.story).filter(
        id => ![GOLD, CAKE].includes(id) && (isHotelSeen || id !== 'midas_hotel')),
      medals: [{ type_medal: 'gold', edition: 4, sport_id: sportId, athlete_id: '' }],
    });
    game.sportsComplex.buyRoom('canteen');
    updateNotifications(game);
    return game;
  };
  const isCakeServed = (game: Game) =>
    getDialogFrames(game, GOLD, '').some(({ character }) => character === 'midas');

  test('the banquet directly follows the podium', () => {
    const game = createGoldGame(true);
    expect(game.notificationsList).toContain(GOLD);
    expect(game.notificationsList).not.toContain(CAKE);
    expect(isCakeServed(game)).toBe(true);
    applyDialog(game, GOLD);
    expect(game.seenDialogs).toContain(CAKE);
    updateNotifications(game);
    expect(game.notificationsList).not.toContain(CAKE);
  });

  test('the banquet waits for the scene of the hotel', () => {
    const game = createGoldGame(false);
    expect(isCakeServed(game)).toBe(false);
    applyDialog(game, GOLD);
    expect(game.seenDialogs).not.toContain(CAKE);
    game.seenDialogs.push('midas_hotel');
    updateNotifications(game);
    expect(game.notificationsList).toContain(CAKE);
  });
});
