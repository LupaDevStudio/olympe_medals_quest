/** FIGHT: rivals, rounds and results. */
import { Athlete } from './athlete';
import {
  COUNTRIES_STRENGTH, COUNTRY_ENEMY, COUNTRY_NAME, FACTORS_RIVALS_FIRST_EDITIONS,
  FACTOR_RIVALS_DIFFICULTY, FACTOR_RIVALS_ENDLESS, FATIGUE_FIGHT, LEVELS_RIVALS_FIGHT, MAX_XP,
  NUMBER_RIVALS, RATIO_REPUTATION_POSITION, REPUTATION_FIGHT, REWARD_FIGHT, TYPES_MEDALS,
  YEARS_BETWEEN_EDITIONS,
} from './constants';
import { SPORTS } from './data';
import type { Game } from './game';
import { generateRival } from './generation';
import { addOnce, clamp, copyData, count, range, round, sum } from './math';
import { launchNewPhase } from './phases';
import { chooseWeighted, gauss, random, sample, uniform } from './random';
import type { Champion, ChampionMedal, TacticId } from './types';

/* Rounds */

export const NUMBER_ROUNDS = 3;
type Tactic = { bonus: number; deviation: number; effort: number; injury: number };
/** The deviation of a whole event with balanced rounds is about 5 %. */
export const TACTICS: Record<TacticId, Tactic> = {
  careful: { bonus: -0.03, deviation: 0.04, effort: -1, injury: 0 },
  balanced: { bonus: 0, deviation: 0.085, effort: 0, injury: 0 },
  risky: { bonus: 0.05, deviation: 0.14, effort: 1, injury: 0.04 },
};
export const TACTICS_IDS = Object.keys(TACTICS) as TacticId[];
const WEIGHTS_TACTICS_RIVALS = [0.25, 0.5, 0.25];
const MAX_EFFORT = 2;
/** Performance lost for each level of effort during the next rounds. */
const EFFORT_PERFORMANCE_FACTOR = 0.04;
const INJURY_PERFORMANCE_FACTOR = 0.2;
/** Points displayed for a perfect round. */
const MAX_POINTS_ROUND = 1000;

/* First FIGHT */

/** Worst position of our best athlete after each round. */
const MAX_POSITIONS_FIRST_FIGHT = [5, 4, 3];
const NUMBER_DRAWS_FIRST_FIGHT = 50;
/** Performance of our athlete compared to the third rival, at least. */
const MIN_LEVEL_FIRST_FIGHT = 1.05;

/* Recurring rivals */

const NUMBER_CHAMPIONS = 2;
const AGE_CHAMPION_PROGRESS = 28;
const AGE_CHAMPION_DECLINE = 32;
const AGE_CHAMPION_RETIREMENT = 38;

/* Scouting */

const DIALOG_SCOUTING = 'narcisse_scouting';
export const PRICE_SCOUTING: Record<number, number> = { 1: 3000, 2: 10000, 3: 25000 };
const NUMBER_SIMULATIONS = 300;

const NUMBER_MEDALS = Object.keys(TYPES_MEDALS).length;

/* Rivals */

/** Choose the rivals of each sport: the champions of the last edition, then new ones. */
export function prepareRivals(game: Game): void {
  for (const sportId of game.unlockedSports.filter(id => !(id in game.fightRivals))) {
    const rivals = (game.champions[sportId] ?? []).map(
      champion => new Athlete(copyData(champion.athlete)));
    const usedCountries = rivals.map(rival => rival.nationality);
    const otherCountries = Object.keys(COUNTRIES_STRENGTH).filter(
      id => !usedCountries.includes(id));
    for (const country of sample(otherCountries, NUMBER_RIVALS - rivals.length)) {
      rivals.push(generateRival(game, country, sportId));
    }
    for (const rival of rivals) {
      const { nationality } = rival;
      game.countries[nationality] ??= { id: nationality, team: [] };
      game.countries[nationality].team.push(rival);
    }
    game.fightRivals[sportId] = rivals.map(rival => rival.id);
  }
}

/** Rivals taking part in an event, less numerous if there are several athletes of the user. */
export function getRivals(game: Game, sportId: string): Athlete[] {
  const numberPlaces = NUMBER_RIVALS + 1 - game.selectedAthletesSummer[sportId].length;
  return (game.fightRivals[sportId] ?? []).slice(0, numberPlaces).map(
    id => game.getAthlete(id)!);
}

export function getChampionMedals(game: Game, sportId: string, athleteId: string): ChampionMedal[] {
  return (game.champions[sportId] ?? []).find(
    champion => champion.athlete.id === athleteId)?.medals ?? [];
}

function getRivalsFactor(game: Game): number {
  const numberEditions = game.ending === '' ? 0 : game.currentEdition - game.endingEdition;
  return FACTOR_RIVALS_DIFFICULTY[game.difficulty] * (1 + FACTOR_RIVALS_ENDLESS * numberEditions);
}

/** Remember the best rivals of an event, who will come back during the next edition. */
function updateChampions(game: Game, sportId: string, ranking: string[]): void {
  const champions: Champion[] = [];
  const { category, stats } = SPORTS[sportId];
  const [minimum, maximum] = LEVELS_RIVALS_FIGHT[category];
  for (const [index, athleteId] of ranking.entries()) {
    if (champions.length === NUMBER_CHAMPIONS) {
      break;
    }
    const rival = game.getAthlete(athleteId);
    if (rival === null || rival.nationality === COUNTRY_NAME) {
      continue;
    }
    const medals = [...getChampionMedals(game, sportId, athleteId)];
    const type = TYPES_MEDALS[index + 1];
    if (type !== undefined) {
      medals.push({ edition: game.currentEdition, type });
    }

    rival.age += YEARS_BETWEEN_EDITIONS;
    if (rival.age >= AGE_CHAMPION_RETIREMENT) {
      continue;
    }
    // The young champions become stronger, and the old ones begin to decline
    let { points } = rival.sports[sportId];
    if (rival.age <= AGE_CHAMPION_PROGRESS) {
      points *= 1.1;
    } else if (rival.age > AGE_CHAMPION_DECLINE) {
      points *= 0.9;
    }
    // A champion stays among the best athletes of the world
    const strength = MAX_XP * COUNTRIES_STRENGTH[rival.nationality] * getRivalsFactor(game) *
      game.getPrestigeFactor(sportId) *
      (FACTORS_RIVALS_FIRST_EDITIONS[game.currentEdition + 1] ?? 1);
    points = Math.min(
      Math.max(points, strength * uniform((minimum + maximum) / 2, maximum)),
      1.1 * strength * maximum, MAX_XP);
    rival.sports[sportId].points = round(points, 2);
    for (const stat of stats) {
      rival.stats[stat].points = round(points, 2);
    }
    champions.push({ athlete: rival.export(), medals });
  }
  game.champions[sportId] = champions;
}

/** Weaken the rivals of the first FIGHT, so that the user can win a medal. */
function getFirstFightFactor(game: Game, sportId: string, athletes: Athlete[]): number {
  if (game.currentEdition !== 1 || athletes.length === 0) {
    return 1;
  }
  const getPerformance = (athlete: Athlete) => athlete.computePerformance(sportId, false);
  const performances = getRivals(game, sportId).map(getPerformance)
    .sort((first, second) => second - first);
  return Math.min(1, Math.max(...athletes.map(getPerformance)) /
    (MIN_LEVEL_FIRST_FIGHT * performances[NUMBER_MEDALS - 1]));
}

/* Scouting */

export function isScoutingUnlocked(game: Game): boolean {
  return game.seenDialogs.includes(DIALOG_SCOUTING);
}

export function canScout(game: Game, sportId: string): boolean {
  return isScoutingUnlocked(game) && !game.scoutedSports.includes(sportId) &&
    game.money - game.computeSelectionPrice() >= PRICE_SCOUTING[SPORTS[sportId].category];
}

export function scoutSport(game: Game, sportId: string): void {
  if (canScout(game, sportId)) {
    game.money -= PRICE_SCOUTING[SPORTS[sportId].category];
    game.scoutedSports.push(sportId);
  }
}

/** Estimate the probabilities to win a medal, and to win the gold one. */
export function estimateProbabilities(
  game: Game, sportId: string, athlete: Athlete,
): { medal: number; gold: number } {
  const factor = (1 - game.rivalsMalus) * getFirstFightFactor(game, sportId, [athlete]);
  const rivals = getRivals(game, sportId);
  const positions = range(NUMBER_SIMULATIONS).map(() => {
    const performance = athlete.computePerformance(sportId);
    return 1 + count(
      rivals, rival => rival.computePerformance(sportId) * factor > performance);
  });
  return {
    medal: count(positions, position => position <= NUMBER_MEDALS) / NUMBER_SIMULATIONS,
    gold: count(positions, position => position === 1) / NUMBER_SIMULATIONS,
  };
}

/* Inscriptions */

/** Register each athlete in the best possible event, and get the number of new inscriptions. */
export function selectBestAthletes(game: Game): number {
  const selectedIds = new Set(Object.values(game.selectedAthletesSummer).flat());
  const choices = game.team.flatMap(athlete => game.unlockedSports
    .filter(sportId => sportId in athlete.sports)
    .map(sportId => ({ athlete, sportId, points: athlete.sports[sportId].points })))
    .sort((first, second) => second.points - first.points);
  let numberAthletes = 0;
  for (const { athlete, sportId } of choices) {
    if (!selectedIds.has(athlete.id) && game.canSelectAthlete(athlete, sportId)) {
      game.toggleSelection(athlete.id, sportId);
      selectedIds.add(athlete.id);
      numberAthletes += 1;
    }
  }
  return numberAthletes;
}

/* Events */

/** Pay the inscriptions and prepare all the events. */
export function startFight(game: Game): void {
  // The FIGHT has already begun
  if (game.isFightStarted || game.hasFightResults) {
    return;
  }
  game.money -= game.computeSelectionPrice();
  prepareRivals(game);
  for (const sportId of game.unlockedSports) {
    const selectedIds = game.selectedAthletesSummer[sportId];
    const participants = [...selectedIds, ...getRivals(game, sportId).map(rival => rival.id)];
    game.fightState[sportId] = {
      rounds: [],
      efforts: Object.fromEntries(participants.map(id => [id, 0])),
      injured: [],
      rivals_factor: getFirstFightFactor(
        game, sportId, selectedIds.map(id => game.getAthlete(id)!)),
    };
    // The other events take place without the user
    if (selectedIds.length === 0) {
      finishEvent(game, sportId);
    }
  }
}

export function isEventFinished(game: Game, sportId: string): boolean {
  return sportId in game.fightResults;
}

/** First sport whose event is not finished. */
export function getNextEvent(game: Game): string | null {
  return Object.keys(game.fightState).find(id => !isEventFinished(game, id)) ?? null;
}

export function isFightFinished(game: Game): boolean {
  return game.hasFightResults && getNextEvent(game) === null;
}

export type RankedAthlete = { athlete: Athlete; points: number };

/** Provisional ranking of an event, with the total of points of each athlete. */
export function getRanking(game: Game, sportId: string): RankedAthlete[] {
  const { rounds, efforts } = game.fightState[sportId];
  return Object.keys(efforts)
    .map(id => ({ athlete: game.getAthlete(id)!, points: sum(rounds.map(round_ => round_[id])) }))
    .sort((first, second) => second.points - first.points);
}

function computeScore(game: Game, sportId: string, athlete: Athlete, tacticId: TacticId): number {
  const state = game.fightState[sportId];
  const tactic = TACTICS[tacticId];
  let performance = athlete.computePerformance(sportId, false);
  performance *= 1 + tactic.bonus;
  performance *= 1 - EFFORT_PERFORMANCE_FACTOR * state.efforts[athlete.id];
  if (state.injured.includes(athlete.id)) {
    performance *= 1 - INJURY_PERFORMANCE_FACTOR;
  }
  if (athlete.nationality !== COUNTRY_NAME) {
    performance *= (1 - game.rivalsMalus) * (state.rivals_factor ?? 1);
  }
  performance *= gauss(1, tactic.deviation * athlete.getTraitFactor('deviation'));
  return Math.max(round(performance * MAX_POINTS_ROUND), 0);
}

type Tactics = Record<string, TacticId>;
type Draw = { scores: Record<string, number>; tactics: Tactics };

/** Draw the points of all the athletes, the rivals choosing their tactic randomly. */
function drawRound(game: Game, sportId: string, chosenTactics: Tactics): Draw {
  const draw: Draw = { scores: {}, tactics: {} };
  for (const id of Object.keys(game.fightState[sportId].efforts)) {
    const athlete = game.getAthlete(id)!;
    const tactic = athlete.nationality === COUNTRY_NAME
      ? chosenTactics[id] ?? 'balanced' : chooseWeighted(TACTICS_IDS, WEIGHTS_TACTICS_RIVALS);
    draw.tactics[id] = tactic;
    draw.scores[id] = computeScore(game, sportId, athlete, tactic);
  }
  return draw;
}

/** Draw a round of the first FIGHT, where our athlete always has a chance to win a medal. */
function drawFirstFightRound(game: Game, sportId: string, chosenTactics: Tactics): Draw {
  const state = game.fightState[sportId];
  const ids = Object.keys(state.efforts);
  const totals = Object.fromEntries(
    ids.map(id => [id, sum(state.rounds.map(scores => scores[id]))]));
  const maxPosition = MAX_POSITIONS_FIRST_FIGHT[state.rounds.length];
  for (;;) {
    for (let index = 0; index < NUMBER_DRAWS_FIRST_FIGHT; index++) {
      const draw = drawRound(game, sportId, chosenTactics);
      const bestTotal = Math.max(...game.selectedAthletesSummer[sportId].map(
        id => totals[id] + draw.scores[id]));
      if (1 + count(ids, id => totals[id] + draw.scores[id] > bestTotal) <= maxPosition) {
        return draw;
      }
    }
    // The rivals become slightly weaker if there is almost no chance
    state.rivals_factor = 0.97 * (state.rivals_factor ?? 1);
  }
}

/** Events of an athlete during the current FIGHT, before and after a given one. */
export function getOtherEvents(
  game: Game, sportId: string, athleteId: string,
): { previous: string[]; next: string[] } {
  const others = Object.keys(game.fightState).filter(
    id => id !== sportId && game.selectedAthletesSummer[id].includes(athleteId));
  return {
    previous: others.filter(id => isEventFinished(game, id)),
    next: others.filter(id => !isEventFinished(game, id)),
  };
}

/** Our athletes begin their next events as tired, or as injured, as they finish this one. */
function keepEfforts(game: Game, sportId: string): void {
  const { efforts, injured } = game.fightState[sportId];
  for (const athleteId of game.selectedAthletesSummer[sportId]) {
    for (const nextId of getOtherEvents(game, sportId, athleteId).next) {
      const nextState = game.fightState[nextId];
      nextState.efforts[athleteId] = efforts[athleteId];
      if (injured.includes(athleteId)) {
        addOnce(nextState.injured, [athleteId]);
      }
    }
  }
}

/** Play the next round, the tactic being balanced for the athletes who do not have any. */
export function playRound(game: Game, sportId: string, chosenTactics: Tactics = {}): void {
  if (isEventFinished(game, sportId)) {
    return;
  }
  const state = game.fightState[sportId];
  const isFirstFight =
    game.currentEdition === 1 && game.selectedAthletesSummer[sportId].length > 0;
  const { scores, tactics } =
    (isFirstFight ? drawFirstFightRound : drawRound)(game, sportId, chosenTactics);
  for (const [id, tactic] of Object.entries(tactics)) {
    const athlete = game.getAthlete(id)!;
    state.efforts[id] = Math.min(
      Math.max(state.efforts[id] + TACTICS[tactic].effort, 0), MAX_EFFORT);
    if (athlete.nationality === COUNTRY_NAME && game.unlockedModes.includes('injury') &&
        !state.injured.includes(id) &&
        random() < TACTICS[tactic].injury * athlete.injuryFactor) {
      state.injured.push(id);
    }
  }
  state.rounds.push(scores);
  if (state.rounds.length >= NUMBER_ROUNDS) {
    game.fightResults[sportId] = getRanking(game, sportId).map(({ athlete }) => athlete.id);
    keepEfforts(game, sportId);
  }
}

export function finishEvent(game: Game, sportId: string): void {
  while (!isEventFinished(game, sportId)) {
    playRound(game, sportId);
  }
}

/** Play all the events without any decision of the user. */
export function simulateFight(game: Game): void {
  startFight(game);
  for (const sportId of Object.keys(game.fightState)) {
    finishEvent(game, sportId);
  }
}

/* Results */

/** Count the results rewarded by an achievement, that the medals do not tell. */
function countSpecialResults(game: Game, sportId: string, ranking: string[]): void {
  const nationalities = ranking.map(id => game.getAthlete(id)!.nationality);
  if (nationalities[NUMBER_MEDALS] === COUNTRY_NAME) {
    game.increaseCounter('fourth_places');
  }
  // The enemy only cares about the official sports
  const podium = nationalities.slice(0, NUMBER_MEDALS);
  const ourPosition = podium.indexOf(COUNTRY_NAME);
  if (SPORTS[sportId].category === 3 && ourPosition >= 0 &&
      podium.slice(ourPosition).includes(COUNTRY_ENEMY)) {
    game.increaseCounter('enemy_beaten');
  }
}

/** Give the medals and the rewards, then go to the next trimester. */
export function finishFight(game: Game): void {
  if (!isFightFinished(game)) {
    return;
  }
  const edition = game.currentEdition;
  const participants = new Set<Athlete>();
  const rewards: number[] = [];
  for (const [sportId, ranking] of Object.entries(game.fightResults)) {
    const { category } = SPORTS[sportId];
    ranking.forEach((athleteId, index) => {
      const athlete = game.getAthlete(athleteId)!;
      if (athlete.nationality !== COUNTRY_NAME) {
        return;
      }
      participants.add(athlete);
      const type = TYPES_MEDALS[index + 1];
      if (type !== undefined) {
        game.winMedal(sportId, athleteId, type, edition);
        rewards.push(REWARD_FIGHT[category][type]);
        game.money += REWARD_FIGHT[category][type];
        athlete.addReputation(REPUTATION_FIGHT[category] * RATIO_REPUTATION_POSITION[index + 1]);
      }
    });
    countSpecialResults(game, sportId, ranking);
    updateChampions(game, sportId, ranking);
  }

  for (const athlete of participants) {
    athlete.fatigue = clamp(
      athlete.fatigue + FATIGUE_FIGHT * athlete.getTraitFactor('fatigue'));
  }
  const injuredIds = new Set(Object.values(game.fightState).flatMap(state => state.injured));
  game.numberFightParticipants = participants.size;

  // Prepare the next edition
  game.countries = {};
  game.fightResults = {};
  game.fightState = {};
  game.fightRivals = {};
  game.scoutedSports = [];
  game.rivalsMalus = 0;
  for (const sportId of Object.keys(game.selectedAthletesSummer)) {
    game.selectedAthletesSummer[sportId] = [];
  }
  launchNewPhase(game, true);

  // The rewards and the injuries of the FIGHT are part of the report of the new trimester
  if (rewards.length > 0) {
    game.trimesterReport.unshift({
      code: 'fight_rewards', parameters: { NUMBER: rewards.length, MONEY: sum(rewards) },
    });
  }
  for (const athlete of game.team) {
    if (injuredIds.has(athlete.id) && !athlete.isHurt) {
      game.hurtAthlete(athlete, 'injury');
    }
  }
}
