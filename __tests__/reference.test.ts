/**
 * Whole game of nine years, which was played with the engine of the first version (in Python).
 *
 * After a wanted change of the rules, update the states of the reference with
 * `UPDATE_REFERENCE=1 npm test`.
 */
import { readFileSync, writeFileSync } from 'fs';
import { gunzipSync, gzipSync } from 'zlib';

import { Reference, replay } from './helpers/replay';

const PATH = `${__dirname}/fixtures/game.json.gz`;

test('the rules of the game do not change', () => {
  const reference: Reference = JSON.parse(gunzipSync(readFileSync(PATH)).toString());
  const states = replay(reference);
  if (process.env.UPDATE_REFERENCE) {
    const steps = reference.steps.map(({ actions }, index) => ({ actions, state: states[index] }));
    writeFileSync(PATH, gzipSync(JSON.stringify({ ...reference, steps }), { level: 9 }));
    return;
  }
  reference.steps.forEach(({ state }, index) => {
    // The rounding of the last decimals can depend on the machine
    const round = (value: object) => JSON.parse(JSON.stringify(value, (_, element) =>
      typeof element === 'number' ? Number(element.toPrecision(8)) : element));
    expect(round(states[index])).toEqual(round(state));
  });
});
