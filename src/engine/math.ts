/** Mathematical tools of the engine. */

/**
 * Round a number, the exact halves going to the even neighbour.
 *
 * The balance of the game depends on this rounding, which avoids any bias.
 */
export function round(value: number, decimals = 0): number {
  const factor = 10 ** decimals;
  // Only the multiples of a power of 1/2 can be exactly between two decimal numbers
  const isExact = Number.isInteger(value * 2 ** (decimals + 1));
  const scaled = value * factor;
  const floor = Math.floor(scaled);
  if (isExact && scaled - floor === 0.5) {
    return (floor % 2 === 0 ? floor : floor + 1) / factor;
  }
  return decimals === 0 ? Math.round(value) : Number(value.toFixed(decimals));
}

/** Force a value to stay between two limits, and remove the rounding errors. */
export function clamp(value: number, minimum = 0, maximum = 1): number {
  return round(Math.min(Math.max(value, minimum), maximum), 4);
}

/** Remainder which is always positive, contrary to the one of the operator `%`. */
export function modulo(value: number, divisor: number): number {
  return ((value % divisor) + divisor) % divisor;
}

export function sum(values: readonly number[]): number {
  return values.reduce((total, value) => total + value, 0);
}

export function count<T>(list: readonly T[], predicate: (element: T) => boolean): number {
  return list.filter(predicate).length;
}

/** Get the first element with the highest value. */
export function maxBy<T>(list: readonly T[], getValue: (element: T) => number): T | undefined {
  let best: T | undefined;
  let bestValue = -Infinity;
  for (const element of list) {
    const value = getValue(element);
    if (best === undefined || value > bestValue) {
      best = element;
      bestValue = value;
    }
  }
  return best;
}

/** Get the first element with the lowest value. */
export function minBy<T>(list: readonly T[], getValue: (element: T) => number): T | undefined {
  return maxBy(list, element => -getValue(element));
}

export function removeFrom<T>(list: T[], element: T): void {
  const index = list.indexOf(element);
  if (index >= 0) {
    list.splice(index, 1);
  }
}

export function addOnce<T>(list: T[], elements: readonly T[]): void {
  for (const element of elements) {
    if (!list.includes(element)) {
      list.push(element);
    }
  }
}

export function includesAll<T>(list: readonly T[], elements: readonly T[]): boolean {
  return elements.every(element => list.includes(element));
}

/** Copy data which only contain the types of JSON. */
export function copyData<T>(data: T): T {
  return JSON.parse(JSON.stringify(data)) as T;
}

export function range(start: number, end?: number, step = 1): number[] {
  const [first, limit] = end === undefined ? [0, start] : [start, end];
  return Array.from(
    { length: Math.max(0, Math.ceil((limit - first) / step)) }, (_, index) => first + index * step);
}

/** Checksum identical on all the platforms. */
export function crc32(text: string): number {
  let crc = 0xffffffff;
  for (let index = 0; index < text.length; index++) {
    // The ids only contain ASCII characters
    crc ^= text.charCodeAt(index);
    for (let bit = 0; bit < 8; bit++) {
      crc = crc & 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}

const COEFFICIENTS_CENTER = [
  [2.50908_09287_30122_6727e3, 3.34305_75583_58812_8105e4, 6.72657_70927_00870_0853e4,
    4.59219_53931_54987_1457e4, 1.37316_93765_50946_1125e4, 1.97159_09503_06551_4427e3,
    1.33141_66789_17843_7745e2, 3.38713_28727_96366_608],
  [5.22649_52788_52854_561e3, 2.87290_85735_72194_2674e4, 3.93078_95800_09271_061e4,
    2.12137_94301_58659_5867e4, 5.39419_60214_24751_1077e3, 6.87187_00749_20579_083e2,
    4.23133_30701_60091_1252e1, 1],
];
const COEFFICIENTS_MIDDLE = [
  [7.74545_01427_83414_07640e-4, 2.27238_44989_26918_45833e-2, 2.41780_72517_74506_11770e-1,
    1.27045_82524_52368_38258, 3.64784_83247_63204_60504, 5.76949_72214_60691_40550,
    4.63033_78461_56545_29590, 1.42343_71107_49683_57734],
  [1.05075_00716_44416_84324e-9, 5.47593_80849_95344_94600e-4, 1.51986_66563_61645_71966e-2,
    1.48103_97642_74800_74590e-1, 6.89767_33498_51000_04550e-1, 1.67638_48301_83803_84940,
    2.05319_16266_37758_82187, 1],
];

function divide([numerator, denominator]: number[][], value: number): number {
  const compute = (list: number[]) => list.reduce((total, factor) => total * value + factor, 0);
  return compute(numerator) / compute(denominator);
}

/**
 * Get the value which a normal distribution does not exceed with a given probability.
 *
 * Algorithm AS241 of Wichura, valid for the probabilities between 1e-10 and 1 - 1e-10.
 */
export function getNormalQuantile(probability: number, mean: number, deviation: number): number {
  const centered = probability - 0.5;
  if (Math.abs(centered) <= 0.425) {
    return mean + deviation * centered *
      divide(COEFFICIENTS_CENTER, 0.180625 - centered * centered);
  }
  const distance = Math.sqrt(-Math.log(centered <= 0 ? probability : 1 - probability));
  const value = divide(COEFFICIENTS_MIDDLE, distance - 1.6);
  return mean + deviation * (centered < 0 ? -value : value);
}
