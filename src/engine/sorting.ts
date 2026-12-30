/** Order and filters of the lists of athletes. */
import type { Athlete } from './athlete';
import { STATS } from './constants';
import { SPORTS_IDS } from './data';
import type { StatId } from './types';

/** Smallest list for which the sorts and the filters are useful. */
export const MIN_ATHLETES_TO_SORT = 4;

export type AthletesOrder =
  | 'level' | 'sport' | 'fatigue' | 'salary' | 'reputation' | 'price' | 'cheap_salary' | 'age'
  | 'old_age' | 'seniority' | 'departure' | 'first_name' | StatId;
/** Orders beginning with the highest values, contrary to the other ones. */
const DECREASING_ORDERS: AthletesOrder[] = [
  'level', 'fatigue', 'salary', 'reputation', 'old_age', ...STATS];

/** Points in a sport, the best one if it is not specified. */
function getLevel(athlete: Athlete, sportId: string): number {
  return sportId === ''
    ? Math.max(0, ...Object.values(athlete.sports).map(sport => sport.points))
    : athlete.sports[sportId]?.points ?? 0;
}

/** Compare the first names, then the names, whatever the accents and the case. */
const compareNames = (first: Athlete, second: Athlete): number =>
  first.firstName.localeCompare(second.firstName) || first.name.localeCompare(second.name);

/** Sort the athletes, the best ones coming first when they are equal. */
export function sortAthletes(
  athletes: Athlete[], order: AthletesOrder, unlockedSports: string[], sportId = '',
): Athlete[] {
  const getSportIndex = (athlete: Athlete) => {
    // The athletes with the same badge are together
    const index = SPORTS_IDS.indexOf(athlete.getMainSport(unlockedSports));
    return index >= 0 ? index : SPORTS_IDS.length;
  };
  if (order === 'first_name') {
    return [...athletes].sort(compareNames);
  }
  const getStat = (id: StatId) => (athlete: Athlete) => athlete.stats[id].points;
  const getValue: Record<Exclude<AthletesOrder, 'first_name'>, (athlete: Athlete) => number> = {
    level: athlete => getLevel(athlete, sportId),
    sport: getSportIndex,
    fatigue: athlete => athlete.fatigue,
    salary: athlete => athlete.salary,
    cheap_salary: athlete => athlete.salary,
    reputation: athlete => athlete.reputation,
    price: athlete => athlete.recruitPrice,
    age: athlete => athlete.age,
    old_age: athlete => athlete.age,
    // The new athletes are always added at the end of the team
    seniority: athlete => athletes.indexOf(athlete),
    departure: athlete => athlete.timeForRecruit,
    ...Object.fromEntries(STATS.map(id => [id, getStat(id)])) as Record<
      StatId, (athlete: Athlete) => number>,
  };
  const sign = DECREASING_ORDERS.includes(order) ? -1 : 1;
  return [...athletes].sort((first, second) =>
    sign * (getValue[order](first) - getValue[order](second)) ||
    getLevel(second, sportId) - getLevel(first, sportId));
}

/** Athletes practising a sport, from the best one to the worst one, then the absent ones. */
export function getAthletesForFight(athletes: Athlete[], sportId: string): Athlete[] {
  const sorted = sortAthletes(filterAthletes(athletes, sportId), 'level', [], sportId);
  return [...sorted.filter(({ isHurt }) => !isHurt), ...sorted.filter(({ isHurt }) => isHurt)];
}

export function getSportsOfAthletes(athletes: Athlete[]): string[] {
  return SPORTS_IDS.filter(id => athletes.some(athlete => id in athlete.sports));
}

export function filterAthletes(athletes: Athlete[], sportId: string): Athlete[] {
  return athletes.filter(athlete => sportId === '' || sportId in athlete.sports);
}
