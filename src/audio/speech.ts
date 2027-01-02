/**
 * Voices of the characters, made of syllables read one after the other.
 *
 * Each file contains all the syllables of a character. They are chosen from the letters of the
 * text, and their pitch depends on the expression of the character and on the punctuation.
 */
import { round } from '../engine/math';

/* Files of the voices */

export const SAMPLE_RATE = 16000;
/** Order of the syllables in the files. */
const CONSONANTS = ['', 'p', 's', 'm'];
const VOWELS = ['a', 'e', 'i', 'o', 'u'];
const SYLLABLE_SIZE = Math.round(0.24 * SAMPLE_RATE);

/* Text */

/** Number of letters during which the text stops after a punctuation mark. */
const PAUSES: Record<string, number> = {
  ',': 4, '.': 4, '!': 4, '?': 4, '…': 4, ':': 3, ';': 3, '(': 3, ')': 3,
};
const CONSONANTS_GROUPS: Record<string, string> = {
  p: 'bcdgkpqtx', s: 'fhjsvz', m: 'lmnrw',
};
const ALL_VOWELS = 'aeiouy';
/** Groups of vowels which are pronounced differently. */
const VOWELS_GROUPS: Record<string, string> = {
  ou: 'u', oo: 'u', au: 'o', eau: 'o', ai: 'e', ei: 'e', eu: 'e', ea: 'i', ee: 'i', oi: 'a',
  oy: 'a', y: 'i',
};

/* Rhythm, in seconds */

/** Duration of a syllable, in number of letters displayed. */
const LETTERS_PER_SYLLABLE = 5;
const MIN_SYLLABLE_DURATION = 0.125;
const MAX_SYLLABLE_DURATION = 0.17;
/** Time during which two syllables are mixed, to link them. */
const LINK_DURATION = 0.045;
const START_DURATION = 0.012;
const END_DURATION = 0.09;

/* Intonation */

/** Average pitch and amplitude of the variations for each expression. */
const EXPRESSIONS: Record<string, [number, number]> = {
  happy: [1.04, 1.2],
  happy_wink: [1.05, 1.3],
  happy_clay: [1.04, 1.2],
  delighted: [1.08, 1.5],
  proud: [1, 1.1],
  surprised: [1.1, 1.4],
  angry: [1, 1.5],
  sad: [0.94, 0.6],
  worry: [1.02, 0.8],
  embarrassed: [1.02, 0.8],
  embarrassed_clay: [1.02, 0.8],
  thinking: [0.98, 0.8],
  malicious: [0.95, 0.9],
  disinterested: [0.96, 0.4],
};

/** Moment when each letter is displayed, `delay` being the duration of a letter. */
export function getLetterTimes(text: string, delay: number): number[] {
  let time = 0;
  return [...text].map(letter => {
    time += delay;
    const letterTime = time;
    time += delay * ((PAUSES[letter] ?? 1) - 1);
    return letterTime;
  });
}

type Syllable = { position: number; consonant: string; vowel: string };

export function getSyllables(text: string): Syllable[] {
  // Remove the accents, but keep the same positions
  const letters = [...text].map(letter => letter.normalize('NFD')[0].toLowerCase().replace('œ', 'e'));
  const syllables: Syllable[] = [];
  let consonant = '';
  let position = 0;
  while (position < letters.length) {
    if (!ALL_VOWELS.includes(letters[position])) {
      const letter = letters[position];
      consonant = Object.keys(CONSONANTS_GROUPS)
        .find(id => CONSONANTS_GROUPS[id].includes(letter)) ?? '';
      position += 1;
      continue;
    }
    const start = position;
    while (position < letters.length && ALL_VOWELS.includes(letters[position])) {
      position += 1;
    }
    const group = letters.slice(start, position).join('');
    const last = group[group.length - 1];
    syllables.push({
      position: start, consonant, vowel: VOWELS_GROUPS[group] ?? VOWELS_GROUPS[last] ?? last,
    });
    consonant = '';
  }
  return syllables;
}

type Phrase = { start: number; end: number; mark: string };

/** Whether a character is a letter or a digit, only the letters having two cases. */
const isSpoken = (character: string) =>
  character.toLowerCase() !== character.toUpperCase() || (character >= '0' && character <= '9');

/** Parts of the text between two punctuation marks. */
export function getPhrases(text: string): Phrase[] {
  const letters = [...text];
  const phrases: Phrase[] = [];
  let start = 0;
  letters.forEach((letter, index) => {
    const isMark = letter in PAUSES;
    if (!isMark && index < letters.length - 1) {
      return;
    }
    const end = isMark ? index : index + 1;
    if (letters.slice(start, end).some(character => isSpoken(character))) {
      // The last mark is the most expressive one, for example in "?!"
      const mark = letters.slice(end, end + 4).join('').trim().split(' ')[0];
      phrases.push({ start, end, mark: mark.includes('?') ? '?' : mark.slice(0, 1) });
    }
    start = index + 1;
  });
  return phrases;
}

/** Pitch of a syllable, `left` being the number of the next ones in the same phrase. */
function getPitch(position: number, left: number, mark: string, expression: string): number {
  const [average, amplitude] = EXPRESSIONS[expression] ?? [1, 1];
  // The voice goes down slowly, with a slight accent every three syllables
  let variation = 0.06 - 0.11 * position + (left % 3 === 0 ? 0.03 : -0.01);
  if (mark === '?') {
    variation += 0.07 * Math.max(0, 3 - left);
  } else if (mark === '!') {
    variation += 0.05;
  } else if (left === 0) {
    variation += mark === ',' ? 0.05 : -0.05;
  }
  return average * (1 + amplitude * variation);
}

type SyllableSound = { start: number; duration: number; isFirst: boolean; isLast: boolean };

/** Mix a syllable with the speech, with another pitch. */
function addSyllable(
  speech: Float32Array, voice: Float32Array, { consonant, vowel }: Omit<Syllable, 'position'>,
  pitch: number, { start, duration, isFirst, isLast }: SyllableSound,
): void {
  const offset = SYLLABLE_SIZE * (
    CONSONANTS.indexOf(consonant) * VOWELS.length + VOWELS.indexOf(vowel));
  const fadeIn = Math.round((isFirst ? START_DURATION : LINK_DURATION) * SAMPLE_RATE);
  const fadeOut = Math.round((isLast ? END_DURATION : LINK_DURATION) * SAMPLE_RATE);
  const length = Math.min(
    Math.floor((SYLLABLE_SIZE - 1) / pitch),
    duration + (isLast ? Math.floor(fadeOut / 2) : fadeOut),
    speech.length - start);
  const endFade = Math.min(fadeOut, length - fadeIn);
  for (let index = 0; index < length; index++) {
    const position = index * pitch;
    const first = Math.floor(position);
    const ratio = position - first;
    const sample = voice[offset + first] * (1 - ratio) + voice[offset + first + 1] * ratio;
    const volume = Math.min(1, index / fadeIn, (length - 1 - index) / endFade);
    speech[start + index] += sample * volume;
  }
}

const limitDuration = (duration: number) =>
  Math.min(Math.max(duration, MIN_SYLLABLE_DURATION), MAX_SYLLABLE_DURATION);

type SpeechOptions = {
  text: string;
  /** Samples of the voice, and of the one used for the text between parentheses. */
  voice: Float32Array;
  thoughtsVoice?: Float32Array | null;
  expression: string;
  /** Duration of a letter, in seconds. */
  delay: number;
};

export function createSpeech(
  { text, voice, thoughtsVoice, expression, delay }: SpeechOptions,
): Float32Array<ArrayBuffer> {
  const letters = [...text];
  const times = getLetterTimes(text, delay);
  const syllables = getSyllables(text);
  const duration = limitDuration(LETTERS_PER_SYLLABLE * delay);
  const totalDuration = (times[times.length - 1] ?? 0) + 2 * MAX_SYLLABLE_DURATION;
  const speech = new Float32Array(Math.ceil(totalDuration * SAMPLE_RATE));
  for (const { start, end, mark } of getPhrases(text)) {
    let phraseSyllables = syllables.filter(
      ({ position }) => position >= start && position < end);
    if (phraseSyllables.length === 0) {
      phraseSyllables = [{ position: start, consonant: '', vowel: 'e' }];
    }
    const before = letters.slice(0, start);
    const isThinking = before.filter(letter => letter === '(').length >
      before.filter(letter => letter === ')').length;
    const phraseDuration = times[end - 1] + delay - times[start];
    // The syllables are regular, so some of them are not said if the text is too fast
    const number = Math.max(1, round(phraseDuration / duration));
    const step = limitDuration(phraseDuration / number);
    for (let index = 0; index < number; index++) {
      addSyllable(
        speech, isThinking && thoughtsVoice ? thoughtsVoice : voice,
        phraseSyllables[Math.floor(index * phraseSyllables.length / number)],
        getPitch(index / number, number - 1 - index, mark, expression), {
          start: Math.round((times[start] + index * step) * SAMPLE_RATE),
          duration: Math.round(step * SAMPLE_RATE),
          isFirst: index === 0,
          isLast: index === number - 1,
        });
    }
  }
  return speech;
}
