/** Rules and balance of the game. */
import type {
  CompetitionType, Difficulty, Health, MedalType, SportCategory, StatId,
} from './types';

export const STATS: StatId[] = ['strength', 'speed', 'technique', 'precision', 'charm'];

export const COUNTRY_NAME = 'our_country';
/** Country of Midas and Daphnée. */
export const COUNTRY_ENEMY = 'hesperia';

/** Fatigue from which the athletes look tired on their portrait. */
export const MIN_FATIGUE_TIRED = 0.7;
/** Default fatigue above which the athletes of the buildings have to rest. */
export const DEFAULT_MAX_FATIGUE = 0.5;
/** Probability to be injured, as displayed, from which the user is warned. */
export const MIN_PROBABILITY_INJURY_WARNING = 0.15;

/* FIGHT */

export const YEARS_BETWEEN_EDITIONS = 4;
export const MAX_ATHLETES_TO_SELECT = 3;
export const PRICE_FIGHT_SELECTION: Record<SportCategory, number> = {
  1: 10000, 2: 50000, 3: 100000,
};
export const REWARD_FIGHT: Record<SportCategory, Record<MedalType, number>> = {
  1: { gold: 100000, silver: 70000, bronze: 50000 },
  2: { gold: 500000, silver: 200000, bronze: 100000 },
  3: { gold: 1000000, silver: 700000, bronze: 500000 },
};
export const TYPES_MEDALS: Record<number, MedalType> = { 1: 'gold', 2: 'silver', 3: 'bronze' };
/** From the best one to the worst one. */
export const ORDER_MEDALS: MedalType[] = ['gold', 'silver', 'bronze'];

/* Competitions */

/** Rewards for each type of competition, category of sport and position. */
export const REWARD_COMPETITION: Record<
  CompetitionType, Partial<Record<SportCategory, Record<number, number>>>
> = {
  national: {
    1: { 1: 21000, 2: 15000, 3: 10000 },
    2: { 1: 80000, 2: 54000, 3: 37000 },
    3: { 1: 180000, 2: 120000, 3: 80000 },
  },
  continental: {
    1: { 1: 40000, 2: 28000, 3: 18000 },
    2: { 1: 140000, 2: 95000, 3: 65000 },
    3: { 1: 295000, 2: 200000, 3: 140000 },
  },
  world: {
    1: { 1: 60000, 2: 45000, 3: 32000 },
    2: { 1: 225000, 2: 150000, 3: 105000 },
    3: { 1: 455000, 2: 320000, 3: 225000 },
  },
};
/** All the competitions take place at the same time, except during the years of the FIGHT. */
export const TRIMESTER_COMPETITIONS = 3;

/* Rivals */

export const NUMBER_RIVALS = 9;
/** Minimum and maximum levels, between 0 and 1, of the rivals for each category of sport. */
export const LEVELS_RIVALS_FIGHT: Record<SportCategory, [number, number]> = {
  1: [0.18, 0.71], 2: [0.3, 0.77], 3: [0.4, 0.82],
};
/**
 * Level of the rivals in the competitions, compared to the FIGHT for the same category of sport.
 * The strongest rivals have to stay weaker than the winner of the FIGHT.
 */
export const RATIO_COMPETITION_FIGHT: Record<
  CompetitionType, Partial<Record<SportCategory, number>>
> = {
  national: { 1: 0.55, 2: 0.61, 3: 0.68 },
  continental: { 1: 0.65, 2: 0.7, 3: 0.76 },
  world: { 1: 0.75, 2: 0.8, 3: 0.84 },
};
/** One of the rivals is better than the other ones, up to this ratio of their maximum level. */
export const RATIO_FAVOURITE = 1.08;
export const MAX_LEVEL_RIVALS_COMPETITION = 0.95;
/** Reinforcement of the rivals for each victory of the user in the same competition. */
export const TITLE_PER_VICTORY = 0.02;
export const MAX_TITLES = 3;
/**
 * Number of trimesters without any victory to forget one of them. There is not any competition
 * during the year of the FIGHT, so the title is kept for two years.
 */
export const TIME_TITLE_FORGOTTEN = 9;
export const FACTOR_RIVALS_DIFFICULTY: Record<Difficulty, number> = {
  easy: 0.9,
  medium: 1,
  // The athletes of the user are already weaker in this mode
  difficult: 0.97,
};
/**
 * The other countries discover the first sport during the first edition, then their level increases
 * with the one that the athletes of the user can reach in their sports complex.
 */
export const FACTORS_RIVALS_FIRST_EDITIONS: Record<number, number> = {
  1: 0.56, 2: 0.65, 3: 0.8, 4: 0.9,
};
/**
 * Same increase for the competitions before each edition. It is smaller because their rivals are
 * already weaker, so that the three types of competitions stay useful.
 */
export const FACTORS_COMPETITIONS_FIRST_EDITIONS: Record<number, number> = {
  2: 0.8, 3: 0.9, 4: 0.95,
};
/** Reinforcement of the rivals for each edition after the end of the story. */
export const FACTOR_RIVALS_ENDLESS = 0.04;
/** Reinforcement for the best medal of the user in the same sport during the last editions. */
export const PRESTIGE_MEDALS: Record<MedalType, number> = { gold: 0.05, silver: 0.03, bronze: 0.02 };
export const NUMBER_EDITIONS_PRESTIGE = 4;
export const MAX_PRESTIGE = 0.2;
/** Weakening of the rivals caused by the secret activities. */
export const MAX_RIVALS_MALUS = 0.15;
export const PROBABILITY_SCANDAL = 0.15;
export const RATIO_REPUTATION_LOST_SCANDAL = 0.4;

export const COUNTRIES_STRENGTH: Record<string, number> = {
  acheron: 0.95,
  asphodelia: 0.9,
  cocytusia: 0.92,
  erebonia: 1,
  hesperia: 1.08,
  letheia: 0.94,
  leucius: 0.97,
  lugentia: 0.88,
  melinoria: 0.98,
  mournia: 0.86,
  nereida: 1.02,
  noxia: 1,
  phlegethos: 1.04,
  stygia: 1.06,
  thanatara: 1.03,
};

/* New game after an ending */

/** Factor of the yearly subsidy, which begins after the first years without any money. */
export const HERITAGE_SUBSIDIES = 2;
export const HERITAGE_EXPERIENCE = 0.1;
export const HERITAGE_NETWORK = 1.25;

/* Performance */

/** Weights of the level in the sport and in the related stats. */
export const WEIGHT_SPORT_PERFORMANCE = 0.6;
export const WEIGHT_STATS_PERFORMANCE = 0.4;
/** Loss of performance when the athlete is exhausted. */
export const FATIGUE_PERFORMANCE_FACTOR = 0.3;
export const RANDOM_PERFORMANCE_DEVIATION = 0.05;
export const FATIGUE_FIGHT = 0.15;

/* Health */

/** Possible duration in trimesters for each health issue. */
export const ILLNESSES: Record<string, [number, number]> = {
  illness_gastroenteritis: [1, 1],
  illness_flu: [1, 2],
  illness_bronchitis: [2, 3],
  illness_mononucleosis: [2, 4],
};
export const INJURIES: Record<string, [number, number]> = {
  injury_sprain: [1, 1],
  injury_tendinitis: [1, 2],
  injury_muscle_tear: [2, 3],
  injury_fracture: [3, 4],
};
export const BASE_PROBABILITY_ILLNESS = 0.025;
export const FATIGUE_PROBABILITY_ILLNESS = 0.12;
export const FACTOR_PROBABILITY_INJURY = 0.35;
/** Points lost in all the skills except the charm, for each trimester of absence. */
export const POINTS_LOST_INJURY = 3;
export const DEFAULT_HEALTH: Health = { is_hurt: false, type_injury: '', time_absent: 0 };

/** New names of the activities of the old saves. */
export const OLD_ACTIVITIES: Record<string, string> = {
  reeducation: 'reeducation_2', tribune_1: 'tribune', tribune_2: 'tribune',
};
/** Events of the report which only exist in the old saves. */
export const OLD_REPORT_CODES = [
  'achievement', 'competition_first', 'competition_won', 'competition_lost',
];
/** Characters met during the story, but who work for the rivals. */
export const CHARACTERS_HESPERIA = ['midas', 'daphne'];

/* Skills */

/** From the worst one to the best one. */
export const RANKS = ['H', 'G', 'F', 'E', 'D', 'C', 'B', 'A', 'S'];
/** Between two ranks. */
export const POINTS_PER_RANK = 10;
export const MIN_LEVEL_ATHLETE = 0.2;
export const MIN_LEVEL_SPECIALIST = 0.4;
export const MIN_LEVEL_BI_SPECIALIST = 0.6;

export const ACTIVITIES_PER_TRIMESTER = 3;

/* Experience */

export const MAX_XP = RANKS.length * POINTS_PER_RANK;
/** Before the ranks G and H, the scale began with the rank F. */
export const OLD_MAX_XP = 70;
export const OLD_LEARNING_RATES: Record<number, number> = { 1.5: 1.25, 2: 1.5 };
/** First and last ranks for which each level of training is useful. */
export const RANKS_TRAININGS: Record<number, [string, string]> = {
  1: ['H', 'D'], 2: ['F', 'B'], 3: ['D', 'A'], 4: ['B', 'S'],
};
/**
 * Gain of each level of training, with a factor of 1, for a beginner without any fatigue. An
 * athlete has to reach the last rank of a level after the next sports complex becomes available.
 */
export const GAINS_TRAININGS: Record<number, number> = { 1: 1.1, 2: 2.2, 3: 3.8, 4: 4.6 };
/** Gain of the activities without any level, such as the jobs and the competitions. */
export const GAIN_NO_LEVEL = 2;
/**
 * The progress slows down until this number of points, which is more than the maximum so that it
 * can always be reached.
 */
export const POINTS_NO_PROGRESS = 100;
/** Part of the progress lost by an exhausted athlete. */
export const FATIGUE_XP_FACTOR = 0.5;
/** Speed of the progress with one flame, and with two flames. */
export const LEARNING_RATE_FLAME = 1.25;
export const LEARNING_RATE_DOUBLE_FLAME = 1.5;
export const FACTOR_XP_SPORT_COMPETITION = 1;
export const FACTOR_XP_SPORT_SPORT = 1.5;
export const FACTOR_XP_STAT_SPORT = 0.5;
export const FACTOR_XP_STAT_STAT = 1.8;
export const FACTOR_XP_FIRST_STAT_STAT = 1.35;
export const FACTOR_XP_SECOND_STAT_STAT = 0.9;
export const FACTOR_XP_STAT_JOB_1 = 0.3;
export const FACTOR_XP_STAT_JOB_2 = 0.5;
/** The jobs are not enough to reach the next rank. */
export const LAST_RANK_JOBS = 'A';

/* Reputation */

/** Money won with the sponsors during a trimester, for each thousand of followers. */
export const FACTOR_SPONSOR_REPUTATION = 90;
export const MAX_REPUTATION = 1000;
export const MIN_GAIN_REPUTATION_INTERVIEW = 2;
export const MAX_GAIN_REPUTATION_INTERVIEW = 30;
/** Part of the reputation forgotten by the public each trimester. */
export const RATIO_REPUTATION_FORGOTTEN = 0.01;
/** Reputation obtained for a victory depending on the category of the sport. */
export const REPUTATION_FIGHT: Record<SportCategory, number> = { 1: 50, 2: 100, 3: 200 };
/** The most followed competitions are always less famous than the FIGHT. */
export const REPUTATION_COMPETITION: Record<CompetitionType, Record<SportCategory, number>> = {
  national: { 1: 10, 2: 20, 3: 40 },
  continental: { 1: 15, 2: 30, 3: 60 },
  world: { 1: 25, 2: 50, 3: 100 },
};
export const RATIO_REPUTATION_POSITION: Record<number, number> = { 1: 1, 2: 0.7, 3: 0.5 };
export const REPUTATION_LOST_DEFEAT = 5;

/* New sports */

/** Number of trimesters needed by Narcisse to unlock a sport, 3 years or 5 years. */
export const TIME_LOBBYING: Record<number, number> = { 1: 3 * 4, 2: 5 * 4 };
/** Progress given to a sport to begin its negotiation. */
export const START_LOBBYING = 0.001;
/** Room needed to unlock the official sports, that do not require any lobbying. */
export const ROOM_SPORTS_CATEGORY_3 = 'sports_3_room';
/** Dialog introducing the sports of the second category. */
export const DIALOG_SPORTS_CATEGORY_2 = 'narcisse_sports_2';
/** Dialog introducing the missions of Olympe. */
export const DIALOG_OBJECTIVES = 'olympe_missions';
/** First rank of the skills which gives some points in a new sport. */
export const MIN_RANK_NEW_SPORT = 'D';
export const POINTS_NEW_SPORT_PER_RANK = 8;
/** Parts of the best sport and of the other one which are kept in a sport of the next level. */
export const RATIOS_TRANSFER = [0.6, 0.2];

/* Ages */

/** All the athletes are adults. */
export const MIN_AGE_ATHLETE = 18;
export const AGE_BEGIN_GROW_OLD = 30;
/**
 * The physical potential is the part of the maximum level that the athlete can reach. Each year, it
 * loses this value multiplied by the number of years over the limit.
 */
export const POTENTIAL_LOST_GROW_OLD = 0.003;
export const MIN_PHYSICAL_POTENTIAL = 0.3;
/** The other stats never decline, contrary to these ones and to the sports. */
export const PHYSICAL_STATS: string[] = ['strength', 'speed'];
/** The athletes retire at the beginning of the year when they reach this age. */
export const AGE_RETIREMENT = 46;

/* Money */

/** Before this year, the first athlete stays in the team even if she is not paid. */
export const YEAR_BEGIN_UNPAID_DEPARTURES = 5;
/** Yearly subsidy of the island, multiplied by the level of the sports complex. */
export const SUBSIDY_PER_LEVEL: Record<Difficulty, number> = {
  easy: 20000, medium: 15000, difficult: 10000,
};
export const YEAR_BEGIN_SUBSIDY = 5;

/* Sports complex */

/** Dialogs to see before being able to build the rooms. */
export const DIALOGS_UNLOCKING_ROOMS: Record<string, string> = {
  sports_complex: 'simon_sports_complex',
  canteen: 'simon_first_rooms',
  polyvalente_room: 'simon_first_rooms',
  hospital: 'diana_hospital',
  massage_room: 'diana_massages',
  cryotherapy_room: 'diana_massages',
  secret_affairs_room: 'narcisse_lobbying',
  sports_3_room: 'olympe_official_sports',
};
/** Room, and level of this room, where the sponsors can be received. */
export const ROOM_SPONSORS = 'conference_room';
export const LEVEL_SPONSORS = 2;
/** Room of Narcisse, whose activities depend on the ending. */
export const ROOM_SECRETS = 'secret_affairs_room';
/** Sports displayed on the portrait of an athlete, one in each corner. */
export const MAX_PINNED_SPORTS = 4;
/** Building where the athletes are automatically trained. */
export const ROOM_CENTER = 'training_center';
/** Dialogs introducing the next levels of a room, with the first level concerned. */
export const DIALOGS_UNLOCKING_ROOM_LEVELS: Record<string, [number, string]> = {
  conference_room: [2, 'narcisse_sponsors'],
};
/** Activities performed by Diana in the massage room. */
export const MASSAGES = ['massage', 'therapeutic_massage', 'reeducation_1', 'reeducation_2'];
