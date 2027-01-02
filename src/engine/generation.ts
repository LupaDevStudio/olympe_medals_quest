/** Random generation of the athletes and of their rivals. */
import { Athlete } from './athlete';
import {
  COUNTRIES_STRENGTH, COUNTRY_NAME, FACTORS_RIVALS_FIRST_EDITIONS, FACTOR_RIVALS_DIFFICULTY,
  FACTOR_RIVALS_ENDLESS, LEARNING_RATE_DOUBLE_FLAME, LEARNING_RATE_FLAME, LEVELS_RIVALS_FIGHT,
  MAX_REPUTATION, MAX_XP, MIN_AGE_ATHLETE, MIN_LEVEL_ATHLETE, MIN_LEVEL_BI_SPECIALIST,
  MIN_LEVEL_SPECIALIST, STATS,
} from './constants';
import { FIRST_NAMES, NAMES, SPORTS, TRAITS } from './data';
import type { Game } from './game';
import { clamp, range, round } from './math';
import { choose, chooseWeighted, random, randomInteger, uniform } from './random';
import { generateLearningRate } from './skills';
import type { Difficulty, Gender, Skill, Skills, StatId } from './types';

type Profile = 'homogeneous' | 'specialist' | 'bi-specialist';

/** The first donations of Olympe depend on it: the coffers must be empty after two trimesters. */
const SALARY_FIRST_ATHLETE = 1200;

const MAX_AGE = 40;
/** Weights of each age from 18 to 40. */
const WEIGHTS_AGES = [
  3, 4, 4, 5, 5, 5, 4, 3.5, 3, 2.5, 2, 1.5, 1, 1, 1, 1, 1, 1, 0.75, 0.75, 0.5, 0.5, 0.25,
];

/** Fixed part, factor and exponent of the salaries. */
const SALARIES: Record<Difficulty, [number, number, number]> = {
  easy: [500, 7, 1.9],
  medium: [1000, 8, 2],
  difficult: [1500, 9, 2.1],
};
/** Price of a recruitment, compared to the salary. */
const RECRUIT_FACTORS: Record<Difficulty, number> = { easy: 8, medium: 10, difficult: 12 };
/** Random part of the prices, for the athletes above each level. */
const RECRUIT_MARGINS: [number, number][] = [[0.8, 1000], [0.6, 500], [0.4, 100], [0.2, 50]];

export function generateAge(): number {
  return chooseWeighted(
    range(MAX_AGE - MIN_AGE_ATHLETE + 1).map(index => MIN_AGE_ATHLETE + index), WEIGHTS_AGES);
}

export function computeSalary(athlete: Athlete, difficulty: Difficulty): number {
  const [fixedPart, factor, exponent] = SALARIES[difficulty];
  const salary = fixedPart + (factor * athlete.scoreForSalary) ** exponent * 1000;
  return Math.trunc(salary * athlete.getTraitFactor('salary'));
}

function generateRecruitPrice(salary: number, level: number, difficulty: Difficulty): number {
  const basePrice = salary * RECRUIT_FACTORS[difficulty];
  const [, factor] = RECRUIT_MARGINS.find(([minimum]) => level > minimum) ?? [0, 10];
  const price = basePrice + randomInteger(-50, 50) * factor;
  return Math.trunc(price <= 0 ? basePrice : price);
}

/** Reputation between 0 and 250 approximately, to avoid very high salaries at the beginning. */
function generateReputation(charm: number): number {
  const baseReputation = (0.25 * charm * MAX_REPUTATION) / MAX_XP;
  const variation = random() * MAX_REPUTATION * 0.05;
  const isBonus = randomInteger(0, 1) === 1;
  const reputation = isBonus ? baseReputation + variation : baseReputation - variation;
  return Math.min(Math.max(reputation, 0), MAX_REPUTATION);
}

/** Choose the points and the talents of an athlete according to the type of profile. */
function generateSkills(
  mainSport: string, secondSport: string | null, level: number, profile: Profile,
): { stats: Record<StatId, Skill>; sports: Skills } {
  const drawPoints = (minimum: number, maximum: number) =>
    round((random() * (maximum - minimum) + minimum) * MAX_XP, 3);
  const drawHomogeneous = () => drawPoints(
    Math.max(level - 1.5 * MIN_LEVEL_ATHLETE, 0), Math.min(level + 0.25 * MIN_LEVEL_ATHLETE, 1));
  const drawSpecialist = () => drawPoints(
    Math.max(level, 0), Math.min(level + 0.5 * MIN_LEVEL_ATHLETE, 1));
  const drawNeglected = () => drawPoints(
    Math.max(level - 2 * MIN_LEVEL_ATHLETE, 0), Math.min(level - MIN_LEVEL_ATHLETE, 1));

  // The talents are chosen before the points
  const sports: Skills = {
    [mainSport]: { points: 0, learning_rate: generateLearningRate(0.06, 0.25) },
  };
  if (secondSport !== null) {
    sports[secondSport] = { points: 0, learning_rate: generateLearningRate() };
  }
  sports[mainSport].points =
    profile === 'homogeneous' ? drawHomogeneous() : drawSpecialist();
  if (secondSport !== null) {
    const drawSecond = {
      'homogeneous': drawHomogeneous,
      'specialist': drawNeglected,
      'bi-specialist': drawSpecialist,
    }[profile];
    sports[secondSport].points = drawSecond();
  }

  const usefulStats = [
    ...SPORTS[mainSport].stats,
    ...(secondSport !== null && profile === 'bi-specialist' ? SPORTS[secondSport].stats : [])];
  const stats = Object.fromEntries(STATS.map(stat => {
    const learningRate = generateLearningRate();
    let draw = drawHomogeneous;
    if (profile !== 'homogeneous') {
      draw = usefulStats.includes(stat) ? drawSpecialist : drawNeglected;
    }
    return [stat, { points: draw(), learning_rate: learningRate }];
  })) as Record<StatId, Skill>;
  return { stats, sports };
}

type AthleteOptions = {
  age?: number;
  timeForRecruit?: number;
  recruitPrice?: number;
  salary?: number;
  maxLevel?: number;
  /** Chosen among the unlocked sports by default. */
  mainSport?: string;
  /** Chosen randomly by default, or `null` to only have one sport. */
  secondSport?: string | null;
  gender?: Gender;
  trait?: string;
  /** Best possible level, with talents and without any big weakness. */
  isProdigy?: boolean;
};

/** Create an athlete who can join the team. */
export function generateAthlete(game: Game, options: AthleteOptions = {}): Athlete {
  const { isProdigy = false } = options;
  const gender = options.gender ?? choose<Gender>(['male', 'female']);
  const firstName = choose(FIRST_NAMES[COUNTRY_NAME][gender]);
  const name = choose(NAMES[COUNTRY_NAME]);
  const age = options.age ?? generateAge();
  const timeForRecruit = options.timeForRecruit ?? randomInteger(2, 4);

  /* Level */

  const maxLevel = options.maxLevel ?? game.computeAverageLevel();
  const highest = Math.min(maxLevel, 1);
  const lowest = Math.max(MIN_LEVEL_ATHLETE, maxLevel - MIN_LEVEL_ATHLETE);
  let level = isProdigy ? highest : random() * (highest - lowest) + lowest;
  if (game.difficulty === 'easy') {
    level = Math.min(level * 1.05, 1);
  } else if (game.difficulty === 'difficult') {
    level *= 0.95;
  }

  const profiles: Profile[] = ['homogeneous'];
  if (level > MIN_LEVEL_SPECIALIST) {
    profiles.push('specialist');
  }
  if (level > MIN_LEVEL_BI_SPECIALIST) {
    profiles.push('bi-specialist');
  }
  const profile = isProdigy ? 'specialist' : choose(profiles);

  /* Skills */

  const mainSport = options.mainSport ?? choose(game.unlockedSports);
  const secondSport = options.secondSport !== undefined ? options.secondSport : choose(
    game.getSportsUntilCurrentCategory().filter(id => id !== mainSport));
  const { stats, sports } = generateSkills(mainSport, secondSport, level, profile);
  if (isProdigy) {
    sports[mainSport].learning_rate = LEARNING_RATE_DOUBLE_FLAME;
    for (const stat of SPORTS[mainSport].stats) {
      stats[stat].learning_rate = Math.max(stats[stat].learning_rate, LEARNING_RATE_FLAME);
    }
    // The other skills are not neglected, contrary to those of the specialists
    for (const stat of Object.values(stats)) {
      const minimum = MAX_XP * Math.max(level - uniform(0.1, 0.2), 0);
      stat.points = Math.max(stat.points, round(minimum, 3));
    }
  }

  /* Costs */

  const athlete = new Athlete({
    first_name: firstName,
    gender,
    name,
    age,
    time_for_recruit: timeForRecruit,
    reputation: generateReputation(stats.charm.points),
    stats,
    sports,
    trait: options.trait ?? choose(Object.keys(TRAITS)),
  });
  athlete.limitToPotential();
  athlete.salary = options.salary ?? computeSalary(athlete, game.difficulty);
  athlete.recruitPrice = options.recruitPrice ??
    generateRecruitPrice(athlete.salary, level, game.difficulty);
  return athlete;
}

/** Create the woman who begins the adventure with Phil. */
export function addFirstAthlete(game: Game, mainSport: string): void {
  const athlete = generateAthlete(game, {
    age: randomInteger(MIN_AGE_ATHLETE, 22),
    recruitPrice: 0,
    salary: SALARY_FIRST_ATHLETE,
    mainSport,
    secondSport: null,
    gender: 'female',
    // Revealed when the traits are introduced
    trait: '',
  });
  // Hector explains the flames with the skill needed by this sport, trained at the beginning
  const skill = athlete.stats[SPORTS[mainSport].stats[0]];
  skill.learning_rate = Math.max(skill.learning_rate, LEARNING_RATE_FLAME);
  game.updateRecrutableAthletes([athlete]);
  game.recruitAthlete(game.recrutableAthletes[0]);
  game.firstAthleteId = athlete.id;
}

/** Create a rival for the FIGHT. */
export function generateRival(game: Game, country: string, sportId: string): Athlete {
  const { category, stats: usefulStats } = SPORTS[sportId];
  let level = uniform(...LEVELS_RIVALS_FIGHT[category]);
  level *= COUNTRIES_STRENGTH[country] * FACTOR_RIVALS_DIFFICULTY[game.difficulty];
  level *= game.getPrestigeFactor(sportId);
  if (game.ending !== '') {
    level *= 1 + FACTOR_RIVALS_ENDLESS * (game.currentEdition - game.endingEdition);
  }
  level *= FACTORS_RIVALS_FIRST_EDITIONS[game.currentEdition] ?? 1;

  const points = clamp(level * MAX_XP, 0, MAX_XP);
  const stats = Object.fromEntries(STATS.map(stat => [
    stat, { points: usefulStats.includes(stat) ? points : points / 2, learning_rate: 1 }]));
  const gender = choose<Gender>(['male', 'female']);
  return new Athlete({
    first_name: choose(FIRST_NAMES[country][gender]),
    name: choose(NAMES[country]),
    gender,
    nationality: country,
    age: generateAge(),
    stats,
    sports: { [sportId]: { points, learning_rate: 1 } },
    trait: '',
  });
}
