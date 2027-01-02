/** Training center: the athletes progress in a sport and in its skills, and rest when needed. */
import {
  ACTIVITIES, Activity, computeState, getTimeAbsentLeft, SportsActivity, StatsActivity,
} from './activities';
import { getTrainedSkills } from './activityProblems';
import type { Athlete } from './athlete';
import {
  ACTIVITIES_PER_TRIMESTER, ROOM_CENTER, WEIGHT_SPORT_PERFORMANCE, WEIGHT_STATS_PERFORMANCE,
} from './constants';
import { ROOMS, SPORTS } from './data';
import type { Game } from './game';
import { maxBy, minBy, range, sum } from './math';
import { getAvailableActivities } from './plannings';

/** State above which the athletes have to rest. */
export const REST_LIMITS = { fatigue: 0.35, injury: 0.04 };
/** Points below which a training is not useful anymore. */
const MIN_PROGRESS = 0.01;

type Training = SportsActivity | StatsActivity;

/* Places */

export const getCenterAthletes = (game: Game): Athlete[] =>
  game.team.filter(({ automation }) => automation === 'center');

export const getCenterPlaces = (game: Game): number =>
  ROOMS[ROOM_CENTER][game.getRoomLevel(ROOM_CENTER)]?.places ?? 0;

/* Trainings */

/** Points won in each skill at a position of the current planning. */
function getProgress(athlete: Athlete, training: Training, position: number): Record<string, number> {
  const { stats, sports } = computeState(athlete, position);
  const points: Record<string, number> = { ...stats, ...sports };
  const gains = {
    ...training.getGainStats(athlete, position), ...training.getGainSports(athlete, position) };
  return Object.fromEntries(Object.entries(gains).map(
    ([id, gain]) => [id, athlete.limitGain(id, points[id], gain)]));
}

/** Improvement of the performance in a sport, in points. */
function getInterest(progress: Record<string, number>, sportId: string): number {
  const { stats } = SPORTS[sportId];
  return WEIGHT_SPORT_PERFORMANCE * (progress[sportId] ?? 0) +
    WEIGHT_STATS_PERFORMANCE * sum(stats.map(id => progress[id] ?? 0)) / stats.length;
}

type Candidate = { training: Training; interest: number };

/**
 * Trainings which directly improve a sport or one of its skills.
 *
 * The skills which only progress thanks to the trainings of the sport are not enough.
 */
function getTrainings(
  game: Game, athlete: Athlete, sportId: string, position: number,
): Candidate[] {
  const isTarget = (id: string) => id === sportId ||
    (SPORTS[sportId].stats as string[]).includes(id);
  return getAvailableActivities(game, athlete)
    .filter(activity => activity instanceof SportsActivity || activity instanceof StatsActivity)
    .flatMap(training => {
      const targets = getTrainedSkills(training).filter(isTarget);
      const progress = targets.length === 0 ? {} : getProgress(athlete, training, position);
      return targets.some(id => progress[id] >= MIN_PROGRESS)
        ? [{ training, interest: getInterest(progress, sportId) }] : [];
    });
}

/** Whether an athlete in good health can still progress in a sport with the current rooms. */
export const canProgress = (game: Game, athlete: Athlete, sportId: string): boolean =>
  getTrainings(game, athlete, sportId, 0).length > 0;

/** Sports in which an athlete can be trained by the center, which also takes the absent ones. */
export const getCenterSports = (game: Game, athlete: Athlete): string[] =>
  Object.keys(athlete.sports).filter(id => athlete.isHurt || canProgress(game, athlete, id));

/* Choice of the activities */

/** Money that an athlete can still spend each month. */
type Budget = number[];

const chooseTraining = (game: Game, trainings: Candidate[]): Training | undefined => {
  const cheapest = Math.min(...trainings.map(({ training }) => training.price));
  const possible = game.centerMode === 'performance'
    ? trainings : trainings.filter(({ training }) => training.price === cheapest);
  return maxBy(possible, ({ interest }) => interest)?.training;
};

/** Rest needed before a training, `undefined` if the athlete is fit enough. */
function chooseRest(
  game: Game, athlete: Athlete, training: Activity, position: number, budget: number,
): Activity | undefined {
  const { fatigue, injury_risk: injuryRisk } = computeState(athlete, position);
  const isTired = fatigue + training.getGainFatigue(athlete) > REST_LIMITS.fatigue;
  const isInjuryKnown = game.unlockedModes.includes('injury');
  const isAtRisk = isInjuryKnown && athlete.getProbabilityInjury(
    injuryRisk + training.getGainInjuryRisk(), fatigue) > REST_LIMITS.injury;
  if (!isTired && !isAtRisk) {
    return undefined;
  }
  // The rest reduces the biggest problem first
  const getEffect = (rest: Activity) =>
    (isTired ? Math.min(fatigue, -rest.getGainFatigue(athlete)) / REST_LIMITS.fatigue : 0) +
    (isAtRisk ? Math.min(injuryRisk, -rest.getGainInjuryRisk()) / injuryRisk : 0);
  const rests = getAvailableActivities(game, athlete).filter(activity =>
    activity.category === 'break' && !activity.allTrimester && activity.price <= budget &&
    getEffect(activity) > 0);
  return game.centerMode === 'performance'
    ? maxBy(rests, getEffect) : minBy(rests, ({ price }) => price);
}

/** Treatment of an absent athlete: the shortest absence, or the cheapest treatment. */
function chooseTreatment(game: Game, athlete: Athlete, budget: number): Activity | undefined {
  const getTimeLeft = ({ trimestersHealed }: Activity) =>
    getTimeAbsentLeft(athlete, trimestersHealed);
  const treatments = getAvailableActivities(game, athlete).filter(activity =>
    activity.healedHealthType !== null && activity.price <= budget &&
    getTimeLeft(activity) < getTimeAbsentLeft(athlete, 0));
  const cheapest = [...treatments].sort((first, second) => first.price - second.price);
  return game.centerMode === 'performance' ? minBy(cheapest, getTimeLeft) : cheapest[0];
}

/** Choose the planning of an athlete, and return the money spent each month. */
function planAthlete(game: Game, athlete: Athlete, budget: Budget): Budget {
  if (athlete.isHurt) {
    const treatment = chooseTreatment(game, athlete, sum(budget));
    athlete.currentPlanning = Array(ACTIVITIES_PER_TRIMESTER).fill(treatment?.id ?? 'vacation');
    return budget.map(() => (treatment?.price ?? 0) / ACTIVITIES_PER_TRIMESTER);
  }
  // Each activity depends on the state of the athlete after the previous ones
  athlete.currentPlanning = Array(ACTIVITIES_PER_TRIMESTER).fill('vacation');
  return range(ACTIVITIES_PER_TRIMESTER).map(position => {
    const trainings = getTrainings(game, athlete, athlete.centerSport, position)
      .filter(({ training }) => training.price <= budget[position]);
    const training = chooseTraining(game, trainings);
    const activity = training === undefined ? ACTIVITIES.vacation
      : chooseRest(game, athlete, training, position, budget[position]) ?? training;
    athlete.currentPlanning[position] = activity.id;
    return activity.price;
  });
}

/** Choose the plannings of all the athletes, who share the money equally. */
export function updateCenterPlannings(game: Game): void {
  const athletes = getCenterAthletes(game);
  // Money of the team without any activity in the center, to avoid the debts
  const money = Math.max(0, game.money + game.getTrimesterTotalMoney() +
    sum(athletes.map(athlete => athlete.getTrimesterPriceActivities())));
  const maximum = Math.min(
    game.centerBudget ?? Infinity, Math.floor(money / ACTIVITIES_PER_TRIMESTER));
  const left: Budget = Array(ACTIVITIES_PER_TRIMESTER).fill(maximum);
  athletes.forEach((athlete, index) => {
    // The money which is not used is given to the next athletes
    const spent = planAthlete(game, athlete, left.map(value => value / (athletes.length - index)));
    spent.forEach((price, position) => { left[position] -= price; });
  });
}

/** Athletes who could progress if the budget was higher. */
export const getAthletesWithoutTraining = (game: Game): Athlete[] =>
  getCenterAthletes(game).filter(athlete => !athlete.isHurt && athlete.currentPlanning.every(
    id => id === 'vacation') && athlete.fatigue < REST_LIMITS.fatigue / 2 &&
    canProgress(game, athlete, athlete.centerSport));
