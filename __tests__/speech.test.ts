/** Sound of the voices of the characters. */
import { readFileSync } from 'fs';
import { resolve } from 'path';

import { createSpeech, measureFrequency, SAMPLE_RATE } from '../src/audio/speech';

/** Vibrations per second of the voices, in `design/voices/generate_voices.py`. */
const FREQUENCIES: Record<string, number> = {
  simon: 98, hector: 138, phil: 172, phil_thoughts: 164, theresa: 225, olympe: 290, diana: 345 };

function readVoice(id: string): Float32Array {
  const file = readFileSync(resolve(__dirname, `../resources/voices/${id}.wav`));
  // The samples begin after the header
  return Float32Array.from(
    { length: (file.length - 44) / 2 }, (_, index) => file.readInt16LE(44 + 2 * index) / 32768);
}

test.each(Object.entries(FREQUENCIES))('the frequency of %s is measured', (id, frequency) => {
  const measure = measureFrequency(readVoice(id));
  expect(Math.abs(measure / frequency - 1)).toBeLessThan(0.005);
});

/** Part of the sound which is different after one vibration, for each hundredth of second. */
function getIrregularities(speech: Float32Array, frequency: number): number[] {
  const size = Math.round(0.02 * SAMPLE_RATE);
  const [shortest, longest] = [0.75, 1.3].map(ratio => Math.round(ratio * SAMPLE_RATE / frequency));
  const result: number[] = [];
  for (let start = 0; start + size + longest < speech.length; start += SAMPLE_RATE / 100) {
    const product = (first: number, second: number) => {
      let sum = 0;
      for (let index = 0; index < size; index++) {
        sum += speech[first + index] * speech[second + index];
      }
      return sum;
    };
    const energy = product(start, start);
    if (energy / size < 0.01) {
      continue;
    }
    let smallest = 1;
    for (let shift = shortest; shift <= longest; shift++) {
      const next = start + shift;
      smallest = Math.min(smallest, 1 - product(start, next) ** 2 / (energy * product(next, next) + 1e-9));
    }
    result.push(smallest);
  }
  return result;
}

test.each(['simon', 'hector', 'phil', 'olympe'])('the syllables of %s are linked without crackling', id => {
  const speech = createSpeech({
    text: "J'étais venu réparer la porte, ils cherchaient quelqu'un.", voice: readVoice(id),
    expression: 'happy', delay: 1 / 35 });
  const irregularities = getIrregularities(speech, FREQUENCIES[id]);
  expect(irregularities.length).toBeGreaterThan(100);
  expect(irregularities.filter(value => value > 0.06).length / irregularities.length).toBeLessThan(0.04);
});
