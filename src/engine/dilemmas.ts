/** Decisions that the characters ask to the user. */
import { updateAchievements } from './achievements';
import type { Athlete } from './athlete';
import { MAX_RIVALS_MALUS, MIN_AGE_ATHLETE } from './constants';
import { DILEMMAS, DilemmaChoice } from './data';
import { checkConditions } from './events';
import type { Game } from './game';
import { generateAthlete } from './generation';
import { clamp, maxBy, round } from './math';
import { choose, random, randomInteger } from './random';
import { USER_DATA } from './userData';
import { TEXT } from '../i18n/text';

const YEAR_BEGIN_DILEMMAS = 5;
/** The probability increases with each trimester since the last dilemma. */
const PROBABILITY_DILEMMA = 0.35;
/** Number of trimesters before the same dilemma can occur again. */
const TIME_BETWEEN_SAME_DILEMMA = 16;
/** Effects displayed with a number of followers. */
const REPUTATION_EFFECTS = ['reputation', 'athlete_reputation'];
const PERCENTAGE_EFFECTS = [
  'fatigue', 'athlete_fatigue', 'experience_bonus', 'rivals_malus', 'research', 'athlete_salary'];

/* Choice of the dilemma */

function getPossibleAthletes(game: Game, dilemmaId: string): Athlete[] {
  const gender = DILEMMAS[dilemmaId].athlete_gender;
  return game.team.filter(athlete => gender === undefined || athlete.gender === gender);
}

export function isDilemmaPossible(game: Game, dilemmaId: string): boolean {
  const lastDate = game.dilemmasDates[dilemmaId];
  if (lastDate !== undefined && game.date - lastDate < TIME_BETWEEN_SAME_DILEMMA) {
    return false;
  }
  const { athlete, conditions } = DILEMMAS[dilemmaId];
  if (athlete !== undefined && getPossibleAthletes(game, dilemmaId).length === 0) {
    return false;
  }
  return checkConditions(game, conditions);
}

function getProbabilityDilemma(game: Game): number {
  const dates = Object.values(game.dilemmasDates);
  const lastDate = dates.length > 0 ? Math.max(...dates) : game.date - 2;
  return PROBABILITY_DILEMMA * Math.max(game.date - lastDate, 1);
}

/** Choose if a character asks something this trimester. */
export function chooseDilemma(game: Game): void {
  game.dilemma = null;
  if (game.year < YEAR_BEGIN_DILEMMAS || game.notificationsList.length > 0 ||
      game.isProtectedTrimester() || random() > getProbabilityDilemma(game)) {
    return;
  }
  const possibleDilemmas = Object.keys(DILEMMAS).filter(id => isDilemmaPossible(game, id));
  if (possibleDilemmas.length === 0) {
    return;
  }
  // Prefer those that the user has never seen during the game
  const newDilemmas = possibleDilemmas.filter(id => !(id in game.dilemmasDates));
  beginDilemma(game, choose(newDilemmas.length > 0 ? newDilemmas : possibleDilemmas));
}

export function beginDilemma(game: Game, dilemmaId: string): void {
  const athletes = getPossibleAthletes(game, dilemmaId);
  const mode = DILEMMAS[dilemmaId].athlete;
  let athleteId = '';
  if (mode === 'best') {
    athleteId = maxBy(athletes, athlete => athlete.globalScore)!.id;
  } else if (mode === 'random') {
    athleteId = choose(athletes).id;
  }
  game.dilemma = { id: dilemmaId, athlete_id: athleteId };
}

/** Whether the last place of the team is kept for the athlete proposed by the dilemma. */
export function isLastPlaceReserved(game: Game): boolean {
  return game.dilemma !== null &&
    (DILEMMAS[game.dilemma.id].conditions.place_in_team ?? false) &&
    game.team.length + 1 >= game.maxAthletes;
}

function getDilemmaAthlete(game: Game): Athlete | null {
  return game.dilemma === null ? null : game.getAthlete(game.dilemma.athlete_id);
}

/** Id of the dialog introducing a dilemma, or following one of its choices. */
export function getDilemmaDialog(dilemmaId: string, choiceIndex?: number, isSuccess = true): string {
  const choice = choiceIndex === undefined ? '' : `_${choiceIndex + 1}`;
  return `dilemma_${dilemmaId}${choice}${isSuccess ? '' : '_failure'}`;
}

/* Texts */

export function getDilemmaAthleteName(game: Game): string {
  return getDilemmaAthlete(game)?.fullName ?? '';
}

export function getChoiceLabel(game: Game, choiceIndex: number): string {
  return TEXT.data.dilemmas[game.dilemma!.id].choices[choiceIndex].replace(
    '[NAME]', getDilemmaAthleteName(game));
}

/** The amounts of money increase with the size of the team. */
function getAmount(game: Game, effectId: string, value: number): number {
  return effectId === 'money' ? Math.trunc(value * game.sportsComplex.level) : value;
}

export function getEffectsText(game: Game, effects: Record<string, number>): string {
  const texts = TEXT.data.dilemmas.effects;
  const list = Object.entries(effects).map(([id, baseValue]) => {
    const amount = getAmount(game, id, baseValue);
    const value = PERCENTAGE_EFFECTS.includes(id) ? round(100 * amount) : amount;
    const sign = value > 0 && id !== 'rivals_malus' ? '+' : '-';
    const number = REPUTATION_EFFECTS.includes(id)
      ? TEXT.formatFollowers(Math.abs(value)) : TEXT.formatNumber(Math.abs(value));
    return texts[id].replace('@', sign + number);
  });
  return list.length === 0 ? texts.nothing : list.join(', ');
}

/** Price of a choice, which is 0 if it is free or if the loss of money is uncertain. */
function getChoicePrice(game: Game, choice: DilemmaChoice): number {
  return choice.probability !== undefined
    ? 0 : Math.max(-getAmount(game, 'money', choice.effects.money ?? 0), 0);
}

export function canAffordChoice(game: Game, choice: DilemmaChoice): boolean {
  const price = getChoicePrice(game, choice);
  return price === 0 || price <= game.money;
}

export function getChoiceHelp(game: Game, choice: DilemmaChoice): string {
  const price = getChoicePrice(game, choice);
  if (price === 0) {
    return '';
  }
  const { price: affordable, price_too_high: tooHigh } = TEXT.data.dilemmas;
  return (canAffordChoice(game, choice) ? affordable : tooHigh).replace(
    '@', TEXT.formatNumber(price));
}

/* Effects */

function addTalentedRecruit(game: Game, bonus: number): void {
  const mainSport = choose(game.unlockedSports);
  game.team.push(generateAthlete(game, {
    maxLevel: game.computeAverageLevel() + bonus,
    mainSport,
    recruitPrice: 0,
    // The dialogs talk about a young woman
    gender: 'female',
    isProdigy: true,
    age: randomInteger(MIN_AGE_ATHLETE, 21),
  }));
  game.updateAthletesBonus();
}

type TeamEffect = (game: Game, value: number) => void;
const TEAM_EFFECTS: Record<string, TeamEffect> = {
  money: (game, value) => { game.money += value; },
  fatigue: (game, value) => game.team.forEach(athlete => {
    athlete.fatigue = clamp(athlete.fatigue + value);
  }),
  reputation: (game, value) => game.team.forEach(athlete => athlete.addReputation(value)),
  experience_bonus: (game, value) => {
    game.experienceBonus += value;
    game.updateAthletesBonus();
  },
  rivals_malus: (game, value) => {
    game.rivalsMalus = Math.min(game.rivalsMalus + value, MAX_RIVALS_MALUS);
  },
  cheating: game => { game.hasCheated = true; },
  research: (game, value) => game.progressInResearch(value),
  talent: addTalentedRecruit,
  ill_athlete: (game, value) => {
    const healthyAthletes = game.team.filter(athlete => !athlete.isHurt);
    if (healthyAthletes.length > 0) {
      game.hurtAthlete(choose(healthyAthletes), 'illness', value);
    }
  },
};

type AthleteEffect = (game: Game, athlete: Athlete, value: number) => void;
const ATHLETE_EFFECTS: Record<string, AthleteEffect> = {
  athlete_fatigue: (_, athlete, value) => { athlete.fatigue = clamp(athlete.fatigue + value); },
  athlete_reputation: (_, athlete, value) => athlete.addReputation(value),
  athlete_salary: (_, athlete, value) => {
    athlete.salary = Math.trunc(athlete.salary * (1 + value));
  },
  athlete_leaves: (game, athlete) => game.removeFromTeam(athlete, game.firedTeam),
};

function applyEffects(game: Game, effects: Record<string, number>, athlete: Athlete | null): void {
  for (const [id, baseValue] of Object.entries(effects)) {
    const value = getAmount(game, id, baseValue);
    if (id in TEAM_EFFECTS) {
      TEAM_EFFECTS[id](game, value);
    } else if (id in ATHLETE_EFFECTS) {
      if (athlete !== null && game.team.includes(athlete)) {
        ATHLETE_EFFECTS[id](game, athlete, value);
      }
    } else {
      throw new Error(`Unknown effect of dilemma: ${id}`);
    }
  }
}

/** Apply a choice, and get the dialog telling what happened with the description of the effects. */
export function solveDilemma(
  game: Game, choiceIndex: number,
): { dialogId: string; effectsText: string } {
  const { id } = game.dilemma!;
  const choice = DILEMMAS[id].choices[choiceIndex];
  const isSuccess = random() < (choice.probability ?? 1);
  const effects = isSuccess ? choice.effects : choice.failure ?? {};

  // The effects are described before being applied, since they can change the team
  const text = getEffectsText(game, effects);
  applyEffects(game, effects, getDilemmaAthlete(game));

  // The dialogs already seen can be skipped during the next games
  const dialogId = getDilemmaDialog(id, choiceIndex, isSuccess);
  USER_DATA.markDialogsAsSeen([getDilemmaDialog(id), dialogId]);
  game.dilemmasDates[id] = game.date;
  game.dilemma = null;
  updateAchievements(game);
  return { dialogId, effectsText: text.charAt(0).toUpperCase() + text.slice(1) };
}
