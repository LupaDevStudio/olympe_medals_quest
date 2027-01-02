/** Athletes whose plannings are chosen by a building instead of the user. */
import { getAgencyPlanning } from './agency';
import type { Athlete } from './athlete';
import { ROOM_CENTER } from './constants';
import type { Game } from './game';
import { modulo, range, sum } from './math';
import { getNextPlanning } from './plannings';
import { getRegistration } from './season';
import { canProgress, updateCenterPlannings } from './trainingCenter';
import type { AutomationBalance, AutomationId } from './types';

/** Mode introduced by the story, and building needed by each automation. */
const REQUIREMENTS: Record<AutomationId, { mode?: string; roomId: string }> = {
  agency: { mode: 'agency', roomId: 'job_room' },
  center: { roomId: ROOM_CENTER },
};
export const AUTOMATIONS = Object.keys(REQUIREMENTS) as AutomationId[];
/** Number of trimesters whose balance is kept. */
export const TRIMESTERS_BALANCE = 4;

export const getAutomationRoom = (id: AutomationId): string => REQUIREMENTS[id].roomId;

export function isAutomationUnlocked(game: Game, id: AutomationId): boolean {
  const { mode, roomId } = REQUIREMENTS[id];
  return (mode === undefined || game.unlockedModes.includes(mode)) &&
    game.getRoomLevel(roomId) > 0;
}

export const getAutomaticAthletes = (game: Game, id: AutomationId): Athlete[] =>
  game.team.filter(({ automation }) => automation === id);

/** Whether the planning of this trimester is chosen by the game: the competitions are not. */
export const isPlanningAutomatic = (athlete: Athlete): boolean =>
  athlete.automation !== null && getRegistration(athlete) === null;

/** Who chooses the planning of an athlete this trimester. */
export type PlanningGroupId = 'manual' | 'competitions' | AutomationId;

export const getPlanningGroup = (athlete: Athlete): PlanningGroupId =>
  getRegistration(athlete) !== null ? 'competitions' : athlete.automation ?? 'manual';

export const getAthletesOfGroup = (game: Game, id: PlanningGroupId): Athlete[] =>
  game.team.filter(athlete => getPlanningGroup(athlete) === id);

/**
 * Get the previous or the next athlete of a group, if there is another one.
 *
 * The current athlete may have just left this group.
 */
export function getNextAthlete(
  game: Game, athlete: Athlete, group: PlanningGroupId, offset: number,
): Athlete | undefined {
  const { team } = game;
  const start = team.indexOf(athlete);
  return range(team.length - 1)
    .map(index => team[modulo(start + offset * (index + 1), team.length)])
    .find(other => getPlanningGroup(other) === group);
}

/** Choose again the plannings of all the athletes of the buildings, without any debt. */
export function updateAutomaticPlannings(game: Game): void {
  for (const athlete of getAutomaticAthletes(game, 'agency').filter(isPlanningAutomatic)) {
    // The activities of the athlete are about to be replaced, contrary to the salary
    const budget = game.money + game.getTrimesterTotalMoney() -
      athlete.getTrimesterMoney() - athlete.salary;
    athlete.currentPlanning = getAgencyPlanning(game, athlete, budget);
  }
  // The money won by the agency can be spent in the center
  updateCenterPlannings(game);
}

/** Entrust an athlete to a building, the sport being only useful for the training center. */
export function startAutomation(
  game: Game, athlete: Athlete, id: AutomationId, sportId = '',
): void {
  athlete.startAutomation(id);
  athlete.centerSport = sportId;
  updateAutomaticPlannings(game);
}

/** The user chooses the activities again, beginning with the previous ones if possible. */
export function stopAutomation(game: Game, athlete: Athlete): void {
  const isAutomatic = isPlanningAutomatic(athlete);
  athlete.automation = null;
  if (isAutomatic) {
    athlete.currentPlanning = getNextPlanning(game, athlete);
  }
  // The money of the center is shared between the other athletes
  updateAutomaticPlannings(game);
}

/** The athletes leave the center once it can not make them progress anymore. */
export function releaseTrainedAthletes(game: Game): void {
  const finished = getAutomaticAthletes(game, 'center').filter(
    athlete => !athlete.isHurt && !canProgress(game, athlete, athlete.centerSport));
  for (const athlete of finished) {
    stopAutomation(game, athlete);
    game.addToReport('training_finished', { NAME: athlete.fullName, SPORT: athlete.centerSport });
  }
}

/* Balance */

/** Money won and spent by the athletes of a building during the trimester. */
export function getAutomationBalance(game: Game, id: AutomationId): AutomationBalance {
  const athletes = getAutomaticAthletes(game, id).filter(isPlanningAutomatic);
  const expenses = sum(athletes.map(athlete => athlete.getTrimesterPriceActivities()));
  const salaries = sum(athletes.map(({ salary }) => salary));
  const money = sum(athletes.map(athlete => athlete.getTrimesterMoney()));
  return { income: money + expenses + salaries, expenses, salaries };
}

export const getTotalBalance = ({ income, expenses, salaries }: AutomationBalance): number =>
  income - expenses - salaries;

/** Save the balance of each building before the end of the trimester. */
export function rememberBalances(game: Game): void {
  for (const id of AUTOMATIONS) {
    if (getAutomaticAthletes(game, id).some(isPlanningAutomatic)) {
      game.automationBalances[id] = [
        ...game.automationBalances[id] ?? [], getAutomationBalance(game, id),
      ].slice(-TRIMESTERS_BALANCE);
    }
  }
}
