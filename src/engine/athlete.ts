/** Athlete of the user, or rival. */
import type { Appearance } from '../portraits/features';
import { ACTIVITIES, Activity, computeState, LearnSportActivity } from './activities';
import {
  ACTIVITIES_PER_TRIMESTER, AGE_BEGIN_GROW_OLD, BASE_PROBABILITY_ILLNESS, COUNTRY_NAME,
  DEFAULT_HEALTH, FACTOR_PROBABILITY_INJURY, FATIGUE_PERFORMANCE_FACTOR,
  FATIGUE_PROBABILITY_ILLNESS, MAX_PINNED_SPORTS, MAX_REPUTATION, MAX_XP, MIN_FATIGUE_TIRED, MIN_PHYSICAL_POTENTIAL,
  MIN_PROBABILITY_INJURY_WARNING, OLD_ACTIVITIES, PHYSICAL_STATS, POINTS_LOST_INJURY, POTENTIAL_LOST_GROW_OLD,
  RANDOM_PERFORMANCE_DEVIATION, RATIO_REPUTATION_FORGOTTEN, STATS, WEIGHT_SPORT_PERFORMANCE,
  WEIGHT_STATS_PERFORMANCE,
} from './constants';
import { SPORTS, TRAITS } from './data';
import { clamp, crc32, maxBy, round, sum } from './math';
import { gauss, generateId } from './random';
import type {
  AthleteState, AutomationId, Data, Gender, Health, HealthType, Mood, Skill, Skills, StatId,
} from './types';

const REST: string[] = Array(ACTIVITIES_PER_TRIMESTER).fill('vacation');

export class Athlete {
  id: string;
  /** Id of the country. */
  nationality: string;
  name: string;
  firstName: string;
  gender: Gender;
  age: number;
  salary: number;
  recruitPrice: number;
  /** Number of trimesters before the athlete is not interested anymore. */
  timeForRecruit: number;
  fatigue: number;
  injuryRisk: number;
  health: Health;
  reputation: number;
  stats: Record<StatId, Skill>;
  sports: Skills;
  currentPlanning: string[];
  /** Usual planning, to restore after an absence or a competition. */
  previousPlanning: string[];
  /** Athlete created by the user, empty for the other ones, and face chosen by the user. */
  customId: string;
  appearance: Appearance | null;
  /** Sports displayed on the portrait, `null` for the best one only. */
  pinnedSports: string[] | null;
  /** Building choosing the plannings, `null` if it is the user. */
  automation: AutomationId | null;
  /** Sport practised in the training center. */
  centerSport: string;
  /** Id of the character trait, empty if the athlete does not have any. */
  trait: string;
  /** Bonus given by the rooms and the events, updated by the game. */
  fatigueFactor = 1;
  experienceFactor = 1;

  constructor(data: Data) {
    this.id = data.id ?? generateId();
    this.nationality = data.nationality ?? COUNTRY_NAME;
    this.name = data.name ?? '';
    this.firstName = data.first_name ?? '';
    this.gender = data.gender ?? '';
    this.age = data.age ?? 0;
    this.salary = data.salary ?? 0;
    this.recruitPrice = data.recruit_price ?? 0;
    this.timeForRecruit = data.time_for_recruit ?? 0;
    this.fatigue = data.fatigue ?? 0;
    this.injuryRisk = data.injury_risk ?? 0;
    this.health = data.health ?? { ...DEFAULT_HEALTH };
    this.reputation = data.reputation ?? 0;
    // Keep only the stats because some old saves also contain the sports here
    this.stats = Object.fromEntries(Object.entries(data.stats ?? {}).filter(
      ([id]) => STATS.includes(id as StatId))) as Record<StatId, Skill>;
    this.sports = data.sports ?? {};
    // The athletes of the old saves do not have any trait
    this.trait = data.trait ?? this.chooseTrait(Object.keys(TRAITS));

    this.currentPlanning = data.current_planning ?? [];
    // The user could save a planning in the version 1.1.2
    this.previousPlanning = data.previous_planning?.length > 0
      ? data.previous_planning : data.saved_planning ?? [];
    this.customId = data.custom_id ?? '';
    this.appearance = data.appearance ?? null;
    this.pinnedSports = data.pinned_sports ?? null;
    this.automation = data.automation ?? null;
    this.centerSport = data.center_sport ?? '';
    this.replaceActivities(ids => ids.map(id => OLD_ACTIVITIES[id] ?? id));
    if (this.currentPlanning.length !== ACTIVITIES_PER_TRIMESTER ||
        this.currentPlanning.some(id => !(id in ACTIVITIES))) {
      this.currentPlanning = this.generateDefaultPlanning();
    }
  }

  export(): Data {
    return {
      id: this.id,
      nationality: this.nationality,
      name: this.name,
      first_name: this.firstName,
      gender: this.gender,
      age: this.age,
      salary: this.salary,
      time_for_recruit: this.timeForRecruit,
      recruit_price: this.recruitPrice,
      fatigue: this.fatigue,
      injury_risk: this.injuryRisk,
      health: this.health,
      reputation: this.reputation,
      stats: this.stats,
      sports: this.sports,
      current_planning: this.currentPlanning,
      previous_planning: this.previousPlanning,
      custom_id: this.customId,
      appearance: this.appearance,
      pinned_sports: this.pinnedSports,
      automation: this.automation,
      center_sport: this.centerSport,
      trait: this.trait,
    };
  }

  /* Identity */

  get fullName(): string {
    return `${this.firstName} ${this.name}`;
  }

  /** State of the athlete, visible on the portrait. */
  get mood(): Mood {
    if (this.isHurt) {
      return 'hurt';
    }
    return this.fatigue >= MIN_FATIGUE_TIRED ? 'tired' : 'normal';
  }

  /** Choose a character trait, which is always the same for a given athlete. */
  chooseTrait(traits: string[]): string {
    return traits[crc32(this.id) % traits.length];
  }

  /** Multiplier caused by the trait, 1 if it does not concern this effect. */
  getTraitFactor(effect: string): number {
    return 1 + (TRAITS[this.trait]?.[effect] ?? 0);
  }

  /* Planning */

  /** Change the ids of the activities in all the plannings. */
  replaceActivities(replace: (ids: string[]) => string[]): void {
    this.currentPlanning = replace(this.currentPlanning);
    this.previousPlanning = replace(this.previousPlanning);
  }

  generateDefaultPlanning(): string[] {
    const [mainSport] = Object.keys(this.sports);
    if (this.isHurt || mainSport === undefined) {
      return [...REST];
    }
    const { category, stats } = SPORTS[mainSport];
    // The trainings of the other categories require to have bought a room
    const activityId = category === 1
      ? `sports_1_${mainSport}_training_1` : `stats_${stats[0]}_1`;
    return Array(ACTIVITIES_PER_TRIMESTER).fill(activityId);
  }

  /** Activities which are really performed, the ones of a whole trimester being unique. */
  getEffectivePlanning(): Activity[] {
    const activities = this.currentPlanning.map(id => ACTIVITIES[id]);
    return activities[0].allTrimester ? [activities[0]] : activities;
  }

  /** Remember the current planning if it can be repeated, unlike a competition or a treatment. */
  private rememberPlanning(): void {
    const isUsual = this.currentPlanning.map(id => ACTIVITIES[id]).every(activity =>
      activity.category !== 'competition' && !(activity instanceof LearnSportActivity) &&
      activity.healedHealthType === null);
    // The usual planning of the user is given back when the building stops choosing it
    if (!this.isHurt && isUsual && this.automation === null) {
      this.previousPlanning = [...this.currentPlanning];
    }
  }

  startAutomation(id: AutomationId): void {
    this.rememberPlanning();
    this.automation = id;
  }

  /** The default planning replaces an activity that lasted all the trimester. */
  changeActivity(
    position: number, activityId: string, defaultPlanning = this.generateDefaultPlanning(),
  ): void {
    if (ACTIVITIES[activityId].allTrimester) {
      this.rememberPlanning();
      this.currentPlanning = Array(ACTIVITIES_PER_TRIMESTER).fill(activityId);
      return;
    }
    const planning = [...ACTIVITIES[this.currentPlanning[0]].allTrimester
      ? defaultPlanning : this.currentPlanning];
    planning[position] = activityId;
    this.currentPlanning = planning;
  }

  /** Whether all the activities of the planning can still be performed. */
  canFollowPlanning(): boolean {
    return this.currentPlanning.every(id => ACTIVITIES[id].canBePerformed(this));
  }

  /** Virtual state of the athlete at the end of the trimester. */
  getStateAfterPlanning(): AthleteState {
    return computeState(this, ACTIVITIES_PER_TRIMESTER);
  }

  /** Money won during the trimester with the planning, once the salary has been paid. */
  getTrimesterMoney(): number {
    return this.getEffectivePlanning().reduce(
      (total, activity, position) =>
        total - activity.price + activity.getGain(this, position),
      -this.salary);
  }

  getTrimesterPriceActivities(): number {
    return sum(this.getEffectivePlanning().map(activity => activity.price));
  }

  /* Skills */

  /** Score between 0 and 1 with all the stats and the two best sports. */
  get globalScore(): number {
    const sports = Object.values(this.sports).map(sport => sport.points)
      .sort((first, second) => second - first);
    const points = [...Object.values(this.stats).map(stat => stat.points), ...sports.slice(0, 2)];
    return points.length === 0 ? 0 : sum(points) / (MAX_XP * points.length);
  }

  /** Half of this score depends on the reputation. */
  get scoreForSalary(): number {
    return 0.5 * this.globalScore + 0.5 * (this.reputation / MAX_REPUTATION);
  }

  private addPoints(skillId: string, skill: Skill, points: number): void {
    skill.points = clamp(
      skill.points + this.limitGain(skillId, skill.points, points), 0, MAX_XP);
  }

  addPointsStat(stat: string, points: number): void {
    this.addPoints(stat, this.stats[stat as StatId], points);
  }

  addPointsSport(sportId: string, points: number): void {
    this.addPoints(sportId, this.sports[sportId], points);
  }

  /** Best sport among some of them, or among all the ones of the athlete if there is not any. */
  getMainSport(sports: string[]): string {
    const all = Object.keys(this.sports);
    const possible = all.filter(id => sports.includes(id));
    return maxBy(possible.length > 0 ? possible : all, id => this.sports[id].points) ?? '';
  }

  /** Sports displayed on the portrait, only the best one by default. */
  getDisplayedSports(unlockedSports: string[]): string[] {
    if (this.pinnedSports !== null) {
      return this.pinnedSports.filter(id => id in this.sports);
    }
    const mainSport = this.getMainSport(unlockedSports);
    return mainSport === '' ? [] : [mainSport];
  }

  /** Pin a sport on the portrait or remove it. Returns false if there is no place left. */
  togglePinnedSport(sportId: string, unlockedSports: string[]): boolean {
    const displayed = this.getDisplayedSports(unlockedSports);
    const sports = displayed.includes(sportId)
      ? displayed.filter(id => id !== sportId) : [...displayed, sportId];
    if (sports.length > MAX_PINNED_SPORTS) {
      return false;
    }
    // The best sport alone is the default choice, which is updated with the progress
    const isDefault = sports.length === 1 && sports[0] === this.getMainSport(unlockedSports);
    this.pinnedSports = isDefault ? null : sports;
    return true;
  }

  /** Best sports, from the worst one to the best one. */
  getBestSports(number = 2): [string, Skill][] {
    return Object.entries(this.sports)
      .sort((first, second) => second[1].points - first[1].points)
      .slice(0, number)
      .reverse();
  }

  /** All the skills from the bottom to the top of a card, those of the main sport at the top. */
  getSkills(mainSport = ''): [string, Skill][] {
    const skills: [string, Skill][] = [
      ...Object.entries(this.stats).reverse(), ...Object.entries(this.sports)];
    if (!(mainSport in this.sports)) {
      return skills;
    }
    const priorities: string[] = [...[...SPORTS[mainSport].stats].reverse(), mainSport];
    return [
      ...skills.filter(([id]) => !priorities.includes(id)),
      ...priorities.map(id => skills.find(skill => skill[0] === id)!),
    ];
  }

  computePerformance(sportId: string, isRandom = true): number {
    const { stats } = SPORTS[sportId];
    const averageStats = sum(stats.map(stat => this.stats[stat].points)) / stats.length;
    let performance = (WEIGHT_SPORT_PERFORMANCE * this.sports[sportId].points +
      WEIGHT_STATS_PERFORMANCE * averageStats) / MAX_XP;
    performance *= 1 - FATIGUE_PERFORMANCE_FACTOR * this.fatigue;
    performance *= this.getTraitFactor('fight');
    return isRandom
      ? performance * gauss(1, RANDOM_PERFORMANCE_DEVIATION * this.getTraitFactor('deviation'))
      : performance;
  }

  /* Reputation */

  addReputation(reputation: number): void {
    const gain = reputation > 0 ? reputation * this.getTraitFactor('reputation') : reputation;
    this.reputation = clamp(this.reputation + gain, 0, MAX_REPUTATION);
  }

  /** Reputation after some activities, without changing the current one. */
  getVirtualReputation(activitiesIds: string[]): number {
    const initialReputation = this.reputation;
    activitiesIds.forEach((id, index) => {
      const activity = ACTIVITIES[id];
      // An activity lasting all the trimester is performed only once
      if (!activity.allTrimester || !activitiesIds.slice(0, index).includes(id)) {
        this.addReputation(activity.getGainReputation(this));
      }
    });
    const finalReputation = this.reputation;
    this.reputation = initialReputation;
    return finalReputation;
  }

  /* Health */

  /** Whether the athlete is unavailable, because of an illness or an injury. */
  get isHurt(): boolean {
    return this.health.is_hurt;
  }

  get healthType(): HealthType | null {
    return this.isHurt ? (this.health.type_injury.split('_')[0] as HealthType) : null;
  }

  get isIll(): boolean {
    return this.healthType === 'illness';
  }

  get isInjured(): boolean {
    return this.healthType === 'injury';
  }

  makeUnavailable(typeInjury: string, timeAbsent: number): void {
    this.rememberPlanning();
    this.health = { is_hurt: true, type_injury: typeInjury, time_absent: timeAbsent };
    // The planning is given back to the athlete once healed
    if (this.previousPlanning.length === 0 && this.automation === null) {
      this.previousPlanning = [...this.currentPlanning];
    }
    this.currentPlanning = this.generateDefaultPlanning();
  }

  heal(): void {
    this.health = { ...DEFAULT_HEALTH };
    if (this.automation !== null) {
      return;
    }
    const planning = this.previousPlanning;
    if (planning.length > 0 && planning.every(id => id in ACTIVITIES)) {
      this.currentPlanning = [...planning];
    }
    this.previousPlanning = [];
  }

  losePointsInjury(): void {
    for (const stat of Object.keys(this.stats)) {
      if (stat !== 'charm') {
        this.addPointsStat(stat, -POINTS_LOST_INJURY);
      }
    }
    for (const sportId of Object.keys(this.sports)) {
      this.addPointsSport(sportId, -POINTS_LOST_INJURY);
    }
  }

  reduceTimeAbsent(): void {
    if (this.isHurt) {
      this.health.time_absent -= 1;
      if (this.health.time_absent <= 0) {
        this.heal();
      }
    }
  }

  /** Multiplier of the injuries: some traits do not have any influence on the illnesses. */
  get injuryFactor(): number {
    return this.getTraitFactor('health_risk') * this.getTraitFactor('injury');
  }

  getProbabilityInjury(injuryRisk = this.injuryRisk, fatigue = this.fatigue): number {
    return injuryRisk * (0.5 + fatigue) * FACTOR_PROBABILITY_INJURY *
      this.injuryFactor;
  }

  isInjuryLikely(injuryRisk: number, fatigue: number): boolean {
    // Same rounding as the labels
    return round(this.getProbabilityInjury(injuryRisk, fatigue), 2) >=
      MIN_PROBABILITY_INJURY_WARNING;
  }

  getProbabilityIllness(fatigue = this.fatigue): number {
    return (BASE_PROBABILITY_ILLNESS + fatigue * FATIGUE_PROBABILITY_ILLNESS) *
      this.getTraitFactor('health_risk');
  }

  /* Age */

  /** Part of the maximum level that the athlete can reach, now or in several years. */
  getPhysicalPotential(years = 0): number {
    const yearsOverLimit = Math.max(this.age + years - AGE_BEGIN_GROW_OLD, 0);
    const lost = (POTENTIAL_LOST_GROW_OLD * yearsOverLimit * (yearsOverLimit + 1)) / 2;
    return Math.max(1 - lost, MIN_PHYSICAL_POTENTIAL);
  }

  getMaxPoints(skillId: string): number {
    return skillId in this.stats && !PHYSICAL_STATS.includes(skillId)
      ? MAX_XP : MAX_XP * this.getPhysicalPotential();
  }

  /** Reduce the gain in a skill, which can not exceed the potential of the athlete. */
  limitGain(skillId: string, points: number, gain: number): number {
    return Math.min(gain, Math.max(this.getMaxPoints(skillId) - points, 0));
  }

  limitToPotential(): void {
    for (const [id, skill] of [...Object.entries(this.stats), ...Object.entries(this.sports)]) {
      skill.points = Math.min(skill.points, this.getMaxPoints(id));
    }
  }

  growOld(): void {
    const ratio = this.getPhysicalPotential() / this.getPhysicalPotential(-1);
    for (const stat of PHYSICAL_STATS) {
      this.stats[stat as StatId].points *= ratio;
    }
    for (const sport of Object.values(this.sports)) {
      sport.points *= ratio;
    }
  }

  /** Consequences of the time, whatever the planning is. */
  finishTrimester(): void {
    // The public slowly forgets the athlete
    this.addReputation(-RATIO_REPUTATION_FORGOTTEN * this.reputation);
    this.reduceTimeAbsent();
  }
}
