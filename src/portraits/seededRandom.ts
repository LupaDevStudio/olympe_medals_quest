/**
 * Random generator of the portraits, identical to the one of Python (Mersenne Twister).
 *
 * The faces of the athletes only depend on their id. They were drawn in Python in the first
 * version of the game, and must not change in its saves.
 */

/* SHA-512, used to convert the id into numbers */

const MASK = (1n << 64n) - 1n;
const NUMBER_ROUNDS = 80;

function getFirstPrimes(number: number): bigint[] {
  const primes: bigint[] = [];
  for (let value = 2n; primes.length < number; value += 1n) {
    if (primes.every(prime => value % prime !== 0n)) {
      primes.push(value);
    }
  }
  return primes;
}

/** First 64 bits of the decimal part of a square root or of a cube root. */
function getRootDecimals(value: bigint, power: bigint): bigint {
  const target = value << (64n * power);
  let low = 0n;
  let high = value << 64n;
  while (low < high) {
    const middle = (low + high + 1n) >> 1n;
    if (middle ** power <= target) {
      low = middle;
    } else {
      high = middle - 1n;
    }
  }
  return low & MASK;
}

let constants: { initial: bigint[]; rounds: bigint[] } | null = null;

function getConstants() {
  if (constants === null) {
    const primes = getFirstPrimes(NUMBER_ROUNDS);
    constants = {
      initial: primes.slice(0, 8).map(prime => getRootDecimals(prime, 2n)),
      rounds: primes.map(prime => getRootDecimals(prime, 3n)),
    };
  }
  return constants;
}

const rotate = (value: bigint, shift: bigint) =>
  ((value >> shift) | (value << (64n - shift))) & MASK;

/** Digest of a short text, made of one block. */
export function computeSha512(text: string): number[] {
  const { initial, rounds } = getConstants();
  const bytes = [...text].map(letter => letter.charCodeAt(0));
  const block = [...bytes, 0x80, ...Array(127 - bytes.length).fill(0)];
  const size = 8 * bytes.length;
  block[126] = size >> 8;
  block[127] = size & 0xff;
  const words: bigint[] = [];
  for (let index = 0; index < 16; index++) {
    words.push(block.slice(8 * index, 8 * index + 8).reduce(
      (word, byte) => (word << 8n) | BigInt(byte), 0n));
  }
  for (let index = 16; index < NUMBER_ROUNDS; index++) {
    const first = words[index - 15];
    const second = words[index - 2];
    words.push((
      words[index - 16] + (rotate(first, 1n) ^ rotate(first, 8n) ^ (first >> 7n)) +
      words[index - 7] + (rotate(second, 19n) ^ rotate(second, 61n) ^ (second >> 6n))) & MASK);
  }
  let [a, b, c, d, e, f, g, h] = initial;
  for (let index = 0; index < NUMBER_ROUNDS; index++) {
    const first = h + (rotate(e, 14n) ^ rotate(e, 18n) ^ rotate(e, 41n)) +
      ((e & f) ^ (~e & MASK & g)) + rounds[index] + words[index];
    const second = (rotate(a, 28n) ^ rotate(a, 34n) ^ rotate(a, 39n)) +
      ((a & b) ^ (a & c) ^ (b & c));
    [h, g, f, e, d, c, b, a] = [g, f, e, (d + first) & MASK, c, b, a, (first + second) & MASK];
  }
  return [a, b, c, d, e, f, g, h].flatMap((value, index) => {
    const word = (value + initial[index]) & MASK;
    return Array.from({ length: 8 }, (_, byte) => Number((word >> BigInt(56 - 8 * byte)) & 0xffn));
  });
}

/* Mersenne Twister */

const SIZE = 624;
const OFFSET = 397;

export class SeededRandom {
  private state = new Uint32Array(SIZE);
  private index = SIZE;

  constructor(seed: string) {
    // The text and its digest are read as a big number, from its last byte to its first one
    const bytes = [...[...seed].map(letter => letter.charCodeAt(0)), ...computeSha512(seed)]
      .reverse();
    const key: number[] = [];
    for (let index = 0; index < bytes.length; index += 4) {
      const [a = 0, b = 0, c = 0, d = 0] = bytes.slice(index, index + 4);
      key.push((a | (b << 8) | (c << 16) | (d << 24)) >>> 0);
    }
    while (key.length > 1 && key[key.length - 1] === 0) {
      key.pop();
    }
    this.initialize(key);
  }

  private initialize(key: number[]): void {
    const { state } = this;
    state[0] = 19650218;
    for (let index = 1; index < SIZE; index++) {
      const previous = state[index - 1] ^ (state[index - 1] >>> 30);
      state[index] = Math.imul(1812433253, previous) + index;
    }
    let i = 1;
    let j = 0;
    const goToNext = () => {
      i += 1;
      if (i >= SIZE) {
        state[0] = state[SIZE - 1];
        i = 1;
      }
    };
    for (let count = Math.max(SIZE, key.length); count > 0; count--) {
      const previous = state[i - 1] ^ (state[i - 1] >>> 30);
      state[i] = (state[i] ^ Math.imul(previous, 1664525)) + key[j] + j;
      j = (j + 1) % key.length;
      goToNext();
    }
    for (let count = SIZE - 1; count > 0; count--) {
      const previous = state[i - 1] ^ (state[i - 1] >>> 30);
      state[i] = (state[i] ^ Math.imul(previous, 1566083941)) - i;
      goToNext();
    }
    state[0] = 0x80000000;
  }

  private update(): void {
    const { state } = this;
    for (let index = 0; index < SIZE; index++) {
      const value = (state[index] & 0x80000000) | (state[(index + 1) % SIZE] & 0x7fffffff);
      state[index] = state[(index + OFFSET) % SIZE] ^ (value >>> 1) ^
        (value & 1 ? 0x9908b0df : 0);
    }
    this.index = 0;
  }

  private getInteger(): number {
    if (this.index >= SIZE) {
      this.update();
    }
    let value = this.state[this.index];
    this.index += 1;
    value ^= value >>> 11;
    value ^= (value << 7) & 0x9d2c5680;
    value ^= (value << 15) & 0xefc60000;
    return (value ^ (value >>> 18)) >>> 0;
  }

  /** Number between 0 and 1. */
  random(): number {
    const first = this.getInteger() >>> 5;
    const second = this.getInteger() >>> 6;
    return (first * 67108864 + second) / 9007199254740992;
  }

  /** Integer smaller than a limit. */
  below(limit: number): number {
    const bits = 32 - Math.clz32(limit);
    let value = this.getInteger() >>> (32 - bits);
    while (value >= limit) {
      value = this.getInteger() >>> (32 - bits);
    }
    return value;
  }

  /** Integer between two limits, which are included. */
  integer(minimum: number, maximum: number): number {
    return minimum + this.below(maximum - minimum + 1);
  }

  choose<T>(list: readonly T[]): T {
    return list[this.below(list.length)];
  }
}
