/** Plannings given to several athletes at the same time. */
import {
  ACTIVITIES, Activity, CompetitionActivity, JobActivity, LearnSportActivity, SportsActivity,
  StatsActivity,
} from './activities';
import type { Athlete } from './athlete';
import { ACTIVITIES_PER_TRIMESTER } from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { getActivityText, getFullActivitiesIds } from './labels';
import { maxBy, minBy } from './math';
import { TEXT } from '../i18n/text';

/** Content of the plannings proposed to the user. */
export const TEMPLATES = {
  sport: ['sport', 'sport', 'sport'],
  skills: ['skill', 'skill', 'skill'],
  balanced: ['sport', 'skill', 'vacation'],
  work: ['job', 'job', 'job'],
  interview: ['interview', 'interview', 'vacation'],
  rest: ['vacation', 'vacation', 'vacation'],
};
export type TemplateId = keyof typeof TEMPLATES | 'care';
/** Template of the game, or generic ids of the activities of a planning saved by the user. */
export type Template = TemplateId | string[];

/** The other elements of the templates are the ids of activities. */
const GENERIC_ACTIVITIES = ['sport', 'skill', 'job'];
export const MAX_PLANNING_TEMPLATES = 10;
/** Part of the money that the team can spend for the activities chosen automatically. */
const RATIO_MONEY_ACTIVITIES = 0.25;
/** Part of the money that can be spent for the treatment of each athlete. */
const RATIO_MONEY_CARE = 0.25;

export type GroupId = 'fit' | 'tired' | 'hurt';
export const GROUPS: GroupId[] = ['fit', 'tired', 'hurt'];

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

/** Choose the most useful activity of a type, without spending too much money. */
function chooseActivity(
  game: Game, athlete: Athlete, type: string, position = 0,
): string | null {
  const maxPrice = getMaxPriceActivity(game);
  const activities = getAvailableActivities(game, athlete).filter(
    activity => activity.price <= maxPrice && !activity.allTrimester);
  const mainSport = athlete.getMainSport(game.unlockedSports);

  // Begin with the weakest skill needed by the sport
  const stats = mainSport === '' ? [] : [...SPORTS[mainSport].stats].sort(
    (first, second) => athlete.stats[first].points - athlete.stats[second].points);
  const stat = stats[position % stats.length];

  const getGain = (activity: Activity): number => {
    if (type === 'sport') {
      return activity instanceof SportsActivity && activity.sportId === mainSport
        ? activity.getGainSports(athlete, 0)[mainSport] : 0;
    }
    if (type === 'skill' && mainSport !== '') {
      return activity instanceof StatsActivity && activity.firstStat === stat
        ? activity.getGainStats(athlete, 0)[stat] : 0;
    }
    if (type === 'job') {
      return activity instanceof JobActivity ? activity.getGain(athlete, 0) : 0;
    }
    return Number(activity.id === type);
  };
  return maxBy(activities.filter(activity => getGain(activity) > 0), getGain)?.id ?? null;
}

export function getUnlockedTemplates(game: Game): TemplateId[] {
  return (Object.keys(TEMPLATES) as (keyof typeof TEMPLATES)[]).filter(
    id => TEMPLATES[id].every(
      type => GENERIC_ACTIVITIES.includes(type) || game.unlockedActivities.includes(type)));
}

/** Choose the best treatment for an ill or injured athlete. */
function getCarePlanning(game: Game, athlete: Athlete): string[] | null {
  const maxPrice = Math.max(game.money, 0) * RATIO_MONEY_CARE;
  const treatments = getAvailableActivities(game, athlete).filter(
    activity => activity.healedHealthType !== null && activity.price <= maxPrice);
  const timeAbsent = athlete.health.time_absent;
  // The athlete is already available next trimester without any treatment
  if (timeAbsent <= 1 || treatments.length === 0) {
    return getPlanningFromTemplate(game, athlete, 'rest');
  }
  // The cheapest treatment is enough for the short absences
  const chooseTreatment = timeAbsent === 2 ? minBy : maxBy;
  const treatment = chooseTreatment(treatments, activity => activity.price)!;
  return Array(ACTIVITIES_PER_TRIMESTER).fill(treatment.id);
}

/** Get the planning of an athlete, `null` if it is not possible. */
export function getPlanningFromTemplate(
  game: Game, athlete: Athlete, template: Template,
): string[] | null {
  if (template === 'care') {
    return getCarePlanning(game, athlete);
  }
  if (typeof template === 'string') {
    // The best trainings can be too expensive or not unlocked yet
    const planning = TEMPLATES[template].map((type, position) =>
      chooseActivity(game, athlete, type, position) ?? chooseActivity(game, athlete, 'sport'));
    return planning.includes(null) ? null : (planning as string[]);
  }
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const planning = template.map(id => (mainSport === '' ? id : id
    .replace('[SPORT]', mainSport).replace('[CATEGORY]', String(SPORTS[mainSport].category))));
  const availableIds = getAvailableActivities(game, athlete).map(activity => activity.id);
  return planning.every(id => availableIds.includes(id)) ? planning : null;
}

/**
 * Planning of an athlete who does not have any, for instance after a competition.
 *
 * The trainings have the most suitable level among the ones that the team can afford.
 */
export function getDefaultPlanning(game: Game, athlete: Athlete): string[] {
  const planning = athlete.isHurt ? null : getPlanningFromTemplate(game, athlete, 'sport');
  return planning ?? athlete.generateDefaultPlanning();
}

/** Give a planning to several athletes, and get the number of athletes who can follow it. */
export function applyTemplate(game: Game, athletes: Athlete[], template: Template): number {
  let numberAthletes = 0;
  for (const athlete of athletes) {
    const planning = getPlanningFromTemplate(game, athlete, template);
    if (planning !== null) {
      athlete.currentPlanning = planning;
      numberAthletes += 1;
    }
  }
  return numberAthletes;
}

/** Money won or spent with the activities of a planning, without the salary. */
export function getPlanningMoney(athlete: Athlete, planning: string[]): number {
  let money = 0;
  for (const [position, id] of planning.entries()) {
    const activity = ACTIVITIES[id];
    money += activity.getGain(athlete, position) - activity.price;
    if (activity.allTrimester) {
      break;
    }
  }
  return money;
}

/* Groups of athletes */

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

/** Templates which can be followed by a group. */
export function getGroupTemplates(game: Game, group: GroupId): Template[] {
  const unlockedTemplates = getUnlockedTemplates(game);
  if (group !== 'hurt') {
    return [...game.planningTemplates, ...unlockedTemplates];
  }
  // The trainings saved by the user are impossible for these athletes
  const athletes = getAthletesFromGroup(game, group);
  const templates: Template[] = game.planningTemplates.filter(template => athletes.some(
    athlete => getPlanningFromTemplate(game, athlete, template) !== null));
  if (game.unlockedActivities.some(id => (ACTIVITIES[id]?.healedHealthType ?? null) !== null)) {
    templates.push('care');
  }
  if (unlockedTemplates.includes('rest')) {
    templates.push('rest');
  }
  return templates;
}

/* Templates of the user */

export function getTemplateText(template: string[]): string {
  const { activities, plannings } = TEXT.data;
  return template.map(id => {
    if (!id.includes('[SPORT]')) {
      return getActivityText(id);
    }
    // "sports_[CATEGORY]_[SPORT]_training_2" or "competition_world_[SPORT]_[CATEGORY]"
    const parts = id.split('_');
    const textId = parts[0] === 'sports'
      ? `sports_training_${parts.at(-1)}` : `competition_${parts[1]}_1`;
    return activities[textId].name.replace('[SPORT]', plannings.main_sport);
  }).join(', ');
}

function convertPlanningToTemplate(planning: string[]): string[] {
  return planning.map(id => {
    const activity = ACTIVITIES[id];
    if (activity instanceof SportsActivity) {
      return `sports_[CATEGORY]_[SPORT]_training_${activity.level}`;
    }
    if (activity instanceof CompetitionActivity) {
      return `competition_${activity.type}_[SPORT]_[CATEGORY]`;
    }
    return id;
  });
}

const isSameTemplate = (first: string[], second: string[]) => first.join() === second.join();

/** Check that a planning can be given to other athletes and that it is not already saved. */
export function canSaveTemplate(game: Game, planning: string[]): boolean {
  const newTemplate = convertPlanningToTemplate(planning);
  return !game.planningTemplates.some(template => isSameTemplate(template, newTemplate)) &&
    !planning.some(id => ACTIVITIES[id] instanceof LearnSportActivity);
}

export function areTemplatesFull(game: Game): boolean {
  return game.planningTemplates.length >= MAX_PLANNING_TEMPLATES;
}

export function saveTemplate(game: Game, planning: string[]): void {
  if (canSaveTemplate(game, planning) && !areTemplatesFull(game)) {
    game.planningTemplates.push(convertPlanningToTemplate(planning));
  }
}

export function deleteTemplate(game: Game, template: string[]): void {
  game.planningTemplates = game.planningTemplates.filter(
    other => !isSameTemplate(other, template));
}
