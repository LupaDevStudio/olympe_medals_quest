/** Events of the story: conditions, notifications and effects of the dialogs. */
import type { Athlete } from './athlete';
import { updateAchievements } from './achievements';
import {
  MASSAGES, MAX_RIVALS_MALUS, MIN_AGE_ATHLETE, MIN_LEVEL_SPECIALIST, ROOM_CENTER,
} from './constants';
import { EVENTS, GameEvent, SPORTS, SPORTS_IDS } from './data';
import type { Game } from './game';
import { computeSalary, generateAthlete } from './generation';
import { beginSponsors, generateObjectives } from './goals';
import { getTraitDescription } from './labels';
import { addOnce, clamp, count, includesAll, maxBy, range, removeFrom, round } from './math';
import { random, randomInteger } from './random';
import type { Data } from './types';
import { USER_DATA } from './userData';
import { TEXT } from '../i18n/text';

/** Activities whose first performer is mentioned by a dialog. */
const FIRST_PERFORMERS: Record<string, string[]> = {
  first_massaged_athlete: MASSAGES,
  first_briber: ['secret_bribe'],
};
/** Limit of the raise of an athlete each year, the rest being asked the next year. */
const MAX_YEARLY_RAISE = 0.5;
/** Effects of the dialogs making some athletes unavailable. */
export const HARMFUL_EFFECTS = ['epidemic', 'partial_epidemic', 'injured_athlete'];

export function getEvent(dialogId: string): GameEvent {
  return Object.values(EVENTS).find(events => dialogId in events)?.[dialogId] ?? {};
}

/* Conditions */

/** Minimum number of trimesters between two events of the same group. */
const TRIMESTERS_GROUP = 6;

type Condition = (game: Game, value: any) => boolean;

/** Number of years since the user has seen a dialog, `null` if it has not been seen. */
function getTrimestersSince(game: Game, dialogId: string): number | null {
  const date = game.dialogsDates[dialogId];
  return date === undefined ? null : game.date - date;
}

const CONDITIONS: Record<string, Condition> = {
  min_year: (game, value) => game.year >= value,
  max_year: (game, value) => game.year <= value,
  number_athletes: (game, value) => game.team.length === value,
  min_number_athletes: (game, value) => game.team.length >= value,
  unlocked_characters: (game, value) => includesAll(game.unlockedCharacters, value),
  unlocked_menus: (game, value) => includesAll(game.unlockedMenus, value),
  unlocked_modes: (game, value) => includesAll(game.unlockedModes, value),
  min_room_level: (game, [roomId, level]) => game.getRoomLevel(roomId) >= level,
  max_room_level: (game, [roomId, level]) => game.getRoomLevel(roomId) <= level,
  min_sports_complex_level: (game, value) => game.sportsComplex.level >= value,
  seen_dialog: (game, value) => game.seenDialogs.includes(value),
  not_seen_dialog: (game, value) => !game.seenDialogs.includes(value),
  years_since_dialog: (game, [dialogId, years]) => {
    const trimesters = getTrimestersSince(game, dialogId);
    return trimesters !== null && trimesters >= 4 * years;
  },
  max_trimesters_before_fight: (game, value) => game.getTrimestersBeforeFight() <= value,
  min_trimesters_before_fight: (game, value) => game.getTrimestersBeforeFight() >= value,
  place_in_team: (game, value) => (game.team.length < game.maxAthletes) === value,
  min_medals: (game, value) => game.medals.length >= value,
  researching_sport: (game, value) => (game.getResearchedSport() !== null) === value,
  min_number_sports: (game, value) => game.unlockedSports.length >= value,
  min_age: (game, value) => game.team.some(athlete => athlete.age >= value),
  lack_of_money: (game, value) => (game.money < 0) === value,
  unpaid_departure: (game, value) => (game.unpaidAthleteName !== '') === value,
  first_fight_medals: (game, value) =>
    value.includes(game.getMedalsFromEdition(1)[0]?.type_medal ?? null),
  medals: (game, [category, types]) => game.medals.some(
    medal => SPORTS[medal.sport_id].category === category && types.includes(medal.type_medal)),
  gold_all_sports: (game, value) => SPORTS_IDS.every(id => game.medals.some(
    medal => medal.sport_id === id && medal.type_medal === 'gold')) === value,
  min_number_sports_category: (game, [category, number]) =>
    count(game.unlockedSports, id => SPORTS[id].category === category) >= number,
  official_sport_available: (game, value) =>
    (game.getAvailableOfficialSport() !== undefined) === value,
  without_cheating: game => !game.hasCheated,
  without_bankruptcy: (game, value) => !game.hasBeenBankrupt === value,
  before_ending: (game, value) => (game.ending === '') === value,
  ending: (game, value) => game.ending === value,
  not_ending: (game, value) => game.ending !== value,
  performed_activities: (game, value) => value.some((id: string) => id in game.firstPerformers),
  // Only just after a FIGHT with at least one athlete of the team
  fight_without_medal: (game, value) => (
    game.isFightYear && game.trimester === 4 && game.numberFightParticipants > 0 &&
    game.getMedalsFromEdition(game.currentEdition).length === 0) === value,
};

export function checkConditions(game: Game, conditions: Data): boolean {
  return Object.entries(conditions).every(([name, value]) => {
    if (!(name in CONDITIONS)) {
      throw new Error(`Unknown condition of event: ${name}`);
    }
    return CONDITIONS[name](game, value);
  });
}

/* Notifications */

function chooseEventAthlete(game: Game, mode: string): Athlete | null {
  if (game.team.length === 0) {
    return null;
  }
  if (mode === 'oldest_athlete') {
    return maxBy(game.team, athlete => athlete.age)!;
  }
  if (mode in FIRST_PERFORMERS) {
    const ids = FIRST_PERFORMERS[mode].map(id => game.firstPerformers[id]);
    const performer = game.team.find(athlete => ids.includes(athlete.id));
    if (performer !== undefined) {
      return performer;
    }
  }
  if (mode === 'most_tired_athlete') {
    // The available athletes come first
    return maxBy(game.team, athlete => athlete.fatigue + (athlete.isHurt ? 0 : 2))!;
  }
  return game.getFirstAthlete();
}

/** Check that a dialog of the story has never been seen and that its date is reached. */
export function isStoryEventPossible(game: Game, eventId: string): boolean {
  const { year, trimester = 1, effects = {} } = EVENTS.story[eventId];
  // The events hurting some athletes wait for the end of the competitions or of the FIGHT
  if (game.isProtectedTrimester() && HARMFUL_EFFECTS.some(effect => effect in effects)) {
    return false;
  }
  return !game.seenDialogs.includes(eventId) && year !== undefined &&
    (game.year > year || (game.year === year && game.trimester >= trimester));
}

/** Whether an event of the same group has just been seen, or is about to be seen. */
function isGroupBusy(game: Game, eventId: string, events: string[]): boolean {
  const { group } = EVENTS.story[eventId];
  return group !== undefined && Object.keys(EVENTS.story).some(id =>
    EVENTS.story[id].group === group && (events.includes(id) ||
      (getTrimestersSince(game, id) ?? TRIMESTERS_GROUP) < TRIMESTERS_GROUP));
}

/** Choose the athlete concerned by a notification. */
export function chooseNotificationData(game: Game, eventId: string): void {
  const mode = getEvent(eventId).pass_athlete_name;
  // This athlete is not in the team anymore
  if (mode === 'unpaid_athlete') {
    game.notificationsData[eventId] = { athlete_id: '', name_athlete: game.unpaidAthleteName };
    return;
  }
  const athlete = mode === undefined ? null : chooseEventAthlete(game, mode);
  if (athlete !== null) {
    game.notificationsData[eventId] = { athlete_id: athlete.id, name_athlete: athlete.fullName };
  }
}

/** Get the dialog played just after another one, which also happens alone if it is possible later. */
export function getContinuation(game: Game, dialogId: string): string | undefined {
  const id = EVENTS.story[dialogId]?.continued_by;
  return id !== undefined && !game.seenDialogs.includes(id) &&
    checkConditions(game, EVENTS.story[id].conditions ?? {}) ? id : undefined;
}

/** Get the dialogs of the story which can take place now, in the order of the file. */
function getStoryEvents(game: Game): string[] {
  const events: string[] = [];
  for (const [id, { conditions = {} }] of Object.entries(EVENTS.story)) {
    if (!isStoryEventPossible(game, id) || isGroupBusy(game, id, events)) {
      continue;
    }
    // Some events are the direct continuation of another one of the same trimester
    const { seen_dialog: previousDialog, ...otherConditions } = conditions;
    const isContinuation = events.includes(previousDialog);
    if (checkConditions(game, isContinuation ? otherConditions : conditions)) {
      events.push(id);
    }
  }
  return events.filter(id => !events.some(other => getContinuation(game, other) === id));
}

function chooseRandomEvent(game: Game): string | undefined {
  return Object.entries(EVENTS.random_events).find(([id, event]) => {
    if (event.only_once && game.seenDialogs.includes(id)) {
      return false;
    }
    let probability = event.probability!;
    if (event.probability_per_level !== undefined) {
      const [roomId, roomProbability] = event.probability_per_level;
      probability += roomProbability * game.getRoomLevel(roomId);
    }
    return random() < probability && checkConditions(game, event.conditions ?? {});
  })?.[0];
}

/** Choose the dialogs of the new trimester. */
export function updateNotifications(game: Game): void {
  const events: [number, string][] = [
    ...getStoryEvents(game).map((id): [number, string] => [EVENTS.story[id].order ?? 1, id]),
    ...Object.entries(EVENTS.repeatable_events)
      .filter(([, event]) => checkConditions(game, event.conditions ?? {}))
      .map(([id, event]): [number, string] => [event.order ?? 1, id])];

  // Only one random event at the same time, and only when the story is quiet. There is not any of
  // them during the competitions and the FIGHT
  if (events.length === 0 && !game.isProtectedTrimester()) {
    const eventId = chooseRandomEvent(game);
    if (eventId !== undefined) {
      events.push([1, eventId]);
    }
  }

  // The story ends with the first gold medal in an official sport
  if (game.ending === '' && checkConditions(game, { medals: [3, ['gold']] })) {
    const ending = Object.entries(EVENTS.endings).find(
      ([, event]) => checkConditions(game, event.conditions ?? {}));
    if (ending !== undefined) {
      events.push([10, ending[0]]);
    }
  }

  events.sort((first, second) => first[0] - second[0]);
  game.notificationsList = events.map(([, id]) => id);
  game.notificationsData = {};
  for (const id of game.notificationsList) {
    chooseNotificationData(game, id);
  }
}

/** Add the dialogs which do not wait for the next trimester, and get their ids. */
export function addImmediateNotifications(game: Game): string[] {
  const events = Object.keys(EVENTS.story).filter(id =>
    EVENTS.story[id].immediate && !game.notificationsList.includes(id) &&
    isStoryEventPossible(game, id) && checkConditions(game, EVENTS.story[id].conditions ?? {}));
  game.notificationsList.push(...events);
  for (const id of events) {
    chooseNotificationData(game, id);
  }
  return events;
}

/* Effects */

/** Ask new salaries for all the team, depending on the level and the reputation. */
export function raiseSalaries(game: Game, minimumRaise = 0): void {
  const raises: [string, number, number][] = [];
  for (const athlete of game.team) {
    const previousSalary = athlete.salary;
    // The athletes never accept a lower salary
    const newSalary = Math.min(
      Math.max(
        computeSalary(athlete, game.difficulty), round(previousSalary * (1 + minimumRaise))),
      round(previousSalary * (1 + MAX_YEARLY_RAISE)));
    if (newSalary > previousSalary) {
      athlete.salary = newSalary;
      raises.push([athlete.fullName, previousSalary, newSalary]);
    }
  }
  if (raises.length > 0) {
    game.addToReport('salary_raises', { RAISES: raises });
  }
}

function spreadEpidemic(game: Game, timeAbsent: number, probability = 1): void {
  for (const athlete of game.team) {
    if (!athlete.isHurt && random() < probability) {
      game.hurtAthlete(athlete, 'illness', timeAbsent);
    }
  }
}

function addBasicRecruits(
  game: Game,
  { number, max_price: maxPrice, with_last_sport: withLastSport = false }: Data,
): void {
  const athletes = range(number).map(index => {
    const athlete = generateAthlete(game, {
      mainSport: withLastSport && index > 0 ? game.unlockedSports.at(-1) : game.firstSport,
      maxLevel: MIN_LEVEL_SPECIALIST,
      age: randomInteger(MIN_AGE_ATHLETE, 28),
      timeForRecruit: 4,
    });
    athlete.recruitPrice = Math.min(athlete.recruitPrice, maxPrice ?? Infinity);
    return athlete;
  });
  game.updateRecrutableAthletes(athletes, false);
}

type Effect = (game: Game, value: any, athleteId: string) => void;

const EFFECTS: Record<string, Effect> = {
  money: (game, value) => { game.money += value; },
  // Clear the debts of the team
  money_restart: (game, value) => { game.money = Math.max(game.money, 0) + value; },
  unlocked_characters: (game, value) => addOnce(game.unlockedCharacters, value),
  unlocked_modes: (game, value) => addOnce(game.unlockedModes, value),
  unlocked_menus: (game, value) => addOnce(game.unlockedMenus, value),
  unlocked_activities: (game, value) => addOnce(game.unlockedActivities, value),
  tutorials: (game, value) => { game.pendingTutorials.push(...value); },
  guides: (game, value) => addOnce(game.pendingGuides, value),
  objectives: game => generateObjectives(game),
  recruits: addBasicRecruits,
  epidemic: (game, value) => spreadEpidemic(game, value),
  // Duration, and probability for each athlete who is not already ill or injured
  partial_epidemic: (game, [timeAbsent, probability]) =>
    spreadEpidemic(game, timeAbsent, probability),
  injured_athlete: (game, value, athleteId) => {
    const athlete = game.team.find(({ id }) => id === athleteId);
    if (athlete !== undefined && !athlete.isHurt) {
      game.hurtAthlete(athlete, 'injury', value);
    }
  },
  fatigue: (game, value) => {
    for (const athlete of game.team) {
      athlete.fatigue = clamp(athlete.fatigue + value);
    }
  },
  experience_bonus: (game, value) => {
    game.experienceBonus = value;
    game.updateAthletesBonus();
    game.addToReport('experience_bonus', { BONUS: Math.trunc(100 * value) });
  },
  reveal_traits: game => {
    for (const athlete of game.revealTraits()) {
      game.addToReport('trait_revealed', {
        NAME: athlete.fullName,
        TRAIT: TEXT.data.traits[athlete.trait].name,
        DESCRIPTION: getTraitDescription(game, athlete.trait),
      });
    }
  },
  min_raise: (game, value) => raiseSalaries(game, value),
  rivals_malus: (game, value) => {
    game.rivalsMalus = Math.min(game.rivalsMalus + value, MAX_RIVALS_MALUS);
    game.addToReport('rivals_malus', { MALUS: round(100 * value) });
  },
  bankruptcy: game => { game.hasBeenBankrupt = true; },
  ending: (game, value) => {
    game.ending = value;
    // The last FIGHT has just been finished
    game.endingEdition = game.currentEdition;
    game.pendingTutorials.push('endless');
    game.replaceShadyActivities();
  },
};

export const KNOWN_CONDITIONS = Object.keys(CONDITIONS);
export const KNOWN_EFFECTS = Object.keys(EFFECTS);

/**
 * Save that a dialog has been seen and apply its effects.
 *
 * The introduction is also followed by the first trimester.
 */
export function applyDialog(game: Game, dialogId: string): void {
  const continuation = getContinuation(game, dialogId);
  USER_DATA.markDialogsAsSeen([dialogId]);
  addOnce(game.seenDialogs, [dialogId]);
  game.dialogsDates[dialogId] = game.date;

  const athleteId = game.notificationsData[dialogId]?.athlete_id ?? '';
  for (const [name, value] of Object.entries(getEvent(dialogId).effects ?? {})) {
    EFFECTS[name]?.(game, value, athleteId);
  }
  beginSponsors(game);
  removeFrom(game.notificationsList, dialogId);
  updateAchievements(game);
  if (continuation !== undefined) {
    applyDialog(game, continuation);
  }
}

/** Get the tutorials that the user has already discovered, to not reveal the rest of the story. */
export function getKnownTutorials(games: Game[]): string[] {
  const known = new Set(games.flatMap(game => [
    ...game.seenDialogs.flatMap(id => getEvent(id).effects?.tutorials ?? []),
    // Dialog of the previous versions, which has been removed
    ...(game.seenDialogs.includes('simon_planning_board') ? ['templates'] : []),
    // These ones do not depend on a dialog
    ...(game.objectives.length > 0 ? ['objectives'] : []),
    ...('sponsors' in game.counters ? ['contracts'] : []),
    ...('event' in game.counters ? ['event'] : []),
    ...(game.getRoomLevel(ROOM_CENTER) > 0 ? ['center'] : []),
    ...(game.ending !== '' ? ['endless'] : []),
  ]));
  return Object.keys(TEXT.data.tutorial).filter(id => known.has(id));
}
