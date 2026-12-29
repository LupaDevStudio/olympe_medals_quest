/** Trainings which are too hard for the athletes, and thus have no effect on their skills. */
import { ACTIVITIES, computeState, SportsActivity, StatsActivity } from './activities';
import type { Athlete } from './athlete';
import { RANKS_TRAININGS } from './constants';
import { getRank, getRankLimits } from './skills';

export type TooHardSkill = {
  /** Skill or sport which is trained in vain. */
  id: string;
  rank: string;
  requiredRank: string;
};

/** Skills that a training is supposed to improve, without the ones which progress incidentally. */
function getTrainedSkills(activity: SportsActivity | StatsActivity): string[] {
  if (activity instanceof SportsActivity) {
    return [activity.sportId];
  }
  return activity.secondStat === null
    ? [activity.firstStat] : [activity.firstStat, activity.secondStat];
}

/** Skills whose rank is too low for a training at a given position of the planning. */
export function getTooHardSkills(
  athlete: Athlete, activityId: string, position: number,
): TooHardSkill[] {
  const activity = ACTIVITIES[activityId];
  if (!(activity instanceof SportsActivity || activity instanceof StatsActivity)) {
    return [];
  }
  const ranks = RANKS_TRAININGS[activity.level];
  const [minimum] = getRankLimits(...ranks);
  // The previous activities of the trimester may be enough to reach the rank
  const { stats, sports } = computeState(athlete, activity.allTrimester ? 0 : position);
  const points: Record<string, number> = { ...stats, ...sports };
  return getTrainedSkills(activity).filter(id => points[id] < minimum)
    .map(id => ({ id, rank: getRank(points[id]).rank, requiredRank: ranks[0] }));
}
