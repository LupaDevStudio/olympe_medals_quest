/**
 * Types shared by the engine.
 *
 * The records written in the saves keep the names of the first version of the game, so that the
 * old saves can still be read.
 */

export type Difficulty = 'easy' | 'medium' | 'difficult';
export type Heritage = '' | 'subsidies' | 'experience' | 'network';
export type Ending = '' | 'olympe' | 'ariane';
export type Gender = 'male' | 'female';
export type MedalType = 'gold' | 'silver' | 'bronze';
export type HealthType = 'illness' | 'injury';
export type Mood = 'normal' | 'tired' | 'hurt';
export type StatId = 'strength' | 'speed' | 'technique' | 'precision' | 'charm';
export type SportCategory = 1 | 2 | 3;
export type CompetitionType = 'national' | 'continental' | 'world';
export type ActivityCategory =
  | 'sports' | 'stats' | 'press' | 'job' | 'secrets' | 'break' | 'competition' | 'others';
export type TacticId = 'careful' | 'balanced' | 'risky';

/** Element of a file or of a save. */
export type Data = Record<string, any>;

export type Skill = {
  points: number;
  learning_rate: number;
  /** Whether the athlete was a beginner in this sport, to reward the progress. */
  is_beginner?: boolean;
};
export type Skills = Record<string, Skill>;

export type Health = {
  is_hurt: boolean;
  type_injury: string;
  /** Number of trimesters. */
  time_absent: number;
};

export type AthleteState = {
  stats: Record<string, number>;
  sports: Record<string, number>;
  fatigue: number;
  injury_risk: number;
};

export type ReportEvent = { code: string; parameters: Data };

export type CompetitionResult = {
  activity_id: string;
  athlete_id: string;
  performance: number;
  /** Performances of the rivals, the last one being the favourite. */
  rivals: number[];
  position: number;
  money: number;
};

export type Favourite = { name: string; country: string; end_date: number };

export type Competition = {
  favourite?: Favourite;
  titles?: number;
  victories?: number;
  date?: number;
};

export type Goal = { type: string; target: number; baseline: number; done: boolean };

/** Offer of a sponsor, then contract once it is signed. */
export type Contract = Goal & {
  sponsor: string;
  advance: number;
  bonus: number;
  penalty: number;
  duration?: number;
  deadline?: number;
  number_seasons?: number;
};

export type Reward = {
  money: number;
  goal: { type: string; target: number } | null;
  sponsor: string;
};

export type CurrentDilemma = { id: string; athlete_id: string };

export type ChampionMedal = { edition: number; type: MedalType };
export type Champion = { athlete: Data; medals: ChampionMedal[] };

export type FightEvent = {
  /** Points of each athlete for each round. */
  rounds: Record<string, number>[];
  efforts: Record<string, number>;
  injured: string[];
  rivals_factor?: number;
};

export type NotificationData = { athlete_id: string; name_athlete: string };

/** Buildings which can choose the plannings of some athletes. */
export type AutomationId = 'agency' | 'center';
/** Trainings chosen by the training center: the cheapest useful ones, or the best ones. */
export type CenterMode = 'economy' | 'performance';
/** Money won and spent in a building during a trimester. */
export type AutomationBalance = { income: number; expenses: number; salaries: number };
