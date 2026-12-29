/** Rules shared with `tools/data_structures.py`. */

export const RANKS = ['H', 'G', 'F', 'E', 'D', 'C', 'B', 'A', 'S'];
export const POINTS_PER_RANK = 10;
/** Learning rates displayed with one and two flames. */
export const LEARNING_RATE_FLAME = 1.25;
export const LEARNING_RATE_DOUBLE_FLAME = 1.5;

export const MIN_FATIGUE_WARNING = 0.4;
export const MIN_FATIGUE_TIRED = 0.7;

export type Sport = { id: string; points: number; learningRate: number };

export type Athlete = {
  id: string;
  firstName: string;
  name: string;
  salary: number;
  fatigue: number;
  reputation: number;
  trait: string;
  mainSport: string;
  sports: Sport[];
};

export type SortKey = 'level' | 'fatigue' | 'salary' | 'reputation';

/** Convert points into a rank and a level in this rank. */
export function getRank(points: number): { rank: string; level: number } {
  const limited = Math.min(Math.max(points, 0), RANKS.length * POINTS_PER_RANK);
  // The last rank is full with the maximum
  const index = Math.min(Math.floor(limited / POINTS_PER_RANK), RANKS.length - 1);
  return { rank: RANKS[index], level: limited - index * POINTS_PER_RANK };
}

export function getFlames(learningRate: number): number {
  if (learningRate >= LEARNING_RATE_DOUBLE_FLAME) {
    return 2;
  }
  return learningRate >= LEARNING_RATE_FLAME ? 1 : 0;
}

/** Sort the athletes by decreasing value, without modifying the given list. */
export function sortAthletes(athletes: Athlete[], key: SortKey): Athlete[] {
  const getValue = (athlete: Athlete) =>
    key === 'level' ? Math.max(...athlete.sports.map(sport => sport.points)) : athlete[key];
  return [...athletes].sort((first, second) => getValue(second) - getValue(first));
}
