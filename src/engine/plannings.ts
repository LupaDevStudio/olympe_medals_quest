/** Plannings of the athletes: usual one, saved by the user, and one chosen by the game. */
import { ACTIVITIES, Activity, CompetitionActivity, LearnSportActivity, SportsActivity } from './activities';
import type { Athlete } from './athlete';
import { ACTIVITIES_PER_TRIMESTER } from './constants';
import type { Game } from './game';
import { getFullActivitiesIds } from './labels';
import { maxBy } from './math';
import { getBestTreatment } from './suggestions';
import { TEXT } from '../i18n/text';

/** Part of the money that the team can spend for the activities chosen automatically. */
const RATIO_MONEY_ACTIVITIES = 0.25;

/* Choice of the activities */

function getMaxPriceActivity(game: Game): number {
  const numberActivities = ACTIVITIES_PER_TRIMESTER * Math.max(game.team.length, 1);
  return Math.trunc((Math.max(game.money, 0) * RATIO_MONEY_ACTIVITIES) / numberActivities);
}

/** Activities that an athlete can perform now. */
export function getAvailableActivities(game: Game, athlete: Athlete): Activity[] {
  return getFullActivitiesIds(game.unlockedActivities, Object.keys(athlete.sports), athlete)
    .filter(id => game.isActivityOpen(id, athlete)).map(id => ACTIVITIES[id]);
}

/**
 * Planning of an athlete who does not have any.
 *
 * The trainings have the most suitable level among the ones that the team can afford.
 */
export function getDefaultPlanning(game: Game, athlete: Athlete): string[] {
  const maxPrice = getMaxPriceActivity(game);
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const getGain = (activity: Activity): number => activity.getGainSports(athlete, 0)[mainSport];
  const trainings = athlete.isHurt ? [] : getAvailableActivities(game, athlete).filter(
    activity => activity instanceof SportsActivity && activity.sportId === mainSport &&
      activity.price <= maxPrice && getGain(activity) > 0);
  const training = maxBy(trainings, getGain);
  return training === undefined
    ? athlete.generateDefaultPlanning() : Array(ACTIVITIES_PER_TRIMESTER).fill(training.id);
}

/* Usual planning */

const isSamePlanning = (first: string[], second: string[]) => first.join() === second.join();

/** The competitions, the new sports and the treatments can not be repeated at each trimester. */
const isUsualActivity = (id: string): boolean => {
  const activity = ACTIVITIES[id];
  return !(activity instanceof CompetitionActivity) &&
    !(activity instanceof LearnSportActivity) && activity.healedHealthType === null;
};

/** Whether the current planning of an athlete is the one which has been saved. */
export const isPlanningSaved = (athlete: Athlete): boolean =>
  isSamePlanning(athlete.savedPlanning, athlete.currentPlanning);

export function canSavePlanning(athlete: Athlete): boolean {
  return !athlete.isHurt && !isPlanningSaved(athlete) &&
    athlete.currentPlanning.every(isUsualActivity);
}

/** Replace the usual planning of an athlete with the current one. */
export function savePlanning(athlete: Athlete): void {
  if (canSavePlanning(athlete)) {
    athlete.savedPlanning = [...athlete.currentPlanning];
  }
}

/** Whether an athlete has an usual planning, which can be followed now. */
function canFollowSavedPlanning(game: Game, athlete: Athlete): boolean {
  const availableIds = getAvailableActivities(game, athlete).map(({ id }) => id);
  return athlete.savedPlanning.length > 0 &&
    athlete.savedPlanning.every(id => availableIds.includes(id));
}

export const canLoadPlanning = (game: Game, athlete: Athlete): boolean =>
  !isPlanningSaved(athlete) && canFollowSavedPlanning(game, athlete);

export function loadPlanning(game: Game, athlete: Athlete): void {
  if (canLoadPlanning(game, athlete)) {
    athlete.currentPlanning = [...athlete.savedPlanning];
  }
}

/** Planning of an athlete whose activity is finished, for instance after a competition. */
export const getNextPlanning = (game: Game, athlete: Athlete): string[] =>
  (canFollowSavedPlanning(game, athlete)
    ? [...athlete.savedPlanning] : getDefaultPlanning(game, athlete));

/**
 * Choose the best treatment of an absent athlete, and rest once it is not useful anymore.
 *
 * The other activities, such as the interviews, have been chosen by the user.
 */
export function updateTreatment(game: Game, athlete: Athlete): void {
  const canChange = athlete.currentPlanning.every(
    id => id === 'vacation' || ACTIVITIES[id].healedHealthType !== null);
  if (athlete.isHurt && canChange) {
    const treatment = getBestTreatment(game, athlete);
    athlete.currentPlanning = treatment === undefined
      ? athlete.generateDefaultPlanning() : Array(ACTIVITIES_PER_TRIMESTER).fill(treatment.id);
  }
}

/* Groups of athletes */

export type GroupId = 'fit' | 'tired' | 'hurt';
const GROUPS: GroupId[] = ['fit', 'tired', 'hurt'];

/** Names of the groups, without the ones not introduced yet. */
export function getGroups(game: Game): { id: GroupId; name: string }[] {
  const names = TEXT.data.plannings.groups;
  const areInjuriesKnown = game.unlockedModes.includes('injury');
  const isHurtKnown = areInjuriesKnown || game.unlockedModes.includes('illness');
  return GROUPS.filter(id => id !== 'hurt' || isHurtKnown).map(id => ({
    id, name: id === 'hurt' && !areInjuriesKnown ? names.ill : names[id],
  }));
}

export function getAthletesFromGroup(game: Game, group: GroupId): Athlete[] {
  const mood = group === 'fit' ? 'normal' : group;
  return game.team.filter(athlete => athlete.mood === mood);
}
