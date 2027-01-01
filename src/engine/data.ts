/** Contents of the game, described in the folder `resources`. */
import activities from '../../resources/activities.json';
import countries from '../../resources/countries.json';
import dilemmas from '../../resources/dilemmas.json';
import events from '../../resources/events.json';
import rooms from '../../resources/rooms.json';
import sponsors from '../../resources/sponsors.json';
import sports from '../../resources/sports.json';
import sportsComplex from '../../resources/sports_complex.json';
import traits from '../../resources/traits.json';
import type { ActivityCategory, Data, Gender, SportCategory, StatId } from './types';

/* Activities */

export type ActivityData = {
  effects?: [string, number | string][];
  category?: ActivityCategory;
  all_trimester?: boolean;
  price?: number;
  gain?: number;
  condition?: number;
  can_be_done_when_ill?: boolean;
  can_be_done_when_hurt?: boolean;
  level_job?: number;
  research_progress?: number;
  rivals_malus?: number;
  is_honest?: boolean;
};
export const ACTIVITIES_DATA = activities as unknown as Record<string, ActivityData>;

/* Sports */

export type Sport = {
  id: string;
  stats: StatId[];
  requirements: string[];
  arena: string;
  category: SportCategory;
};

export const SPORTS: Record<string, Sport> = Object.fromEntries(
  Object.entries(sports).map(([id, sport]) => [id, {
    ...sport, id, category: sport.stats.length,
  } as Sport]));
export const SPORTS_IDS = Object.keys(SPORTS);

/* Athletes */

/** Traits with a bonus and a flaw: relative variation of each effect. */
export const TRAITS = traits as Record<string, Record<string, number>>;

type CountryData = {
  athletes_first_names: Record<Gender, string[]>;
  athletes_names: string[];
};
const COUNTRIES = countries as unknown as Record<string, CountryData>;
const OTHER_COUNTRIES = Object.keys(COUNTRIES).filter(id => id !== 'our_country');

const getAllFirstNames = (gender: Gender) =>
  OTHER_COUNTRIES.flatMap(id => COUNTRIES[id].athletes_first_names[gender]);

/** Elysia welcomes athletes with all the origins. */
export const FIRST_NAMES: Record<string, Record<Gender, string[]>> = {
  ...Object.fromEntries(OTHER_COUNTRIES.map(id => [id, COUNTRIES[id].athletes_first_names])),
  our_country: { male: getAllFirstNames('male'), female: getAllFirstNames('female') },
};
export const NAMES: Record<string, string[]> = {
  ...Object.fromEntries(OTHER_COUNTRIES.map(id => [id, COUNTRIES[id].athletes_names])),
  our_country: OTHER_COUNTRIES.flatMap(id => COUNTRIES[id].athletes_names),
};

/* Sports complex */

type RoomLevel = {
  price: number;
  unlocked_activities?: string[];
  /** Activities replacing the previous ones, in the same order, after the ending of Ariane. */
  honest_activities?: string[];
  effects?: [string, number][];
  /** Number of athletes of the training center. */
  places?: number;
};
export const ROOMS = rooms as unknown as Record<string, Record<string, RoomLevel>>;
/** Honest version of each shady activity. */
export const HONEST_ACTIVITIES: Record<string, string> = Object.fromEntries(
  Object.values(ROOMS).flatMap(levels => Object.values(levels)).flatMap(
    ({ unlocked_activities: activitiesIds = [], honest_activities: honestIds = [] }) =>
      honestIds.map((id, index) => [activitiesIds[index], id])));

type ComplexLevel = {
  price: number;
  max_number_athletes: number;
  rooms_unlocked: [string, number][];
};
export const SPORTS_COMPLEX_LEVELS = sportsComplex as unknown as Record<string, ComplexLevel>;
export const MAX_COMPLEX_LEVEL = Object.keys(SPORTS_COMPLEX_LEVELS).length;

/* Story */

export type GameEvent = {
  /** Character waiting for the user, the one at the beginning of the id by default. */
  character?: string;
  year?: number;
  trimester?: number;
  order?: number;
  immediate?: boolean;
  /** Dialog played just after this one, without any interruption, if its conditions are met. */
  continued_by?: string;
  /** Whether the report of the trimester waits for this dialog. */
  before_report?: boolean;
  only_once?: boolean;
  /** The events with the same group never follow each other closely. */
  group?: string;
  probability?: number;
  probability_per_level?: [string, number];
  pass_athlete_name?: string;
  conditions?: Data;
  effects?: Data;
};
export type EventType = 'story' | 'repeatable_events' | 'random_events' | 'endings';
export const EVENTS = events as unknown as Record<EventType, Record<string, GameEvent>>;

export type DilemmaChoice = {
  effects: Record<string, number>;
  probability?: number;
  failure?: Record<string, number>;
};
export type Dilemma = {
  character: string;
  athlete?: 'best' | 'random';
  athlete_gender?: Gender;
  conditions: Data;
  choices: DilemmaChoice[];
};
export const DILEMMAS = dilemmas as unknown as Record<string, Dilemma>;

export const SPONSORS = sponsors as Record<string, { name: string; goals: string[] }>;
