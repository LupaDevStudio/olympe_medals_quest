/** Vague chances of an athlete, so that the result is never known before the competition. */

export type Forecast = 'gold' | 'podium' | 'possible' | 'hard';

const MIN_GOLD = 0.6;
const MIN_PODIUM = 0.65;
const MIN_POSSIBLE = 0.25;

/** Best result that the user can hope for, from the probabilities of a podium and of the gold. */
export function getForecast(podium: number, gold: number): Forecast {
  if (gold >= MIN_GOLD) {
    return 'gold';
  }
  if (podium >= MIN_PODIUM) {
    return 'podium';
  }
  return podium >= MIN_POSSIBLE ? 'possible' : 'hard';
}
