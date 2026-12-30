/** Ranks and progress in the skills. */
import {
  FATIGUE_XP_FACTOR, GAINS_TRAININGS, GAIN_NO_LEVEL, LEARNING_RATE_DOUBLE_FLAME,
  LEARNING_RATE_FLAME, MAX_XP, OLD_LEARNING_RATES, OLD_MAX_XP, POINTS_NO_PROGRESS,
  POINTS_PER_RANK, RANKS, RANKS_TRAININGS,
} from './constants';
import { round } from './math';
import { random } from './random';

export type Rank = { rank: string; level: number };

/** Convert points into a rank, and a level between 0 and 10 in this rank. */
export function getRank(points: number): Rank {
  const limited = Math.min(Math.max(points, 0), MAX_XP);
  // The last rank is full with the maximum
  const index = Math.min(Math.floor(limited / POINTS_PER_RANK), RANKS.length - 1);
  return { rank: RANKS[index], level: limited - index * POINTS_PER_RANK };
}

/** Get the points at the beginning of a rank, and at the end of another one. */
export function getRankLimits(firstRank: string, lastRank: string): [number, number] {
  return [
    RANKS.indexOf(firstRank) * POINTS_PER_RANK,
    (RANKS.indexOf(lastRank) + 1) * POINTS_PER_RANK,
  ];
}

/** Choose the talent of an athlete for a skill. */
export function generateLearningRate(doubleProbability = 0.05, simpleProbability = 0.2): number {
  const value = random();
  if (value < doubleProbability) {
    return LEARNING_RATE_DOUBLE_FLAME;
  }
  return value < simpleProbability ? LEARNING_RATE_FLAME : 1;
}

type Training = {
  points: number;
  fatigue: number;
  factor: number;
  learningRate: number;
  /** Level of the trainings, the other activities do not have any. */
  level?: number;
  /** Last rank which can be reached by an activity without any level. */
  lastRank?: string;
};

/** Points of a skill just before the next rank. */
const MARGIN_NEXT_RANK = 0.01;

/** Compute the points won in a skill thanks to an activity. */
export function computeGain(
  { points, fatigue, factor, learningRate, level, lastRank }: Training,
): number {
  const [minimum, maximum] = level !== undefined ? getRankLimits(...RANKS_TRAININGS[level])
    : [0, lastRank === undefined ? MAX_XP : getRankLimits(RANKS[0], lastRank)[1] - MARGIN_NEXT_RANK];
  const gain = level === undefined ? GAIN_NO_LEVEL : GAINS_TRAININGS[level];
  if (points < minimum || points >= maximum) {
    return 0;
  }
  const total = factor * learningRate * gain * (1 - points / POINTS_NO_PROGRESS) *
    (1 - FATIGUE_XP_FACTOR * fatigue);
  // The activity is not useful anymore after its last rank
  return round(Math.min(total, maximum - points), 3);
}

/** Adapt the skills of an old save to the ranks G and H: the athletes keep their ranks. */
export function convertOldSkills(data: any): any {
  if (Array.isArray(data)) {
    return data.map(convertOldSkills);
  }
  if (typeof data !== 'object' || data === null) {
    return data;
  }
  const converted = Object.fromEntries(
    Object.entries(data).map(([key, value]) => [key, convertOldSkills(value)]));
  if ('points' in converted && 'learning_rate' in converted) {
    converted.points += MAX_XP - OLD_MAX_XP;
    converted.learning_rate = OLD_LEARNING_RATES[converted.learning_rate] ?? converted.learning_rate;
  }
  if (converted.type === 'skill_rank' && 'target' in converted) {
    converted.target += MAX_XP - OLD_MAX_XP;
  }
  return converted;
}
