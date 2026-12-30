/** Activities that the athletes can perform during a month or a trimester. */
import type { Athlete } from './athlete';
import {
  FACTORS_COMPETITIONS_FIRST_EDITIONS, FACTOR_RIVALS_DIFFICULTY, FACTOR_SPONSOR_REPUTATION,
  FACTOR_XP_FIRST_STAT_STAT, FACTOR_XP_SECOND_STAT_STAT, FACTOR_XP_SPORT_COMPETITION,
  FACTOR_XP_SPORT_SPORT, FACTOR_XP_STAT_JOB_1, FACTOR_XP_STAT_JOB_2, FACTOR_XP_STAT_SPORT,
  FACTOR_XP_STAT_STAT, LEVELS_RIVALS_FIGHT, MAX_GAIN_REPUTATION_INTERVIEW,
  LAST_RANK_JOBS, MAX_LEVEL_RIVALS_COMPETITION, MAX_REPUTATION, MAX_RIVALS_MALUS, MAX_XP,
  MIN_GAIN_REPUTATION_INTERVIEW, MIN_RANK_NEW_SPORT, NUMBER_RIVALS, POINTS_NEW_SPORT_PER_RANK,
  PROBABILITY_SCANDAL, RANKS, RATIOS_TRANSFER, RATIO_COMPETITION_FIGHT, RATIO_FAVOURITE,
  RATIO_REPUTATION_LOST_SCANDAL, RATIO_REPUTATION_POSITION, REPUTATION_COMPETITION,
  REPUTATION_LOST_DEFEAT, REWARD_COMPETITION, TIME_LOBBYING,
} from './constants';
import { ACTIVITIES_DATA, ActivityData, SPORTS, SPORTS_IDS } from './data';
import type { Game } from './game';
import { clamp, count, range, round, sum } from './math';
import { random, uniform } from './random';
import { computeGain, generateLearningRate, getRank } from './skills';
import type {
  ActivityCategory, AthleteState, CompetitionType, HealthType, Skill, SportCategory, StatId,
} from './types';

type Gains = Record<string, number>;

export class Activity {
  readonly id: string;
  readonly category: ActivityCategory;
  readonly effects: [string, number | string][];
  /** Whether the activity replaces the three months of the planning. */
  readonly allTrimester: boolean;
  readonly price: number;
  readonly gain: number;
  /** Points needed in the skill of a job. */
  readonly condition: number | null;
  readonly canBeDoneWhenIll: boolean;
  readonly canBeDoneWhenHurt: boolean;

  constructor(id: string, data: ActivityData, category = data.category) {
    this.id = id;
    this.category = category ?? ('' as ActivityCategory);
    this.effects = data.effects ?? [];
    this.allTrimester = data.all_trimester ?? false;
    this.price = data.price ?? 0;
    this.gain = data.gain ?? 0;
    this.condition = data.condition ?? null;
    this.canBeDoneWhenIll = data.can_be_done_when_ill ?? false;
    this.canBeDoneWhenHurt = data.can_be_done_when_hurt ?? false;
  }

  /** Type of health issue treated by the activity, if there is one. */
  get healedHealthType(): HealthType | null {
    const effect = this.effects.find(([name]) => name === 'illness' || name === 'injury');
    return effect === undefined ? null : (effect[0] as HealthType);
  }

  /** Number of trimesters of absence avoided by the activity, infinite if it heals completely. */
  get trimestersHealed(): number {
    const values = this.effects.map(([, value]) => value);
    return values.includes('heal_all') ? Infinity : Number(values.includes('heal_one_trimester'));
  }

  /** Check that the health and the skills of the athlete allow the activity. */
  canBePerformed(athlete: Athlete): boolean {
    if ((athlete.isIll && !this.canBeDoneWhenIll) ||
        (athlete.isInjured && !this.canBeDoneWhenHurt)) {
      return false;
    }
    // The healing activities are useless for the athletes who do not need them
    const healed = this.healedHealthType;
    return !(healed === 'illness' && !athlete.isIll) &&
      !(healed === 'injury' && !athlete.isInjured);
  }

  /** Points won in each skill, the given number of activities being already performed. */
  getGainStats(_athlete: Athlete, _position: number): Gains {
    return {};
  }

  getGainSports(_athlete: Athlete, _position: number): Gains {
    return {};
  }

  /** Money won by the athlete. */
  getGain(_athlete: Athlete, _position: number): number {
    return 0;
  }

  getGainReputation(_athlete: Athlete): number {
    return 0;
  }

  private sumEffects(name: string): number {
    return sum(this.effects.filter(effect => effect[0] === name).map(effect => Number(effect[1])));
  }

  /** Variation of the fatigue, between -1 and 1. */
  getGainFatigue(athlete: Athlete): number {
    const gain = this.sumEffects('fatigue');
    // The canteen helps the athletes to be less tired
    return gain > 0 ? gain * athlete.fatigueFactor : gain;
  }

  /** Variation of the injury risk, between -1 and 1. */
  getGainInjuryRisk(): number {
    return this.sumEffects('injury_risk');
  }

  private applyHealthEffects(athlete: Athlete): void {
    for (const [name, value] of this.effects) {
      if ((name === 'illness' || name === 'injury') && athlete.healthType === name) {
        if (value === 'heal_one_trimester') {
          athlete.reduceTimeAbsent();
        } else if (value === 'heal_all') {
          athlete.heal();
        }
      }
    }
  }

  /**
   * Apply all the consequences of the activity on the athlete.
   *
   * The activities of the planning are applied one after the other, thus the current state of the
   * athlete already includes the effects of the previous ones.
   */
  apply(athlete: Athlete, _game: Game): void {
    // Compute all the gains before applying them since they depend on the fatigue
    const gainStats = this.getGainStats(athlete, 0);
    const gainSports = this.getGainSports(athlete, 0);
    const gainReputation = this.getGainReputation(athlete);

    for (const [stat, points] of Object.entries(gainStats)) {
      athlete.addPointsStat(stat, points);
    }
    for (const [sportId, points] of Object.entries(gainSports)) {
      athlete.addPointsSport(sportId, points);
    }
    athlete.addReputation(gainReputation);
    athlete.fatigue = clamp(athlete.fatigue + this.getGainFatigue(athlete));
    athlete.injuryRisk = clamp(athlete.injuryRisk + this.getGainInjuryRisk());
    this.applyHealthEffects(athlete);
  }
}

/** Time of absence left at the end of the trimester, some trimesters being healed. */
export const getTimeAbsentLeft = (athlete: Athlete, trimestersHealed: number): number =>
  Math.max(0, athlete.health.time_absent - trimestersHealed - 1);

/** Compute the state of an athlete after the first activities of the planning. */
export function computeState(athlete: Athlete, numberActivities: number): AthleteState {
  const getPoints = (skills: Record<string, Skill>) =>
    Object.fromEntries(Object.entries(skills).map(([id, skill]) => [id, skill.points]));
  const state: AthleteState = {
    stats: getPoints(athlete.stats),
    sports: getPoints(athlete.sports),
    fatigue: athlete.fatigue,
    injury_risk: athlete.injuryRisk,
  };
  for (const position of range(numberActivities)) {
    const activity = ACTIVITIES[athlete.currentPlanning[position]];
    // An activity lasting all the trimester is performed only once
    if (activity.allTrimester && position > 0) {
      break;
    }
    const gains = [
      [state.stats, activity.getGainStats(athlete, position)],
      [state.sports, activity.getGainSports(athlete, position)],
    ];
    for (const [points, gainsSkills] of gains) {
      for (const [id, gain] of Object.entries(gainsSkills)) {
        if (id in points) {
          points[id] += athlete.limitGain(id, points[id], gain);
        }
      }
    }
    state.fatigue = clamp(state.fatigue + activity.getGainFatigue(athlete));
    state.injury_risk = clamp(state.injury_risk + activity.getGainInjuryRisk());
  }
  return state;
}

export class InterviewActivity extends Activity {
  constructor(id: string, data: ActivityData) {
    super(id, data, 'press');
  }

  getGainReputation(athlete: Athlete): number {
    const charm = athlete.stats.charm.points / MAX_XP;
    const gain = MIN_GAIN_REPUTATION_INTERVIEW +
      charm * (MAX_GAIN_REPUTATION_INTERVIEW - MIN_GAIN_REPUTATION_INTERVIEW);
    // The more the athlete is famous, the harder it is to become even more famous
    return round(gain * (1 - athlete.reputation / MAX_REPUTATION), 1);
  }

  apply(athlete: Athlete, game: Game): void {
    super.apply(athlete, game);
    game.increaseCounter('interviews');
  }
}

export class SponsorActivity extends Activity {
  constructor(id: string, data: ActivityData) {
    super(id, data, 'press');
  }

  getGain(athlete: Athlete): number {
    return Math.trunc(
      FACTOR_SPONSOR_REPUTATION * athlete.reputation * athlete.getTraitFactor('money'));
  }
}

export class JobActivity extends Activity {
  readonly level: number;
  /** Some jobs are not based on a skill. */
  readonly stat: StatId | null;

  constructor(id: string, data: ActivityData) {
    super(id, data, 'job');
    this.level = data.level_job ?? 1;
    this.stat = ['basic_job', 'best_job'].includes(id) ? null : (id.split('_')[0] as StatId);
  }

  canBePerformed(athlete: Athlete): boolean {
    return super.canBePerformed(athlete) && this.hasRequiredSkill(athlete);
  }

  hasRequiredSkill(athlete: Athlete): boolean {
    return this.stat === null || this.condition === null ||
      athlete.stats[this.stat].points >= this.condition;
  }

  getGain(athlete: Athlete, position: number): number {
    const factor = athlete.getTraitFactor('money');
    if (this.stat === null) {
      return Math.trunc(this.gain * factor);
    }
    const variablePart =
      (this.gain * computeState(athlete, position).stats[this.stat]) / MAX_XP;
    return Math.trunc((this.gain + variablePart) * factor);
  }

  getGainStats(athlete: Athlete, position: number): Gains {
    if (this.stat === null) {
      return {};
    }
    const state = computeState(athlete, position);
    return {
      [this.stat]: computeGain({
        points: state.stats[this.stat],
        factor: this.level === 1 ? FACTOR_XP_STAT_JOB_1 : FACTOR_XP_STAT_JOB_2,
        fatigue: state.fatigue,
        learningRate: athlete.stats[this.stat].learning_rate * athlete.experienceFactor,
        lastRank: LAST_RANK_JOBS,
      }),
    };
  }
}

/** Speech in favour of the sport which is being negotiated. */
export class TribuneActivity extends Activity {
  constructor(id: string, data: ActivityData) {
    super(id, data, 'press');
  }

  getResearchProgress(game: Game): number {
    const sportId = game.getResearchedSport();
    return sportId === null ? 0 : 1 / TIME_LOBBYING[SPORTS[sportId].category];
  }

  apply(athlete: Athlete, game: Game): void {
    super.apply(athlete, game);
    game.increaseCounter('interviews');
    game.progressInResearch(this.getResearchProgress(game));
  }
}

/** Activity organised by Narcisse, shady until Phil finds honest ones. */
export class SecretActivity extends Activity {
  readonly researchProgress: number;
  readonly rivalsMalus: number;
  readonly isHonest: boolean;

  constructor(id: string, data: ActivityData) {
    super(id, data, 'secrets');
    this.researchProgress = data.research_progress ?? 0;
    this.rivalsMalus = data.rivals_malus ?? 0;
    this.isHonest = data.is_honest ?? false;
  }

  apply(athlete: Athlete, game: Game): void {
    super.apply(athlete, game);
    game.progressInResearch(this.researchProgress);
    game.rivalsMalus = Math.min(game.rivalsMalus + this.rivalsMalus, MAX_RIVALS_MALUS);
    if (this.isHonest) {
      return;
    }
    game.hasCheated = true;

    // The press may discover what happened
    if (random() < PROBABILITY_SCANDAL) {
      const lostReputation = Math.trunc(athlete.reputation * RATIO_REPUTATION_LOST_SCANDAL);
      athlete.addReputation(-lostReputation);
      game.addToReport('scandal', { NAME: athlete.fullName, REPUTATION: lostReputation });
    }
  }
}

export class CompetitionActivity extends Activity {
  readonly type: CompetitionType;
  readonly sportId: string;
  readonly sportCategory: SportCategory;

  constructor(id: string, data: ActivityData, type: CompetitionType, sportId: string) {
    super(id, data, 'competition');
    this.type = type;
    this.sportId = sportId;
    this.sportCategory = SPORTS[sportId].category;
  }

  canBePerformed(athlete: Athlete): boolean {
    return super.canBePerformed(athlete) && this.sportId in athlete.sports;
  }

  getGainSports(athlete: Athlete, position: number): Gains {
    const state = computeState(athlete, position);
    return {
      [this.sportId]: computeGain({
        points: state.sports[this.sportId],
        factor: FACTOR_XP_SPORT_COMPETITION,
        fatigue: state.fatigue,
        learningRate: athlete.sports[this.sportId].learning_rate * athlete.experienceFactor,
      }),
    };
  }

  /** Minimum and maximum levels of the rivals, without the favourite. */
  getRivalsLevels(game: Game): [number, number] {
    const [minimum, maximum] = LEVELS_RIVALS_FIGHT[this.sportCategory];
    const factor = RATIO_COMPETITION_FIGHT[this.type][this.sportCategory]! *
      FACTOR_RIVALS_DIFFICULTY[game.difficulty] *
      (FACTORS_COMPETITIONS_FIRST_EDITIONS[game.currentEdition] ?? 1) *
      game.getTitleFactor(this.id);
    return [minimum * factor, maximum * factor];
  }

  /** Performance of the athlete and of the rivals, the last one being the favourite. */
  simulate(athlete: Athlete, game: Game): { performance: number; rivals: number[] } {
    const [minimum, maximum] = this.getRivalsLevels(game);
    const levels = range(NUMBER_RIVALS - 1).map(() => uniform(minimum, maximum));
    levels.push(uniform(maximum, maximum * RATIO_FAVOURITE));
    const performance = athlete.computePerformance(this.sportId);
    return {
      performance,
      rivals: levels.map(level => Math.min(level, MAX_LEVEL_RIVALS_COMPETITION)),
    };
  }

  /** Final position of the athlete in a new simulation, starting from 1. */
  getResult(athlete: Athlete, game: Game): number {
    const { performance, rivals } = this.simulate(athlete, game);
    return 1 + count(rivals, level => level > performance);
  }

  apply(athlete: Athlete, game: Game): void {
    const { performance, rivals } = this.simulate(athlete, game);
    const position = 1 + count(rivals, level => level > performance);
    super.apply(athlete, game);

    const money = REWARD_COMPETITION[this.type][this.sportCategory]![position] ?? 0;
    game.money += money;
    if (position in RATIO_REPUTATION_POSITION) {
      athlete.addReputation(
        REPUTATION_COMPETITION[this.type][this.sportCategory] *
          RATIO_REPUTATION_POSITION[position]);
      game.increaseCounter('podiums');
    } else {
      athlete.addReputation(-REPUTATION_LOST_DEFEAT);
    }
    if (position === 1) {
      game.winCompetition(this.id);
    }
    // The results are revealed with an animation
    game.competitionResults.push({
      activity_id: this.id,
      athlete_id: athlete.id,
      performance,
      rivals,
      position,
      money,
    });
  }
}

export class SportsActivity extends Activity {
  readonly level: number;
  readonly sportId: string;

  constructor(id: string, data: ActivityData, level: number, sportId: string) {
    super(id, data, 'sports');
    this.level = level;
    this.sportId = sportId;
  }

  canBePerformed(athlete: Athlete): boolean {
    return super.canBePerformed(athlete) && this.sportId in athlete.sports;
  }

  getGainSports(athlete: Athlete, position: number): Gains {
    const state = computeState(athlete, position);
    return {
      [this.sportId]: computeGain({
        points: state.sports[this.sportId],
        factor: FACTOR_XP_SPORT_SPORT,
        fatigue: state.fatigue,
        level: this.level,
        learningRate: athlete.sports[this.sportId].learning_rate * athlete.experienceFactor,
      }),
    };
  }

  getGainStats(athlete: Athlete, position: number): Gains {
    const state = computeState(athlete, position);
    return Object.fromEntries(SPORTS[this.sportId].stats.map(stat => [stat, computeGain({
      points: state.stats[stat],
      factor: FACTOR_XP_STAT_SPORT,
      fatigue: state.fatigue,
      level: this.level,
      learningRate: athlete.stats[stat].learning_rate * athlete.experienceFactor,
    })]));
  }
}

export class StatsActivity extends Activity {
  readonly level: number;
  readonly firstStat: StatId;
  readonly secondStat: StatId | null;

  constructor(id: string, data: ActivityData) {
    super(id, data, 'stats');
    // "stats_speed_2" or "stats_speed_strength"
    const [, firstStat, second] = id.split('_');
    const isLevel = /^\d+$/.test(second);
    this.firstStat = firstStat as StatId;
    this.secondStat = isLevel ? null : (second as StatId);
    this.level = isLevel ? Number(second) : 3;
  }

  getGainStats(athlete: Athlete, position: number): Gains {
    const state = computeState(athlete, position);
    const factors: [StatId, number][] = this.secondStat === null
      ? [[this.firstStat, FACTOR_XP_STAT_STAT]]
      : [
        [this.firstStat, FACTOR_XP_FIRST_STAT_STAT],
        [this.secondStat, FACTOR_XP_SECOND_STAT_STAT],
      ];
    return Object.fromEntries(factors.map(([stat, factor]) => [stat, computeGain({
      points: state.stats[stat],
      factor,
      fatigue: state.fatigue,
      level: this.level,
      learningRate: athlete.stats[stat].learning_rate * athlete.experienceFactor,
    })]));
  }
}

/** Activity allowing an athlete to learn another sport. */
export abstract class LearnSportActivity extends Activity {
  readonly sportId: string;

  constructor(id: string, data: ActivityData, sportId: string) {
    super(id, data, 'others');
    this.sportId = sportId;
  }

  canBePerformed(athlete: Athlete): boolean {
    return super.canBePerformed(athlete) && !(this.sportId in athlete.sports);
  }

  abstract getNewPoints(athlete: Athlete): number;

  apply(athlete: Athlete, game: Game): void {
    // The talent for the previous sports is not transferred
    athlete.sports[this.sportId] = {
      points: this.getNewPoints(athlete),
      learning_rate: generateLearningRate(),
    };
    game.addToReport('new_sport_learned', { NAME: athlete.fullName, SPORT: this.sportId });
    // Apply the fatigue and the injury risk
    super.apply(athlete, game);
  }
}

/** Learn a sport of the second or third level, from the ones which compose it. */
export class TransferSportActivity extends LearnSportActivity {
  canBePerformed(athlete: Athlete): boolean {
    return super.canBePerformed(athlete) &&
      SPORTS[this.sportId].requirements.some(sportId => sportId in athlete.sports);
  }

  getNewPoints(athlete: Athlete): number {
    const points = SPORTS[this.sportId].requirements
      .filter(sportId => sportId in athlete.sports)
      .map(sportId => athlete.sports[sportId].points)
      .sort((first, second) => second - first);
    return round(sum(points.map((value, index) => (RATIOS_TRANSFER[index] ?? 0) * value)), 3);
  }
}

/** Learn a sport of the first level, from the skills that it needs. */
export class StartNewSportActivity extends LearnSportActivity {
  getNewPoints(athlete: Athlete): number {
    const { stats } = SPORTS[this.sportId];
    // Nothing below the rank D, then the same number of points for each rank
    const points = stats.map(stat => POINTS_NEW_SPORT_PER_RANK * Math.max(
      RANKS.indexOf(getRank(athlete.stats[stat].points).rank) -
        RANKS.indexOf(MIN_RANK_NEW_SPORT) + 1, 0));
    return sum(points) / stats.length;
  }
}

/** Create the activity of each sport from its generic description. */
function createActivities(id: string, data: ActivityData): Activity[] {
  const getSports = (category: number) =>
    SPORTS_IDS.filter(sportId => SPORTS[sportId].category === category);

  if (id.includes('_job')) {
    return [new JobActivity(id, data)];
  }
  if (id === 'interview') {
    return [new InterviewActivity(id, data)];
  }
  if (id === 'sponsor') {
    return [new SponsorActivity(id, data)];
  }
  if (id === 'tribune') {
    return [new TribuneActivity(id, data)];
  }
  if (id.startsWith('secret_')) {
    return [new SecretActivity(id, data)];
  }
  if (id.startsWith('competition')) {
    // "competition_world_1"
    const [, type, category] = id.split('_');
    return getSports(Number(category)).map(sportId => new CompetitionActivity(
      `competition_${type}_${sportId}_${category}`, data, type as CompetitionType, sportId));
  }
  if (id.startsWith('sports_')) {
    // "sports_2_training_4"
    const [, category, , level] = id.split('_');
    return getSports(Number(category)).map(sportId => new SportsActivity(
      `sports_${category}_${sportId}_training_${level}`, data, Number(level), sportId));
  }
  if (id.startsWith('stats_')) {
    return [new StatsActivity(id, data)];
  }
  if (id === 'transfer_sport') {
    return SPORTS_IDS.filter(sportId => SPORTS[sportId].category > 1).map(
      sportId => new TransferSportActivity(`transfer_sport_${sportId}`, data, sportId));
  }
  if (id === 'start_new_sport') {
    // The other sports are learned with a transfer
    return getSports(1).map(
      sportId => new StartNewSportActivity(`start_new_sport_${sportId}`, data, sportId));
  }
  return [new Activity(id, data)];
}

export const ACTIVITIES: Record<string, Activity> = Object.fromEntries(
  Object.entries(ACTIVITIES_DATA)
    .flatMap(([id, data]) => createActivities(id, data))
    .map(activity => [activity.id, activity]));

/** Get the category of an activity, whose id can be generic. */
export function getActivityCategory(activityId: string): ActivityCategory {
  if (activityId in ACTIVITIES) {
    return ACTIVITIES[activityId].category;
  }
  if (activityId.includes('sports_')) {
    return 'sports';
  }
  return activityId.includes('competition_') ? 'competition' : 'others';
}
