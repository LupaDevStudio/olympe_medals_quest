/** Registrations to the yearly competitions, before the plannings of the other athletes. */
import { ACTIVITIES, CompetitionActivity } from './activities';
import type { Athlete } from './athlete';
import { updateAutomaticPlannings } from './automation';
import { estimateCompetition } from './competitions';
import { REWARD_COMPETITION } from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { maxBy, sum } from './math';
import { getNextPlanning } from './plannings';
import { getSportsOfAthletes } from './sorting';
import type { CompetitionType } from './types';

/** From the easiest one to the hardest one. */
const COMPETITIONS_TYPES: CompetitionType[] = ['national', 'continental', 'world'];
/** Chance to be on the podium from which an athlete is automatically registered. */
const MIN_PODIUM = 0.3;

/** Whether the user has to register the athletes before planning the trimester. */
export const isSeasonOpen = (game: Game): boolean =>
  game.isCompetitionSeason() && game.areCompetitionsUnlocked() && getSeasonSports(game).length > 0;

/** Competitions of a sport in which an athlete can be registered. */
export function getSeasonCompetitions(game: Game, sportId: string): CompetitionActivity[] {
  const { category } = SPORTS[sportId];
  return COMPETITIONS_TYPES
    .filter(type => game.unlockedActivities.includes(`competition_${type}_${category}`))
    .map(type => ACTIVITIES[`competition_${type}_${sportId}_${category}`] as CompetitionActivity);
}

/** The athletes of the training center do not take part in the competitions. */
export const getSeasonAthletes = (game: Game): Athlete[] =>
  game.team.filter(({ automation }) => automation !== 'center');

/** Sports practised by the team which have some competitions. */
export const getSeasonSports = (game: Game): string[] =>
  getSportsOfAthletes(getSeasonAthletes(game)).filter(id => getSeasonCompetitions(game, id).length > 0);

/** Competition in which an athlete is registered. */
export function getRegistration(athlete: Athlete): CompetitionActivity | null {
  const activity = ACTIVITIES[athlete.currentPlanning[0]];
  return activity instanceof CompetitionActivity ? activity : null;
}

export const getRegisteredAthletes = (game: Game): Athlete[] =>
  game.team.filter(athlete => getRegistration(athlete) !== null);

/** Athlete who represents Elysia in a competition. */
export const getRepresentative = (game: Game, activity: CompetitionActivity): Athlete | undefined =>
  game.team.find(athlete => getRegistration(athlete) === activity);

/** Whether an athlete can be registered now, instead of a possible other competition. */
export function canRegister(
  game: Game, athlete: Athlete, activity: CompetitionActivity,
): boolean {
  const otherPrices = getRegisteredAthletes(game).filter(other => other !== athlete)
    .map(other => getRegistration(other)!.price);
  return activity.canBePerformed(athlete) && game.isActivityOpen(activity.id, athlete) &&
    sum(otherPrices) + activity.price <= game.money;
}

export function register(athlete: Athlete, activity: CompetitionActivity): void {
  athlete.changeActivity(0, activity.id);
}

/** Give back to an athlete the planning followed before the registration. */
export function cancelRegistration(game: Game, athlete: Athlete): void {
  athlete.currentPlanning = getNextPlanning(game, athlete);
  updateAutomaticPlannings(game);
}

/** Money won on average with a competition. */
export function getExpectedMoney(
  game: Game, activity: CompetitionActivity, athlete: Athlete,
): number {
  const { podium, victory } = estimateCompetition(game, activity, athlete);
  const rewards = REWARD_COMPETITION[activity.type][activity.sportCategory]!;
  return victory * rewards[1] + (podium - victory) * (rewards[2] + rewards[3]) / 2 -
    activity.price;
}

/** Register the athletes who have good chances, beginning with the most profitable ones. */
export function registerBestAthletes(game: Game): void {
  const candidates = getSeasonSports(game).flatMap(id => getSeasonCompetitions(game, id))
    .flatMap(activity => getSeasonAthletes(game).filter(athlete => activity.canBePerformed(athlete)).map(
      athlete => ({ activity, athlete, money: getExpectedMoney(game, activity, athlete) })))
    .filter(({ activity, athlete, money }) =>
      money > 0 && estimateCompetition(game, activity, athlete).podium >= MIN_PODIUM);
  for (;;) {
    const best = maxBy(candidates.filter(({ activity, athlete }) =>
      getRegistration(athlete) === null && canRegister(game, athlete, activity)),
    // The tired athletes would rather rest
    ({ athlete, money }) => money * (1 - athlete.fatigue));
    if (best === undefined) {
      return;
    }
    register(best.athlete, best.activity);
  }
}
