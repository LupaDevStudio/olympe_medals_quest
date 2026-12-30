/** Beginning of a new trimester. */
import { updateAchievements } from './achievements';
import type { Athlete } from './athlete';
import { chooseCustomAthlete, customizeAthlete } from './customAthletes';
import { chooseDilemma } from './dilemmas';
import {
  addImmediateNotifications, applyDialog, getEvent, raiseSalaries, updateNotifications,
} from './events';
import type { Game, MainAction } from './game';
import { generateAthlete } from './generation';
import { updateContracts, updateObjectives, updatePodiumGoals } from './goals';
import { addOnce, range } from './math';
import { randomInteger } from './random';
import { USER_DATA } from './userData';

/** Number of athletes who want to join the team for each new sport. */
const RECRUITS_PER_SPORT = 3;
/** Minimum and maximum numbers of recruits, below each number of unlocked sports. */
const NUMBERS_RECRUITS: [number, [number, number]][] = [
  [3, [0, 2]], [8, [2, 6]], [13, [4, 8]], [20, [6, 10]], [Infinity, [8, 12]]];

function generateRecruitsForSports(game: Game, sports: string[]): Athlete[] {
  return sports.flatMap(mainSport =>
    range(RECRUITS_PER_SPORT).map(() => generateAthlete(game, { mainSport })));
}

function getNumberRecruits(game: Game): number {
  const [, limits] = NUMBERS_RECRUITS.find(
    ([limit]) => game.unlockedSports.length < limit)!;
  return randomInteger(...limits);
}

/** Unlock a sport of the third level, which does not need any negotiation. */
export function unlockOfficialSport(game: Game, sportId: string): void {
  game.unlockSport(sportId);
  game.updateRecrutableAthletes(generateRecruitsForSports(game, [sportId]), false);
  updateAchievements(game);
}

/** Go to the next trimester, with its recruits, its goals and its events. */
export function launchNewPhase(game: Game, isFight = false): MainAction {
  const previousSports = game.unlockedSports;
  const mainAction = game.goToNextTrimester(isFight);

  if (game.unlockedMenus.includes('recruit')) {
    const newSports = game.unlockedSports.filter(id => !previousSports.includes(id));
    const recruits = newSports.length > 0
      ? generateRecruitsForSports(game, newSports)
      : range(getNumberRecruits(game)).map(() => generateAthlete(game));
    const custom = chooseCustomAthlete(game, USER_DATA.customAthletes);
    if (custom !== undefined) {
      const athlete = recruits[0] ?? generateAthlete(game);
      customizeAthlete(athlete, custom);
      addOnce(recruits, [athlete]);
    }
    game.updateRecrutableAthletes(recruits);
  }

  if (game.unlockedModes.includes('salary_augmentation') && game.trimester === 1) {
    raiseSalaries(game);
  }
  updatePodiumGoals(game);
  updateObjectives(game);
  updateContracts(game);

  updateNotifications(game);
  chooseDilemma(game);
  updateAchievements(game);
  return mainAction;
}

/** Finish a dialog: the story begins after the introduction. */
export function finishDialog(game: Game, dialogId: string): void {
  applyDialog(game, dialogId);
  if (getEvent(dialogId).effects?.ending !== undefined) {
    // Narcisse may have something to say about his room
    addImmediateNotifications(game);
  }
  if (dialogId === 'introduction') {
    launchNewPhase(game);
    updateAchievements(game);
  }
}
