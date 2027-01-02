/** Progress of the skills thanks to the jobs. */
import { ACTIVITIES } from '../src/engine/activities';
import { RANKS_TRAININGS } from '../src/engine/constants';
import { generateAthlete } from '../src/engine/generation';
import { getRank, getRankLimits } from '../src/engine/skills';
import { createGame } from './helpers/interface';

const [BEGIN_A, END_A] = getRankLimits('A', 'A');

describe.each(['speed_job', 'charm_job_1', 'charm_job_2'])('%s', id => {
  const stat = id.split('_')[0] as 'speed' | 'charm';
  const job = ACTIVITIES[id];
  const getAthlete = (points: number) => {
    const athlete = generateAthlete(createGame());
    Object.assign(athlete, { age: 20, trait: '' });
    Object.assign(athlete.stats[stat], { points, learning_rate: 2 });
    return athlete;
  };

  test('the skill progresses during the rank A, without leaving it', () => {
    const game = createGame();
    const athlete = getAthlete(BEGIN_A);
    expect(job.getGainStats(athlete, 0)[stat]).toBeGreaterThan(0);
    for (let index = 0; index < 500; index++) {
      job.apply(athlete, game);
      athlete.fatigue = 0;
    }
    expect(athlete.stats[stat].points).toBeGreaterThan(END_A - 0.1);
    expect(getRank(athlete.stats[stat].points).rank).toBe('A');
    expect(job.getGainStats(athlete, 0)[stat]).toBe(0);
  });

  test('the rank S is not lost, and the salary still depends on it', () => {
    const game = createGame();
    const athlete = getAthlete(END_A + 2);
    const salary = job.getGain(athlete, 0);
    job.apply(athlete, game);
    expect(athlete.stats[stat].points).toBe(END_A + 2);
    expect(salary).toBeGreaterThan(job.getGain(getAthlete(BEGIN_A), 0));
  });
});

test('the trainings still give access to the rank S', () => {
  expect(RANKS_TRAININGS[4][1]).toBe('S');
});
