/** Vague chances displayed before the competitions. */
import { getForecast } from '../src/engine/forecasts';

test.each([
  [1, 1, 'gold'], [0.9, 0.6, 'gold'], [1, 0.59, 'podium'], [0.65, 0.1, 'podium'],
  [0.64, 0.1, 'possible'], [0.25, 0, 'possible'], [0.24, 0.2, 'hard'], [0, 0, 'hard'],
])('podium %f and gold %f', (podium, gold, forecast) => {
  expect(getForecast(podium, gold)).toBe(forecast);
});
