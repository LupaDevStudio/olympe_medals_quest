/** Activities which are almost useless: trainings of another rank, and rest without any fatigue. */
import { ACTIVITIES, Activity, computeState, SportsActivity, StatsActivity } from './activities';
import type { Athlete } from './athlete';
import { RANKS_TRAININGS } from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { maxBy } from './math';
import { getRank, getRankLimits } from './skills';
import { getBudget } from './suggestions';

/** Points missing to a skill which is considered as being at its maximum. */
const MARGIN_MAXIMUM = 0.005;
/** Part of the rest which is lost, from which the user is told about it. */
const MIN_REST_LOST = 0.005;
/** Part of the rest which has to be useful. */
const MIN_RATIO_REST = 0.5;

export type UselessSkill = {
  /** Skill or sport which is trained in vain. */
  id: string;
  problem: 'too_hard' | 'too_easy' | 'at_maximum';
  /** Current rank of the athlete. */
  rank: string;
  /** First useful rank of a training which is too hard, or last one if it is too easy. */
  limitRank: string;
};

/** Skills that a training is supposed to improve, without the ones which progress incidentally. */
export function getTrainedSkills(activity: SportsActivity | StatsActivity): string[] {
  if (activity instanceof SportsActivity) {
    return [activity.sportId];
  }
  return activity.secondStat === null
    ? [activity.firstStat] : [activity.firstStat, activity.secondStat];
}

/** Skills without any progress because of the level of a training, at a position of the planning. */
export function getUselessSkills(
  athlete: Athlete, activityId: string, position: number,
): UselessSkill[] {
  const activity = ACTIVITIES[activityId];
  if (!(activity instanceof SportsActivity || activity instanceof StatsActivity)) {
    return [];
  }
  const [firstRank, lastRank] = RANKS_TRAININGS[activity.level];
  const [minimum, maximum] = getRankLimits(firstRank, lastRank);
  // The previous activities of the trimester may be enough to change the rank
  const { stats, sports } = computeState(athlete, activity.allTrimester ? 0 : position);
  const points: Record<string, number> = { ...stats, ...sports };
  return getTrainedSkills(activity).flatMap((id): UselessSkill[] => {
    const { rank } = getRank(points[id]);
    // The potential of the oldest athletes is lower than the last rank
    if (points[id] >= athlete.getMaxPoints(id) - MARGIN_MAXIMUM) {
      return [{ id, problem: 'at_maximum', rank, limitRank: rank }];
    }
    if (points[id] < minimum) {
      return [{ id, problem: 'too_hard', rank, limitRank: firstRank }];
    }
    return points[id] >= maximum
      ? [{ id, problem: 'too_easy', rank, limitRank: lastRank }] : [];
  });
}

/** Main problem of a training, `null` if it suits the athlete. */
export function getTrainingProblem(
  athlete: Athlete, activityId: string, position: number,
): UselessSkill | null {
  const skills = getUselessSkills(athlete, activityId, position);
  const tooHard = skills.find(({ problem }) => problem === 'too_hard');
  if (tooHard !== undefined || skills.length === 0) {
    return tooHard ?? null;
  }
  // A training is still interesting if its other skill can progress
  const activity = ACTIVITIES[activityId] as SportsActivity | StatsActivity;
  return skills.length === getTrainedSkills(activity).length ? skills[0] : null;
}

/** Get the same training with another level, `null` if the team does not have access to it. */
function getOtherLevel(
  game: Game, training: SportsActivity | StatsActivity, level: number,
): SportsActivity | StatsActivity | null {
  const id = training.id.replace(/\d+$/, String(level));
  // The levels are unlocked for all the sports of a category
  const unlockedId = training instanceof SportsActivity
    ? `sports_${SPORTS[training.sportId].category}_training_${level}` : id;
  return game.unlockedActivities.includes(unlockedId) && id in ACTIVITIES
    ? ACTIVITIES[id] as SportsActivity | StatsActivity : null;
}

/**
 * Get the higher level bringing the best progress to the athlete, among the ones that the team
 * can pay without any debt. It is `null` if the training is already the best one.
 */
export function getBetterTraining(
  game: Game, athlete: Athlete, activityId: string, position: number,
): SportsActivity | StatsActivity | null {
  const activity = ACTIVITIES[activityId];
  if (athlete.isHurt ||
      !(activity instanceof SportsActivity || activity instanceof StatsActivity) ||
      // The trainings of two skills do not have any level
      (activity instanceof StatsActivity && activity.secondStat !== null)) {
    return null;
  }
  const trainings = Object.keys(RANKS_TRAININGS).map(Number)
    .filter(level => level > activity.level)
    .map(level => getOtherLevel(game, activity, level)).filter(training => training !== null);
  if (trainings.length === 0) {
    return null;
  }
  const [id] = getTrainedSkills(activity);
  const { stats, sports } = computeState(athlete, position);
  const points = ({ ...stats, ...sports } as Record<string, number>)[id];
  const getProgress = (training: SportsActivity | StatsActivity) => {
    const gains: Record<string, number> = training instanceof SportsActivity
      ? training.getGainSports(athlete, position) : training.getGainStats(athlete, position);
    return athlete.limitGain(id, points, gains[id]);
  };
  const progress = getProgress(activity);
  const better = trainings.filter(training => getProgress(training) > progress);
  if (better.length === 0) {
    return null;
  }
  const budget = getBudget(game, athlete, position);
  return maxBy(better.filter(({ price }) => price <= budget), getProgress) ?? null;
}

/* Rest */

/** State of the athlete just before an activity of the planning. */
const getStateBefore = (athlete: Athlete, activity: Activity, position: number) =>
  computeState(athlete, activity.allTrimester ? 0 : position);

/** Whether a part of the rest is lost, because the fatigue can not be negative. */
export function isRestLost(
  game: Game, athlete: Athlete, activityId: string, position: number,
): boolean {
  const activity = ACTIVITIES[activityId];
  // The rest is not the purpose of the treatments
  return activity.healedHealthType === null && game.unlockedModes.includes('fatigue') &&
    getStateBefore(athlete, activity, position).fatigue + activity.getGainFatigue(athlete) <
      -MIN_REST_LOST;
}

/** Whether an athlete is not tired enough for an activity, nor likely to be injured. */
export function isRestUseless(
  game: Game, athlete: Athlete, activityId: string, position: number,
): boolean {
  // The absent athletes do not have any choice
  if (athlete.isHurt || !isRestLost(game, athlete, activityId, position)) {
    return false;
  }
  const activity = ACTIVITIES[activityId];
  const { fatigue, injury_risk: injuryRisk } = getStateBefore(athlete, activity, position);
  const reduction = -activity.getGainInjuryRisk();
  const isSafer = game.unlockedModes.includes('injury') && reduction > 0 &&
    injuryRisk >= MIN_RATIO_REST * reduction;
  return !isSafer && fatigue < -MIN_RATIO_REST * activity.getGainFatigue(athlete);
}

/* All the activities */

export type ActivityProblem = UselessSkill['problem'] | 'low_fatigue';

/** Main problem of an activity of the planning, `null` if it is useful. */
export const getActivityProblem = (
  game: Game, athlete: Athlete, activityId: string, position: number,
): ActivityProblem | null =>
  getTrainingProblem(athlete, activityId, position)?.problem ??
    (isRestUseless(game, athlete, activityId, position) ? 'low_fatigue' : null);
