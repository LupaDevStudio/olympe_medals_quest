/**
 * Job agency: the athletes work, and rest when it is profitable.
 *
 * All the plannings of a trimester are compared with the money that they bring now, and with the
 * money that the tiredness, the illnesses and the injuries will make the athlete lose later.
 */
import { ACTIVITIES, Activity, getTimeAbsentLeft, JobActivity, SponsorActivity } from './activities';
import type { Athlete } from './athlete';
import { ACTIVITIES_PER_TRIMESTER, ILLNESSES, INJURIES } from './constants';
import type { Game } from './game';
import { clamp, maxBy, range, sum } from './math';

/** Cost of a fatigue above the limit chosen by the user: nothing is worth it. */
const PENALTY_EXHAUSTION = 1e7;

/** Average number of trimesters of absence, the most serious issues being the rarest ones. */
function getAverageAbsence(issues: Record<string, [number, number]>): number {
  const all = Object.values(issues).map(([minimum, maximum]) => (
    { weight: 1 / maximum, time: (minimum + maximum) / 2 }));
  return sum(all.map(({ weight, time }) => weight * time)) /
    sum(all.map(({ weight }) => weight));
}
const ABSENCE_ILLNESS = getAverageAbsence(ILLNESSES);
const ABSENCE_INJURY = getAverageAbsence(INJURIES);

const getActivities = (game: Game): Activity[] =>
  game.unlockedActivities.filter(id => id in ACTIVITIES).map(id => ACTIVITIES[id]);

/** Best paid job for the skills of an athlete, who may be absent. */
export function getBestJob(game: Game, athlete: Athlete): JobActivity | undefined {
  const jobs = getActivities(game).filter(activity => activity instanceof JobActivity);
  return maxBy(
    jobs.filter(job => job.hasRequiredSkill(athlete)), job => job.getGain(athlete, 0));
}

type Values = {
  /** Money won each trimester by the athlete in good health. */
  income: number;
  /** Money needed to remove all the fatigue: price of the rest, and work which is not done. */
  fatigue: number;
};

function getValues(game: Game, athlete: Athlete, job: JobActivity | undefined): Values {
  const salary = job?.getGain(athlete, 0) ?? 0;
  const sponsor = getActivities(game).find(activity => activity instanceof SponsorActivity);
  const rests = getActivities(game).filter(activity => activity.category === 'break' &&
    activity.healedHealthType === null && activity.getGainFatigue(athlete) < 0);
  return {
    income: Math.max(ACTIVITIES_PER_TRIMESTER * salary, sponsor?.getGain(athlete) ?? 0),
    fatigue: rests.length === 0 ? 0 : Math.min(...rests.map(
      rest => (salary + rest.price) / -rest.getGainFatigue(athlete))),
  };
}

/** Estimate the money that a planning brings to the team, now and later. */
function evaluatePlanning(
  game: Game, athlete: Athlete, activities: Activity[], values: Values,
): number {
  const maxFatigue = game.agencyMaxFatigue;
  let { fatigue, injuryRisk } = athlete;
  let value = 0;
  for (const activity of activities) {
    value += activity.getGain(athlete, 0) - activity.price;
    fatigue = clamp(fatigue + activity.getGainFatigue(athlete));
    injuryRisk = clamp(injuryRisk + activity.getGainInjuryRisk());
    value -= PENALTY_EXHAUSTION * Math.max(0, fatigue - maxFatigue);
  }
  value -= values.fatigue * fatigue;
  if (athlete.isHurt) {
    const timesHealed = activities.map(({ trimestersHealed }) => trimestersHealed);
    return value - values.income * getTimeAbsentLeft(athlete, Math.max(...timesHealed));
  }
  // The tired athletes are often ill
  if (game.unlockedModes.includes('illness')) {
    value -= athlete.getProbabilityIllness(fatigue) * ABSENCE_ILLNESS * values.income;
  }
  if (game.unlockedModes.includes('injury')) {
    value -= athlete.getProbabilityInjury(injuryRisk, fatigue) * ABSENCE_INJURY * values.income;
  }
  return value;
}

/** Combinations of activities during the three months. */
function getPlannings(activities: Activity[]): Activity[][] {
  const monthly = activities.filter(({ allTrimester }) => !allTrimester);
  const plannings = range(ACTIVITIES_PER_TRIMESTER).reduce<Activity[][]>(
    all => all.flatMap(planning => monthly.map(activity => [...planning, activity])), [[]]);
  return [...plannings, ...activities.filter(({ allTrimester }) => allTrimester).map(
    activity => [activity])];
}

/** Choose the most profitable planning, the team having this money without the athlete. */
export function getAgencyPlanning(game: Game, athlete: Athlete, budget: number): string[] {
  const job = getBestJob(game, athlete);
  const activities = getActivities(game).filter(activity => activity.canBePerformed(athlete) && (
    activity === job || activity instanceof SponsorActivity || activity.category === 'break'));
  const values = getValues(game, athlete, job);
  const getMoney = (planning: Activity[]) => sum(planning.map(
    activity => activity.getGain(athlete, 0) - activity.price));
  const affordable = getPlannings(activities).filter(planning =>
    planning.every(({ price }) => price === 0) || budget + getMoney(planning) >= 0);
  const best = maxBy(
    affordable, planning => evaluatePlanning(game, athlete, planning, values));
  if (best === undefined) {
    return athlete.generateDefaultPlanning();
  }
  return best[0].allTrimester
    ? Array(ACTIVITIES_PER_TRIMESTER).fill(best[0].id) : best.map(({ id }) => id);
}
