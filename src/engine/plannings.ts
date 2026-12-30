/** Plannings chosen by the game, after a competition for instance, and groups of athletes. */
import { ACTIVITIES, Activity, SportsActivity } from './activities';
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

/** Planning of an athlete whose activity is finished: the previous one if it is still possible. */
export function getNextPlanning(game: Game, athlete: Athlete): string[] {
  const { previousPlanning } = athlete;
  const availableIds = getAvailableActivities(game, athlete).map(({ id }) => id);
  return previousPlanning.length > 0 && previousPlanning.every(id => availableIds.includes(id))
    ? [...previousPlanning] : getDefaultPlanning(game, athlete);
}

/* Absent athletes */

/**
 * Choose the best treatment of an absent athlete, and rest once it is not useful anymore.
 *
 * The other activities, such as the interviews, have been chosen by the user.
 */
export function updateTreatment(game: Game, athlete: Athlete): void {
  const canChange = athlete.automation === null && athlete.currentPlanning.every(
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
