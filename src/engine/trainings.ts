/** Trainings which do not suit the rank of the athletes, and thus have no effect on their skills. */
import { ACTIVITIES, computeState, SportsActivity, StatsActivity } from './activities';
import type { Athlete } from './athlete';
import { MAX_XP, RANKS_TRAININGS } from './constants';
import { getRank, getRankLimits } from './skills';

export type UselessSkill = {
  /** Skill or sport which is trained in vain. */
  id: string;
  problem: 'too_hard' | 'too_easy';
  /** Current rank of the athlete. */
  rank: string;
  /** First useful rank of a training which is too hard, or last one if it is too easy. */
  limitRank: string;
};

/** Skills that a training is supposed to improve, without the ones which progress incidentally. */
function getTrainedSkills(activity: SportsActivity | StatsActivity): string[] {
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
    if (points[id] < minimum) {
      return [{ id, problem: 'too_hard', rank, limitRank: firstRank }];
    }
    // No training is better for a skill which is already at its maximum
    return points[id] >= maximum && points[id] < MAX_XP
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
