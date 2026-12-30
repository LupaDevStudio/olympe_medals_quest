/** Unlocked menus, and tasks that the user should not forget. */
import { ACTIVITIES } from './activities';
import { MIN_FATIGUE_TIRED } from './constants';
import { DILEMMAS, EVENTS, MAX_COMPLEX_LEVEL, SPORTS_COMPLEX_LEVELS } from './data';
import type { Game } from './game';
import { areSponsorsUnlocked, canSignContract, getPendingRewards } from './goals';
import { count, sum } from './math';
import { TEXT, UNKNOWN_VALUE } from '../i18n/text';

export type MenuId = 'game' | 'team' | 'sports_complex' | 'sports_menu' | 'objectives';
/** Icon of each item of the navigation bar. */
export const NAVIGATION_ICONS: Record<MenuId, string> = {
  game: 'home',
  team: 'team',
  sports_complex: 'sports_complex',
  sports_menu: 'sports_menu',
  objectives: 'objectives',
};
/** Shortcuts displayed at the same time on the main screen. */
const MAX_NUMBER_TASKS = 4;

export function isMenuUnlocked(game: Game, menuId: string): boolean {
  if (menuId === 'game') {
    return true;
  }
  if (menuId === 'objectives') {
    return game.objectives.length > 0 || areSponsorsUnlocked(game);
  }
  return menuId === 'sponsors'
    ? areSponsorsUnlocked(game) : game.unlockedMenus.includes(menuId);
}

function getNumberOffers(game: Game): number {
  return canSignContract(game) ? game.sponsorOffers.length : 0;
}

function getNumberGoalsReached(game: Game, fromSponsors?: boolean): number {
  return count(getPendingRewards(game, fromSponsors), reward => reward.goal !== null);
}

/** Numbers displayed on the tabs of the missions and of the sponsors. */
export function getTabBadges(game: Game): { objectives: number; sponsors: number } {
  return {
    objectives: getNumberGoalsReached(game, false),
    sponsors: getNumberGoalsReached(game, true) + getNumberOffers(game),
  };
}

/** Number of rooms that the user can buy while still paying the next salaries. */
function getNumberAffordableRooms(game: Game): number {
  const prices = game.availableRooms.map(room => room.price);
  if (game.sportsComplex.level < MAX_COMPLEX_LEVEL && game.isRoomIntroduced('sports_complex')) {
    prices.push(SPORTS_COMPLEX_LEVELS[game.sportsComplex.level + 1].price);
  }
  return count(prices, price => price <= game.money - game.totalSalaries);
}

/** Whether Narcisse has nothing to negotiate. */
export function needsResearch(game: Game): boolean {
  const { unlockedSports } = game;
  return game.unlockedModes.includes('unlock_sports') && game.getResearchedSport() === null &&
    game.getSportsUntilCurrentCategory().some(id => !unlockedSports.includes(id));
}

/** Whether the second sport has to be chosen before the next trimester. */
export function mustChooseSport(game: Game): boolean {
  return needsResearch(game) && game.unlockedSports.length === 1;
}

/** Whether an empty team has to be completed before the next trimester. */
export function mustRecruit(game: Game): boolean {
  return game.team.length === 0 && !game.isFightStarted &&
    game.unlockedMenus.includes('recruit') &&
    game.recrutableAthletes.some(athlete => game.canRecruitAthlete(athlete));
}

/** Whether a dialog takes place in the country of the FIGHT. */
const isDialogAtFight = (dialogId: string): boolean =>
  /^(fight_|stadium)/.test(TEXT.dialogs[dialogId]?.[0].background ?? '');

/** Whether the team has travelled to the FIGHT, or has not come back yet. */
export function isTeamAtFight(game: Game): boolean {
  if (game.getMainAction() === 'plan') {
    return game.notificationsList.some(isDialogAtFight);
  }
  // The dialogs taking place in Elysia come before the departure
  const [nextDialog] = game.notificationsList;
  return nextDialog === undefined || isDialogAtFight(nextDialog);
}

/* Characters */

/** Character who begins a dialog of the story, from the point of view of the user. */
export const getDialogCharacter = (dialogId: string): string =>
  EVENTS.story[dialogId]?.character ?? dialogId.split('_')[0];

/** Character who wants to talk to the user. */
export function getWaitingCharacter(game: Game): string | null {
  if (game.notificationsList.length > 0) {
    return getDialogCharacter(game.notificationsList[0]);
  }
  return game.dilemma === null ? null : DILEMMAS[game.dilemma.id].character;
}

export function isCharacterKnown(game: Game, characterId: string): boolean {
  return game.unlockedCharacters.includes(characterId) ||
    game.seenDialogs.some(id => getDialogCharacter(id) === characterId);
}

/** Name of the character waiting for the user, hidden before the first meeting. */
export function getWaitingCharacterName(game: Game): string {
  const characterId = getWaitingCharacter(game);
  return characterId !== null && isCharacterKnown(game, characterId)
    ? TEXT.characters[characterId].name : UNKNOWN_VALUE;
}

/* Navigation bar and tasks */

/** Menus of the navigation bar, with their number of notifications. */
export function getNavigationMenus(game: Game): { id: MenuId; badge: number }[] {
  const badges: Record<MenuId, number> = {
    game: game.notificationsList.length + Number(game.dilemma !== null),
    team: 0,
    sports_complex: 0,
    sports_menu: Number(needsResearch(game)),
    objectives: sum(Object.values(getTabBadges(game))),
  };
  return (Object.keys(badges) as MenuId[]).filter(id => isMenuUnlocked(game, id)).map(
    id => ({ id, badge: badges[id] }));
}

export type TaskId =
  | 'dilemma' | 'rewards' | 'money' | 'tired' | 'season' | 'hurt' | 'recruit' | 'offers'
  | 'research' | 'rooms';
export type Task = {
  id: TaskId;
  /** Number of elements concerned, or name of a character. */
  number: number | string;
  screen: string;
  isUrgent: boolean;
  character?: string;
};

/** Things that the user should do, from the most to the least important ones. */
export function getTasks(game: Game): Task[] {
  const tasks: Task[] = [];
  const addTask = (id: TaskId, screen: string, number = 0, isUrgent = false) => {
    // Some menus are unlocked later in the story
    if (screen === 'planification' || isMenuUnlocked(game, screen)) {
      tasks.push({ id, screen, number, isUrgent });
    }
  };

  if (game.dilemma !== null) {
    const { character } = DILEMMAS[game.dilemma.id];
    tasks.push({
      id: 'dilemma',
      number: TEXT.characters[character].name,
      screen: 'dilemma',
      character,
      isUrgent: true,
    });
  }
  const numberGoals = getNumberGoalsReached(game);
  if (numberGoals > 0) {
    // The missions first, then the sponsors
    const hasMissions = getNumberGoalsReached(game, false) > 0;
    addTask('rewards', hasMissions ? 'objectives' : 'sponsors', numberGoals);
  }

  // The planning is not useful during the FIGHT, and the characters have to be listened to before
  if (game.getMainAction() === 'plan' && getWaitingCharacter(game) === null) {
    if (game.money + game.getTrimesterTotalMoney() < 0) {
      addTask('money', 'planification', 0, true);
    }
    const numberTired = count(
      game.team, athlete => athlete.fatigue >= MIN_FATIGUE_TIRED && !athlete.isHurt);
    if (numberTired > 0 && game.unlockedModes.includes('fatigue')) {
      addTask('tired', 'planification', numberTired, true);
    }
    // The competitions only take place once a year
    if (game.team.length > 0 && game.isCompetitionSeason() && game.areCompetitionsUnlocked() &&
        !game.team.some(
          athlete => ACTIVITIES[athlete.currentPlanning[0]].category === 'competition')) {
      addTask('season', 'planification', 0, true);
    }
  }

  const numberHurt = count(game.team, athlete => athlete.isHurt);
  if (numberHurt > 0) {
    addTask('hurt', 'team', numberHurt, true);
  }
  if (game.recrutableAthletes.some(athlete => game.canRecruitAthlete(athlete))) {
    addTask('recruit', 'recruit', game.maxAthletes - game.team.length);
  }
  if (getNumberOffers(game) > 0) {
    addTask('offers', 'sponsors', getNumberOffers(game));
  }
  if (needsResearch(game)) {
    addTask('research', 'sports_menu');
  }
  if (getNumberAffordableRooms(game) > 0) {
    addTask('rooms', 'sports_complex', getNumberAffordableRooms(game));
  }
  return tasks.slice(0, MAX_NUMBER_TASKS);
}
