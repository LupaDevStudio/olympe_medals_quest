/** Texts describing the athletes, the activities and the report of the trimester. */
import {
  ACTIVITIES, Activity, LearnSportActivity, SecretActivity, SportsActivity, StatsActivity,
  TribuneActivity, computeState,
} from './activities';
import type { Athlete } from './athlete';
import { REWARD_FIGHT } from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { getGoalText } from './goals';
import { clamp, minBy, round } from './math';
import type { Reward, SportCategory } from './types';
import { TEXT } from '../i18n/text';

/** Part of the reduction of the fatigue which is useless, from which the user is warned. */
const MIN_REST_LOST = 0.005;

type TextMode = 'name' | 'description';

/* Athletes */

export function formatPercentage(ratio: number): string {
  return String(round(100 * ratio));
}

export function getHealthText(athlete: Athlete): string {
  const { type_injury: type, time_absent: time } = athlete.health;
  const health = TEXT.data.injuries[type] ?? TEXT.data.injuries[''];
  if (!athlete.isHurt) {
    return health;
  }
  const { trimester, trimesters } = TEXT.data.general;
  return `${health} - ${time} ${(time > 1 ? trimesters : trimester).toLowerCase()}`;
}

/** Describe the effects of a trait, without the ones on something not introduced yet. */
export function getTraitDescription(game: Game, trait: string): string {
  const texts = TEXT.data.traits_effects;
  const isKnown = (mode: string) => game.unlockedModes.includes(mode);
  const known: Record<string, boolean> = {
    reputation: isKnown('reputation'),
    fatigue: isKnown('fatigue'),
    health_risk: isKnown('injury') || isKnown('illness'),
  };
  const description = Object.entries(TEXT.data.traits[trait].description)
    .filter(([effect]) => known[effect] ?? true)
    .map(([, text]) => text)
    .join(texts.separator)
    .replace('[HEALTH_RISK]', isKnown('injury') ? texts.all_health_risks : texts.illness_risk);
  return description.charAt(0).toUpperCase() + description.slice(1);
}

export function getInjuryLabel(athlete: Athlete, fatigue: number, injuryRisk: number): string {
  return TEXT.data.general.injury_evolution
    .replace('@', formatPercentage(athlete.getProbabilityInjury()))
    .replace('€', formatPercentage(athlete.getProbabilityInjury(injuryRisk, fatigue)));
}

export function getReputationLabel(reputation: number, newReputation: number): string {
  const [first, second] = [round(reputation, 1), round(newReputation, 1)];
  // A decimal is displayed for the small variations
  const decimals = Number(round(first) === round(second) && first !== second);
  return TEXT.data.general.reputation_evolution
    .replace('@', TEXT.formatFollowers(first, decimals))
    .replace('€', TEXT.formatFollowers(second, decimals));
}

/** Describe the physical potential, nothing before the introduction of the effects of the age. */
export function getPotentialText(
  game: Game, athlete: Athlete, mode: 'name' | 'short' | 'description',
): string {
  if (!game.unlockedModes.includes('grow_old')) {
    return '';
  }
  return TEXT.data.potential[mode]
    .replace('[POTENTIAL]', formatPercentage(athlete.getPhysicalPotential()))
    .replace('[NEXT]', formatPercentage(athlete.getPhysicalPotential(1)));
}

/* Sports and report */

export function getRewardsText(category: SportCategory): string {
  return Object.entries(REWARD_FIGHT[category]).reduce(
    (text, [type, reward]) => text.replace(
      `[${type.toUpperCase()}]`, TEXT.formatNumber(reward)),
    TEXT.data.sports_menu.rewards);
}

const REPORT_FORMATS: Record<string, (value: any) => string> = {
  SPORT: value => TEXT.data.sports[value].name,
  HEALTH: value => TEXT.data.injuries[value].toLowerCase(),
  REPUTATION: value => TEXT.formatFollowers(value),
  MONEY: value => TEXT.formatNumber(value),
  GOAL: (value: NonNullable<Reward['goal']>) => getGoalText(value),
  RAISES: (value: [string, number, number][]) => value.map(([name, previous, salary]) =>
    `  ${name} : ${TEXT.formatNumber(previous)} -> ` +
    TEXT.addCurrency(TEXT.formatNumber(salary))).join('\n'),
};

export function getReportText(game: Game): string {
  return game.trimesterReport.map(({ code, parameters }) =>
    Object.entries(parameters).reduce(
      (text, [key, value]) => text.replaceAll(
        `[${key}]`, REPORT_FORMATS[key]?.(value) ?? String(value)),
      TEXT.data.report[code])).join('\n\n');
}

/* Activities */

/** Replace the generic activities by the ones of each sport, if the athlete can perform them. */
export function getFullActivitiesIds(
  activitiesIds: string[], sports: string[], athlete?: Athlete, unlockedSports?: string[],
): string[] {
  const getSports = (category: string) =>
    sports.filter(id => String(SPORTS[id].category) === category);
  return activitiesIds.flatMap(id => {
    if (id.startsWith('sports_')) {
      const [, category, , level] = id.split('_');
      return getSports(category).map(sport => `sports_${category}_${sport}_training_${level}`);
    }
    if (id.startsWith('competition_')) {
      const [, type, category] = id.split('_');
      return getSports(category).map(sport => `competition_${type}_${sport}_${category}`);
    }
    if (['start_new_sport', 'transfer_sport'].includes(id) && unlockedSports !== undefined) {
      return unlockedSports.map(sport => `${id}_${sport}`).filter(fullId => fullId in ACTIVITIES);
    }
    return [id];
  }).filter(
    id => athlete === undefined || (id in ACTIVITIES && ACTIVITIES[id].canBePerformed(athlete)));
}

const replaceSport = (text: string, name: string) =>
  text.replaceAll('[SPORT]', name).replaceAll('[SPORT_LOWER]', name.toLowerCase());

/** Get the name or the description of an activity from its id, with or without a sport. */
export function getActivityText(activityId: string, mode: TextMode = 'name'): string {
  const { activities, sports, general } = TEXT.data;
  if (activityId.startsWith('sports_')) {
    const [, , sportId, , level] = activityId.split('_');
    return replaceSport(activities[`sports_training_${level}`][mode], sports[sportId].name);
  }
  if (activityId.startsWith('competition_')) {
    const [, type, sportId, category] = activityId.split('_');
    return replaceSport(activities[`competition_${type}_${category}`][mode], sports[sportId].name);
  }
  const genericId = ['start_new_sport', 'transfer_sport'].find(id => activityId.startsWith(id));
  if (genericId !== undefined) {
    const sport = sports[activityId.slice(genericId.length + 1)];
    return activities[genericId][mode]
      .replaceAll('[SPORT]', sport?.name ?? general.new_sport)
      .replaceAll('[THE_SPORT]', sport?.the_name ?? general.a_new_sport);
  }
  return activities[activityId][mode];
}

/** Same texts for the generic trainings, such as "sports_2_training_1". */
export function getGenericActivityText(activityId: string, mode: TextMode = 'name'): string {
  if (!activityId.startsWith('sports_')) {
    return getActivityText(activityId, mode);
  }
  const [, category, , level] = activityId.split('_');
  return replaceSport(
    TEXT.data.activities[`sports_training_${level}`][mode],
    TEXT.data.sports_complex.sports_category.replace('[CATEGORY]', category));
}

/** Separate the common name of several activities from the part which changes, such as a level. */
function splitActivityName(activityId: string): [string, string] {
  const { sports, stats, competitions, schedule, general } = TEXT.data;
  if (activityId.startsWith('competition_')) {
    const [, type, sportId] = activityId.split('_');
    return [sports[sportId].name, (competitions.types as Record<string, string>)[type]];
  }
  for (const genericId of ['start_new_sport', 'transfer_sport'] as const) {
    if (activityId.startsWith(`${genericId}_`)) {
      return [sports[activityId.slice(genericId.length + 1)].name, schedule[genericId]];
    }
  }
  const activity = ACTIVITIES[activityId];
  if (activity instanceof StatsActivity && activity.secondStat !== null) {
    return [stats[activity.firstStat], `+ ${stats[activity.secondStat]}`];
  }
  const name = getActivityText(activityId);
  const index = name.lastIndexOf(' - ');
  const level = name.slice(index + 3);
  return index <= 0 || !level.startsWith(general.short_level)
    ? [name, ''] : [name.slice(0, index), level];
}

export type ActivityGroup = {
  name: string;
  /** Id and text of each possibility. */
  options: { id: string; text: string }[];
  sportId: string;
};

/** Gather the activities which only have a different level or type. */
export function groupActivities(activitiesIds: string[]): ActivityGroup[] {
  const groups = new Map<string, ActivityGroup['options']>();
  for (const id of activitiesIds) {
    const [name, text] = splitActivityName(id);
    groups.set(name, [...(groups.get(name) ?? []), { id, text }]);
  }
  const order = Object.keys(ACTIVITIES);
  return [...groups].map(([name, unsortedOptions]) => {
    // The current activity can be added at the end of the list
    const options = [...unsortedOptions].sort(
      (first, second) => order.indexOf(first.id) - order.indexOf(second.id));
    const activity = ACTIVITIES[options[0].id] as Activity & { sportId?: string };
    return {
      name: options.length === 1 ? getActivityText(options[0].id) : name,
      options,
      sportId: activity.sportId ?? '',
    };
  });
}

/** Choose the activities displayed first: the main sport or the weakest skill that it needs. */
export function getDefaultGroup(
  game: Game, athlete: Athlete, groups: ActivityGroup[],
): ActivityGroup {
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const stats: string[] = mainSport === '' ? [] : [...SPORTS[mainSport].stats].sort(
    (first, second) => athlete.stats[first].points - athlete.stats[second].points);
  return minBy(groups, group => {
    const activity = ACTIVITIES[group.options[0].id];
    if (activity instanceof StatsActivity) {
      const index = stats.indexOf(activity.firstStat);
      return index >= 0 ? index : stats.length;
    }
    return group.sportId === mainSport ? 0 : 1;
  })!;
}

/** Choose the highest level which is still useful for the athlete. */
export function getDefaultOption(
  athlete: Athlete, group: ActivityGroup, position: number,
): string {
  const levels = group.options.filter(
    option => option.text.startsWith(TEXT.data.general.short_level)).map(option => option.id);
  if (levels.length === 0) {
    return group.options[0].id;
  }
  const isUseful = (id: string) => {
    const activity = ACTIVITIES[id];
    if (activity instanceof SportsActivity) {
      return (activity.getGainSports(athlete, position)[activity.sportId] ?? 0) > 0;
    }
    if (activity instanceof StatsActivity) {
      return (activity.getGainStats(athlete, position)[activity.firstStat] ?? 0) > 0;
    }
    return true;
  };
  return [...levels].reverse().find(isUseful) ?? levels.at(-1)!;
}

function getInjuryEffectText(
  athlete: Athlete, activity: Activity, fatigue: number, injuryRisk: number,
): string {
  const probabilities = [
    100 * athlete.getProbabilityInjury(injuryRisk, fatigue),
    100 * athlete.getProbabilityInjury(
      clamp(injuryRisk + activity.getGainInjuryRisk()),
      clamp(fatigue + activity.getGainFatigue(athlete)))];
  // The small variations are only visible with a decimal
  let texts = probabilities.map(probability => String(round(probability)));
  if (texts[0] === texts[1]) {
    texts = probabilities.map(probability => TEXT.formatDecimal(probability));
  }
  return texts[0] === texts[1] ? '' : TEXT.data.schedule.injury_evolution
    .replace('@', texts[0]).replace('€', texts[1]);
}

/** Describe the effects of an activity at a given position of the planning. */
export function getActivityEffectsText(
  game: Game, athlete: Athlete, activity: Activity, positionInPlanning: number,
): string {
  const { schedule, sports, stats } = TEXT.data;
  const effects: string[] = [];
  const addEffect = (name: string, value: number, unit = '') => {
    if (value !== 0) {
      effects.push(name + TEXT.colon + (value > 0 ? '+' : '-') +
        TEXT.formatDecimal(Math.abs(value), 2) + unit);
    }
  };
  const isKnown = (mode: string) => game.unlockedModes.includes(mode);
  const position = activity.allTrimester ? 0 : positionInPlanning;
  const state = computeState(athlete, position);

  // The gains stop once the potential of the athlete is reached
  const limitGain = (points: Record<string, number>, id: string, gain: number) =>
    round(id in points ? athlete.limitGain(id, points[id], gain) : gain, 2);
  for (const [id, gain] of Object.entries(activity.getGainSports(athlete, position))) {
    addEffect(sports[id].name, limitGain(state.sports, id, gain));
  }
  for (const [id, gain] of Object.entries(activity.getGainStats(athlete, position))) {
    addEffect(stats[id], limitGain(state.stats, id, gain));
  }
  if (activity instanceof LearnSportActivity) {
    addEffect(sports[activity.sportId].name, round(activity.getNewPoints(athlete)));
  }

  if (isKnown('reputation') && activity.getGainReputation(athlete) !== 0) {
    const previousActivities = athlete.currentPlanning.slice(0, position);
    effects.push(getReputationLabel(
      athlete.getVirtualReputation(previousActivities),
      athlete.getVirtualReputation([...previousActivities, activity.id])));
  }
  if (isKnown('fatigue')) {
    addEffect(
      schedule.fatigue, round(100 * activity.getGainFatigue(athlete)), TEXT.percentUnit);
  }
  if (isKnown('injury')) {
    const text = getInjuryEffectText(athlete, activity, state.fatigue, state.injury_risk);
    if (text !== '') {
      effects.push(text);
    }
  }

  // Progress of the research of a sport and level of the rivals during the next FIGHT
  let researchProgress = 0;
  if (activity instanceof TribuneActivity) {
    researchProgress = activity.getResearchProgress(game);
  } else if (activity instanceof SecretActivity) {
    researchProgress = game.getResearchedSport() === null ? 0 : activity.researchProgress;
    addEffect(schedule.rivals, -round(100 * activity.rivalsMalus), TEXT.percentUnit);
  }
  addEffect(schedule.research, round(100 * researchProgress), TEXT.percentUnit);

  if (activity.healedHealthType !== null) {
    effects.push(
      activity.healedHealthType === 'injury' ? schedule.healing_injury : schedule.healing);
  } else if (isKnown('fatigue') &&
      state.fatigue + activity.getGainFatigue(athlete) < -MIN_REST_LOST) {
    // The fatigue can not be negative, so a better rest is sometimes useless. The rest is not the
    // purpose of the treatments
    effects.push(schedule.rest_lost);
  }
  if (effects.length === 0) {
    return '';
  }
  // The activities of one month and the ones of three months can only be compared with the period
  const period = activity.allTrimester ? schedule.effects_trimester : schedule.effects_month;
  return [period + TEXT.colon.trimEnd(), ...effects].join('\n');
}
