/** Missions of Olympe and contracts of the sponsors. */
import { MAX_XP, POINTS_PER_RANK, YEARS_BETWEEN_EDITIONS } from './constants';
import { MAX_COMPLEX_LEVEL, SPONSORS, SPORTS_IDS } from './data';
import type { Game } from './game';
import { count, removeFrom, round, sum } from './math';
import { choose, randomInteger, sample, shuffle, uniform } from './random';
import { getRank } from './skills';
import type { Contract, Goal, Reward } from './types';
import { TEXT } from '../i18n/text';

/** Goals counted from the moment when they are given, contrary to the other ones. */
const CUMULATIVE_GOALS = ['medals', 'gold', 'podiums', 'interviews', 'rooms', 'sports'];
/** Reputation from which another goal would be almost impossible or already reached. */
const MAX_REPUTATION_GOAL = 900;
/** Number of athletes asked in the first sports complex. */
const SMALL_TEAM_SIZE = 3;

/* Missions of Olympe */

const NUMBER_OBJECTIVES = 3;
/** Rewards multiplied by the level of the sports complex. */
const REWARD_OBJECTIVE = 15000;
const REWARD_ALL_OBJECTIVES = 30000;

/* Sponsors */

export const MAX_CONTRACTS = 2;
const NUMBER_SPONSOR_OFFERS = 3;
/** Minimum and maximum advances, multiplied by the level of the sports complex. */
const ADVANCE_CONTRACT: [number, number] = [15000, 30000];
const RATIO_BONUS_CONTRACT = 1;
const RATIO_PENALTY_CONTRACT = 1.25;
/** The best rank asked for a skill, S. */
const MAX_SKILL_GOAL = MAX_XP - POINTS_PER_RANK;
/** Part of the advance given for each type of goal, some of them being much easier. */
const FACTORS_GOALS: Record<string, number> = {
  medals: 1.2,
  gold: 1.5,
  podiums: 0.8,
  interviews: 0.5,
  sports: 1,
  team_size: 0.4,
  money: 0.7,
  reputation: 0.8,
  skill_rank: 0.8,
};
/** Part of the athletes who should be on a podium at each season of competitions. */
const RATIO_PODIUMS = 0.2;
/** Minimum and maximum durations in trimesters. */
const DURATION_CONTRACT: [number, number] = [5, 8];
/** For the contracts about the podiums of the competitions. */
const MAX_SEASONS_CONTRACT = 2;

/* Goals */

type GoalType = {
  getValue: (game: Game) => number;
  isAvailable?: (game: Game) => boolean;
  /** Compute the target from the current value. */
  getTarget: (game: Game, value: number, difficulty: number, duration?: number) => number;
};

const getHighest = (values: number[]) => Math.trunc(Math.max(0, ...values));
const getReputation = (game: Game) =>
  getHighest(game.team.map(athlete => athlete.reputation));
const getBestSkill = (game: Game) => getHighest(
  game.team.flatMap(athlete => athlete.getSkills().map(([, skill]) => skill.points)));
const canInterview = (game: Game) => game.unlockedActivities.includes('interview');

const GOALS: Record<string, GoalType> = {
  medals: {
    getValue: game => game.medals.length,
    getTarget: game => Math.min(
      1 + game.getMedalsFromEdition(game.currentEdition - 1).length,
      3 * game.unlockedSports.length),
  },
  gold: {
    getValue: game => count(game.medals, medal => medal.type_medal === 'gold'),
    getTarget: () => 1,
  },
  podiums: {
    getValue: game => game.counters.podiums ?? 0,
    isAvailable: game => game.areCompetitionsUnlocked() &&
      game.getNumberCompetitionSeasons(game.getTrimestersBeforeFight()) > 0,
    getTarget: (game, _, difficulty, duration) => {
      // The competitions only take place once a year
      const numberSeasons = game.getNumberCompetitionSeasons(
        duration ?? game.getTrimestersBeforeFight());
      return Math.ceil(
        Math.max(RATIO_PODIUMS * game.team.length * difficulty, 1) * Math.max(numberSeasons, 1));
    },
  },
  interviews: {
    getValue: game => game.counters.interviews ?? 0,
    isAvailable: canInterview,
    getTarget: (game, _, difficulty) => Math.ceil(Math.max(3, game.team.length) * difficulty),
  },
  complex_level: {
    getValue: game => game.sportsComplex.level,
    isAvailable: game => game.isRoomIntroduced('sports_complex') &&
      game.sportsComplex.level < MAX_COMPLEX_LEVEL,
    getTarget: (_, value) => value + 1,
  },
  // Only in the old saves
  rooms: {
    getValue: game => game.sportsComplex.level +
      sum(Object.values(game.sportsComplex.roomsBought).map(room => room.level)),
    getTarget: (_, value) => value + 1,
  },
  sports: {
    getValue: game => game.unlockedSports.length,
    isAvailable: game => game.unlockedCharacters.includes('narcisse') &&
      game.unlockedSports.length < SPORTS_IDS.length,
    getTarget: () => 1,
  },
  team_size: {
    getValue: game => game.team.length,
    isAvailable: game => game.unlockedMenus.includes('recruit') &&
      game.team.length < game.maxAthletes,
    // A few athletes are enough at the beginning of the game, when the money is rare
    getTarget: (game, value, difficulty) => (game.sportsComplex.level === 1
      ? Math.max(value + 1, SMALL_TEAM_SIZE)
      : Math.min(value + 1 + Math.ceil(difficulty), game.maxAthletes)),
  },
  money: {
    getValue: game => game.money,
    // Round to the upper 50 000 elys
    getTarget: game =>
      50000 * (1 + Math.floor((Math.max(game.money, 50000) * 1.5) / 50000)),
  },
  reputation: {
    getValue: getReputation,
    isAvailable: game => canInterview(game) && getReputation(game) < MAX_REPUTATION_GOAL,
    getTarget: (_, value, difficulty) =>
      Math.min(50 * Math.ceil((value + 60 * difficulty) / 50), 950),
  },
  skill_rank: {
    getValue: getBestSkill,
    isAvailable: game => getBestSkill(game) < MAX_SKILL_GOAL,
    // Reach the next rank, or the one after if it is too close
    getTarget: (_, value, difficulty) => Math.min(
      POINTS_PER_RANK * Math.ceil((value + 5 * difficulty) / POINTS_PER_RANK), MAX_SKILL_GOAL),
  },
};

export function getGoalProgress(game: Game, goal: Goal): number {
  if (goal.done) {
    return goal.target;
  }
  const progress = GOALS[goal.type].getValue(game) - goal.baseline;
  return Math.min(Math.max(progress, 0), goal.target);
}

export function isGoalAvailable(game: Game, type: string): boolean {
  return GOALS[type].isAvailable?.(game) ?? true;
}

export function generateGoal(
  game: Game, type: string, difficulty = 1, duration?: number,
): Goal {
  const value = GOALS[type].getValue(game);
  return {
    type,
    target: Math.trunc(GOALS[type].getTarget(game, value, difficulty, duration)),
    baseline: CUMULATIVE_GOALS.includes(type) ? value : 0,
    done: false,
  };
}

function formatGoalValue(type: string, value: number): string {
  if (type === 'money') {
    return TEXT.addCurrency(TEXT.formatNumber(value));
  }
  if (type === 'skill_rank') {
    return getRank(value).rank;
  }
  return type === 'reputation' ? TEXT.formatFollowers(value) : String(value);
}

export function getGoalText({ type, target }: { type: string; target: number }): string {
  const texts = TEXT.data.goals[type];
  return (target === 1 && 'one' in texts ? texts.one : texts.text).replace(
    '@', formatGoalValue(type, target));
}

export function getGoalProgressText(game: Game, goal: Goal): string {
  if (goal.done) {
    return TEXT.data.goals.done;
  }
  return `${formatGoalValue(goal.type, getGoalProgress(game, goal))} / ` +
    formatGoalValue(goal.type, goal.target);
}

/* Rewards */

function addReward(game: Game, money: number, goal: Goal | null = null, sponsor = ''): void {
  game.pendingRewards.push({
    money, goal: goal === null ? null : { type: goal.type, target: goal.target }, sponsor,
  });
}

export const getRewardObjective = (game: Game) => REWARD_OBJECTIVE * game.sportsComplex.level;
export const getRewardAllObjectives = (game: Game) =>
  REWARD_ALL_OBJECTIVES * game.sportsComplex.level;

/** Give the rewards of the goals which have just been reached. */
export function checkGoals(game: Game): void {
  for (const objective of game.objectives) {
    if (objective.done || getGoalProgress(game, objective) < objective.target) {
      continue;
    }
    objective.done = true;
    addReward(game, getRewardObjective(game), objective);
    if (game.objectives.every(({ done }) => done)) {
      addReward(game, getRewardAllObjectives(game));
    }
  }
  for (const contract of [...game.contracts]) {
    if (getGoalProgress(game, contract) >= contract.target) {
      addReward(game, contract.bonus, contract, contract.sponsor);
      game.increaseCounter('contracts');
      removeFrom(game.contracts, contract);
    }
  }
}

export function getRewardText(reward: Reward): string {
  if (reward.goal === null) {
    return TEXT.data.objectives.all_missions;
  }
  const text = getGoalText(reward.goal);
  return reward.sponsor === '' ? text : SPONSORS[reward.sponsor].name + TEXT.colon + text;
}

/** Rewards waiting for the user, only from the sponsors or from Olympe if it is specified. */
export function getPendingRewards(game: Game, fromSponsors?: boolean): Reward[] {
  return game.pendingRewards.filter(
    reward => fromSponsors === undefined || (reward.sponsor !== '') === fromSponsors);
}

/** Give the money of the rewards to the user, and get its amount. */
export function claimRewards(game: Game, fromSponsors?: boolean): number {
  const rewards = getPendingRewards(game, fromSponsors);
  const money = sum(rewards.map(reward => reward.money));
  game.money += money;
  game.pendingRewards = game.pendingRewards.filter(reward => !rewards.includes(reward));
  return money;
}

/* Missions of Olympe */

/** Edition of the next FIGHT, which is not the current one anymore just after it. */
function getNextEdition(game: Game): number {
  const isFightOver = game.year % YEARS_BETWEEN_EDITIONS === 0 && game.trimester === 4;
  return game.currentEdition + Number(isFightOver);
}

export function generateObjectives(game: Game): void {
  const hasGold = game.medals.some(medal => medal.type_medal === 'gold');
  const firstType = hasGold ? choose(['medals', 'gold']) : 'medals';
  const otherTypes = [
    'podiums', 'interviews', 'complex_level', 'sports', 'team_size', 'money', 'reputation',
    'skill_rank'].filter(type => isGoalAvailable(game, type));
  game.objectives = [firstType, ...sample(otherTypes, NUMBER_OBJECTIVES - 1)].map(
    type => generateGoal(game, type, 2));
  game.objectivesEdition = getNextEdition(game);
}

export function updateObjectives(game: Game): void {
  if (game.objectives.length === 0) {
    return;
  }
  checkGoals(game);
  // The rooms were counted in the old saves
  if (isGoalAvailable(game, 'complex_level')) {
    game.objectives = game.objectives.map(objective =>
      (objective.type === 'rooms' && !objective.done
        ? generateGoal(game, 'complex_level') : objective));
  }
  if (game.objectivesEdition !== getNextEdition(game)) {
    game.addToReport('objectives_end', {
      NUMBER: count(game.objectives, objective => objective.done), TOTAL: game.objectives.length,
    });
    generateObjectives(game);
  }
}

/* Sponsors */

export function areSponsorsUnlocked(game: Game): boolean {
  return game.canReceiveSponsors() || game.contracts.length > 0 ||
    getPendingRewards(game, true).length > 0;
}

function generateOffer(game: Game, sponsorId: string, type: string): Contract {
  // The medals can only be won during the FIGHT
  let duration = type === 'medals'
    ? game.getTrimestersBeforeFight() + 1 : randomInteger(...DURATION_CONTRACT);
  let numberSeasons: number | undefined;
  // The competitions only take place once a year
  if (type === 'podiums') {
    numberSeasons = randomInteger(1, MAX_SEASONS_CONTRACT);
    duration = game.getTrimestersForSeasons(numberSeasons);
  }
  const goal = generateGoal(game, type, choose([1, 1.5]), duration);
  const advance = 1000 * round(
    (uniform(...ADVANCE_CONTRACT) * game.sportsComplex.level * FACTORS_GOALS[type]) / 1000);
  return {
    ...goal,
    sponsor: sponsorId,
    duration,
    advance,
    bonus: Math.trunc(advance * RATIO_BONUS_CONTRACT),
    penalty: Math.trunc(advance * RATIO_PENALTY_CONTRACT),
    ...(numberSeasons === undefined ? {} : { number_seasons: numberSeasons }),
  };
}

export function generateSponsorOffers(game: Game): void {
  const currentSponsors = game.contracts.map(contract => contract.sponsor);
  const sponsors = shuffle(Object.keys(SPONSORS).filter(id => !currentSponsors.includes(id)));
  game.sponsorOffers = [];
  // Two contracts with the same goal would be accomplished together
  const usedTypes = new Set(game.contracts.map(contract => contract.type));
  for (const sponsorId of sponsors) {
    const types = SPONSORS[sponsorId].goals.filter(
      type => !usedTypes.has(type) && isGoalAvailable(game, type));
    if (types.length === 0) {
      continue;
    }
    const type = choose(types);
    usedTypes.add(type);
    game.sponsorOffers.push(generateOffer(game, sponsorId, type));
    if (game.sponsorOffers.length === NUMBER_SPONSOR_OFFERS) {
      break;
    }
  }
}

export function canSignContract(game: Game): boolean {
  return game.contracts.length < MAX_CONTRACTS;
}

export function signContract(game: Game, offer: Contract): void {
  if (!canSignContract(game) || !game.sponsorOffers.includes(offer)) {
    return;
  }
  removeFrom(game.sponsorOffers, offer);
  const { duration = 0, ...contract } = offer;
  // The progress is counted from the signature
  if (CUMULATIVE_GOALS.includes(contract.type)) {
    contract.baseline = GOALS[contract.type].getValue(game);
  }
  contract.deadline = game.date + duration;
  game.contracts.push(contract);
  game.money += contract.advance;
}

/** Adapt the goals about the podiums to the dates of the competitions. */
export function updatePodiumGoals(game: Game): void {
  // The offers can be signed after the competitions of the year
  for (const offer of game.sponsorOffers) {
    if (offer.type === 'podiums') {
      offer.number_seasons ??= 1;
      offer.duration = game.getTrimestersForSeasons(offer.number_seasons);
    }
  }
  // In the old saves, the competitions took place at each trimester
  if ('competition_season' in game.counters) {
    return;
  }
  game.increaseCounter('competition_season');
  const goals: (Goal & Partial<Contract>)[] = [
    ...game.objectives, ...game.contracts, ...game.sponsorOffers];
  for (const goal of goals) {
    if (goal.type !== 'podiums' || goal.done) {
      continue;
    }
    let duration = goal.duration ?? game.getTrimestersBeforeFight();
    if (goal.deadline !== undefined) {
      goal.deadline = Math.max(goal.deadline, game.date + game.getTrimestersForSeasons(1));
      duration = goal.deadline - game.date;
    }
    const newGoal = generateGoal(game, 'podiums', 1.5, duration);
    goal.target = Math.min(goal.target, getGoalProgress(game, goal) + newGoal.target);
  }
}

export function updateContracts(game: Game): void {
  checkGoals(game);
  for (const contract of [...game.contracts]) {
    if (game.date >= contract.deadline!) {
      game.money -= contract.penalty;
      game.addToReport('contract_failed', {
        SPONSOR: SPONSORS[contract.sponsor].name, MONEY: contract.penalty,
      });
      removeFrom(game.contracts, contract);
    }
  }
  // The offers of the first year are created when the room of the sponsors is extended
  if (game.canReceiveSponsors() && game.trimester === 1) {
    generateSponsorOffers(game);
  }
}

export function getTimeLeftText(game: Game, contract: Contract): string {
  const timeLeft = contract.deadline! - game.date;
  const { time_left_one: one, time_left: several } = TEXT.data.objectives;
  return (timeLeft <= 1 ? one : several).replace('@', String(timeLeft));
}

/** Describe the contracts which will fail at the end of the trimester. */
export function getContractsWarnings(game: Game, finalMoney?: number): string[] {
  const texts = TEXT.data.planification;
  const contracts = game.contracts.filter(contract =>
    game.date + 1 >= contract.deadline! && getGoalProgress(game, contract) < contract.target);
  const warnings = contracts.map(contract => texts.warning_contract
    .replace('[SPONSOR]', SPONSORS[contract.sponsor].name)
    .replace('[GOAL]', getGoalProgressText(game, contract))
    .replace('[PENALTY]', TEXT.formatNumber(contract.penalty)));
  if (finalMoney !== undefined) {
    // A debt without the penalties is already announced
    const moneyWithPenalties = finalMoney - sum(contracts.map(contract => contract.penalty));
    if (moneyWithPenalties < 0 && finalMoney >= 0) {
      warnings.push(
        texts.warning_penalty_debt.replace('@', TEXT.formatNumber(moneyWithPenalties)));
    }
  }
  return warnings;
}

/** Create the first offers as soon as the room of the sponsors is ready. */
export function beginSponsors(game: Game): void {
  if (game.canReceiveSponsors() && !('sponsors' in game.counters)) {
    game.increaseCounter('sponsors');
    generateSponsorOffers(game);
    game.pendingGuides.push('sponsors');
  }
}

/** Types of goals known by the engine, checked by the tests. */
export const GOALS_TYPES = Object.keys(GOALS);
