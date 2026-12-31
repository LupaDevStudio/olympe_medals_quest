/**
 * Random draws of the game.
 *
 * All of them go through the same source, which the tests replace to always get the same story.
 */

type Source = () => number;

let source: Source = Math.random;

/** Change the source of random numbers, between 0 (included) and 1 (excluded). */
export function setRandomSource(newSource: Source = Math.random): void {
  source = newSource;
}

/** Create a source which always gives the same numbers for the same seed (mulberry32). */
export function createSeededSource(seed: number): Source {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let value = Math.imul(state ^ (state >>> 15), 1 | state);
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value;
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

export function random(): number {
  return source();
}

/** Draw an integer between two limits, both included. */
export function randomInteger(minimum: number, maximum: number): number {
  return minimum + Math.floor(source() * (maximum - minimum + 1));
}

export function uniform(minimum: number, maximum: number): number {
  return minimum + (maximum - minimum) * source();
}

export function choose<T>(list: readonly T[]): T {
  return list[Math.floor(source() * list.length)];
}

/** Choose an element, its probability being proportional to its weight. */
export function chooseWeighted<T>(list: readonly T[], weights: readonly number[]): T {
  const total = weights.reduce((sum, weight) => sum + weight, 0);
  const limit = source() * total;
  let cumulated = 0;
  for (let index = 0; index < list.length - 1; index++) {
    cumulated += weights[index];
    if (limit < cumulated) {
      return list[index];
    }
  }
  return list[list.length - 1];
}

/** Draw a number following a normal distribution. */
export function gauss(mean: number, deviation: number): number {
  const radius = Math.sqrt(-2 * Math.log(1 - source()));
  return mean + deviation * radius * Math.cos(2 * Math.PI * source());
}

/** Get the same elements in a random order, without modifying the list. */
export function shuffle<T>(list: readonly T[]): T[] {
  const shuffled = [...list];
  for (let index = shuffled.length - 1; index > 0; index--) {
    const other = Math.floor(source() * (index + 1));
    [shuffled[index], shuffled[other]] = [shuffled[other], shuffled[index]];
  }
  return shuffled;
}

/** Choose several different elements. */
export function sample<T>(list: readonly T[], number: number): T[] {
  return shuffle(list).slice(0, number);
}

/** Version of the UUID of the athletes, the ones of the version 1.1.3 and before having a 4. */
export const ID_VERSION = '8';

/** Create a unique id, with the format of a UUID. */
export function generateId(): string {
  return `xxxxxxxx-xxxx-${ID_VERSION}xxx-yxxx-xxxxxxxxxxxx`.replace(/[xy]/g, letter => {
    const digit = Math.floor(source() * 16);
    return (letter === 'x' ? digit : (digit % 4) + 8).toString(16);
  });
}
