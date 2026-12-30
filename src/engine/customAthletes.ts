/** Athletes drawn and named by the user, who may want to join the team in all the games. */
import type { Appearance } from '../portraits/features';
import type { Athlete } from './athlete';
import type { Game } from './game';
import { choose, random } from './random';
import type { Gender } from './types';

export type CustomAthlete = {
  id: string;
  first_name: string;
  name: string;
  gender: Gender;
  appearance: Appearance;
};

export const MAX_CUSTOM_ATHLETES = 10;
/** The names have to be displayed in small spaces. */
export const MAX_LENGTH_NAME = 14;
/** Chance that one of them comes among the recruits of a trimester. */
const PROBABILITY_CUSTOM_ATHLETE = 0.25;

/** Keep only the characters which can be written with the font of the game. */
export const cleanName = (text: string): string => text
  .replace(/[^A-Za-zÀ-ÖØ-öø-ÿĀ-ž'’ -]/g, '').replace(/^[ '’-]+/, '').replace(/ {2,}/g, ' ')
  .slice(0, MAX_LENGTH_NAME);

/**
 * Choose the custom athlete who wants to join the team this trimester, if there is one.
 *
 * Nobody comes twice, unless the user has let the athlete go away without any answer.
 */
export function chooseCustomAthlete(
  game: Game, customAthletes: CustomAthlete[],
): CustomAthlete | undefined {
  const isWaiting = ({ id }: CustomAthlete) =>
    game.recrutableAthletes.some(({ customId }) => customId === id);
  const candidates = customAthletes.filter(
    custom => !game.metCustomAthletes.includes(custom.id) && !isWaiting(custom));
  return candidates.length > 0 && random() < PROBABILITY_CUSTOM_ATHLETE
    ? choose(candidates) : undefined;
}

/** Give the identity of a custom athlete to a recruit. */
export function customizeAthlete(athlete: Athlete, custom: CustomAthlete): void {
  athlete.customId = custom.id;
  athlete.firstName = custom.first_name;
  athlete.name = custom.name;
  athlete.gender = custom.gender;
  // The next changes do not concern the athletes who are already in a game
  athlete.appearance = { ...custom.appearance };
}
