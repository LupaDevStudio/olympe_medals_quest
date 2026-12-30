/** Choice of the most suitable activity for an athlete, selected first in the popup. */
import {
  ACTIVITIES, Activity, CompetitionActivity, computeState, InterviewActivity, JobActivity,
  getTimeAbsentLeft, LearnSportActivity, SecretActivity, SponsorActivity, SportsActivity, StatsActivity,
  TribuneActivity,
} from './activities';
import type { Athlete } from './athlete';
import { estimateCompetition } from './competitions';
import { REWARD_COMPETITION } from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { maxBy, minBy } from './math';

/** Importance of the injury risk compared to the fatigue, when an athlete rests. */
const WEIGHT_INJURY_RISK = 0.5;
/** Importance of the part of the money which is spent to rest: the expensive ones are for the rich. */
const WEIGHT_PRICE = 3;
/** Reputation won below which it is time to earn money with the sponsors. */
const MIN_GAIN_REPUTATION = 1;

/** Money left at the end of the trimester without the activity which is about to be replaced. */
export function getBudget(game: Game, athlete: Athlete, position: number): number {
  const activity = ACTIVITIES[athlete.currentPlanning[position]];
  const money = activity.getGain(athlete, activity.allTrimester ? 0 : position) - activity.price;
  return game.money + game.getTrimesterTotalMoney() - money;
}

/** Sort the skills to train, beginning with the weakest one needed by the main sport. */
function getStatPriority(game: Game, athlete: Athlete, activity: StatsActivity): number {
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const stats: string[] = mainSport === '' ? [] : [...SPORTS[mainSport].stats].sort(
    (first, second) => athlete.stats[first].points - athlete.stats[second].points);
  const index = stats.indexOf(activity.firstStat);
  return index >= 0 ? index : stats.length;
}

/**
 * Choose the highest level which is still useful, in the main sport or in the weakest skill that
 * it needs.
 */
function suggestTraining(
  game: Game, athlete: Athlete, trainings: (SportsActivity | StatsActivity)[], position: number,
): Activity {
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const getPriority = (activity: SportsActivity | StatsActivity) =>
    (activity instanceof StatsActivity
      ? getStatPriority(game, athlete, activity) : Number(activity.sportId !== mainSport));
  const getSkill = (activity: SportsActivity | StatsActivity) =>
    (activity instanceof StatsActivity ? activity.firstStat : activity.sportId);
  const best = minBy(trainings, getPriority)!;
  const levels = trainings.filter(activity => getSkill(activity) === getSkill(best) &&
    // The trainings of two skills are chosen by the user
    !(activity instanceof StatsActivity && activity.secondStat !== null));
  const isUseful = (activity: SportsActivity | StatsActivity) => {
    const gains: Record<string, number> = activity instanceof StatsActivity
      ? activity.getGainStats(athlete, position) : activity.getGainSports(athlete, position);
    return gains[getSkill(activity)] > 0;
  };
  return [...levels].reverse().find(isUseful) ?? levels.at(-1) ?? best;
}

/**
 * Choose the treatment with the shortest absence for an ill or injured athlete, the cheapest one
 * being often enough. It is `undefined` if none of them is useful.
 */
function suggestTreatment(athlete: Athlete, treatments: Activity[]): Activity | undefined {
  const getTimeLeft = ({ trimestersHealed }: Activity) =>
    getTimeAbsentLeft(athlete, trimestersHealed);
  const useful = treatments.filter(
    treatment => getTimeLeft(treatment) < getTimeAbsentLeft(athlete, 0));
  const shortest = Math.min(...useful.map(getTimeLeft));
  return minBy(
    useful.filter(treatment => getTimeLeft(treatment) === shortest), ({ price }) => price);
}

/** Best treatment that an absent athlete can follow without any debt for the team. */
export function getBestTreatment(game: Game, athlete: Athlete): Activity | undefined {
  const budget = getBudget(game, athlete, 0);
  return suggestTreatment(athlete, game.unlockedActivities.filter(id => id in ACTIVITIES)
    .map(id => ACTIVITIES[id]).filter(activity => activity.healedHealthType !== null &&
      activity.canBePerformed(athlete) && activity.price <= budget));
}

/** Interest of an activity, compared to the other ones of its category. */
function getInterest(game: Game, athlete: Athlete, activity: Activity, position: number): number {
  if (activity instanceof JobActivity) {
    return activity.getGain(athlete, position);
  }
  if (activity instanceof CompetitionActivity) {
    // Money won on average
    const { podium, victory } = estimateCompetition(game, activity, athlete);
    const rewards = REWARD_COMPETITION[activity.type][activity.sportCategory]!;
    return victory * rewards[1] + (podium - victory) * (rewards[2] + rewards[3]) / 2 -
      activity.price;
  }
  if (activity instanceof LearnSportActivity) {
    return activity.getNewPoints(athlete);
  }
  if (activity instanceof TribuneActivity) {
    // Only useful for the sport which is being negotiated
    return activity.getResearchProgress(game) > 0 ? 3 : 0;
  }
  if (activity instanceof InterviewActivity) {
    return activity.getGainReputation(athlete) >= MIN_GAIN_REPUTATION ? 2 : 0.5;
  }
  if (activity instanceof SponsorActivity) {
    return 1;
  }
  if (activity instanceof SecretActivity) {
    return (game.getResearchedSport() === null ? 0 : activity.researchProgress) +
      activity.rivalsMalus;
  }
  // Rest which is really useful, the price being compared to the money of the team
  const { fatigue, injury_risk: injuryRisk } = computeState(athlete, position);
  return Math.min(fatigue, -activity.getGainFatigue(athlete)) +
    WEIGHT_INJURY_RISK * Math.min(injuryRisk, -activity.getGainInjuryRisk()) -
    WEIGHT_PRICE * activity.price / Math.max(game.money, 1);
}

/** Choose the most suitable activity among several ones of the same category. */
export function suggestActivity(
  game: Game, athlete: Athlete, activitiesIds: string[], position: number,
): string {
  const all = activitiesIds.map(id => ACTIVITIES[id]);
  const budget = getBudget(game, athlete, position);
  const affordable = all.filter(({ price }) => price === 0 || price <= budget);
  const activities = affordable.length > 0 ? affordable : all;

  const trainings = activities.filter(
    activity => activity instanceof SportsActivity || activity instanceof StatsActivity);
  if (trainings.length > 0) {
    return suggestTraining(game, athlete, trainings, position).id;
  }
  const treatments = activities.filter(({ healedHealthType }) => healedHealthType !== null);
  const others = activities.filter(activity => !treatments.includes(activity));
  return (suggestTreatment(athlete, treatments) ?? maxBy(
    others.length > 0 ? others : activities,
    activity => getInterest(game, athlete, activity, position)))!.id;
}
