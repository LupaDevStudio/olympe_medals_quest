/** Effects of the treatments, compared to what is written for the user. */
import { ACTIVITIES } from '../src/engine/activities';
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';
import { getAbsenceTexts, getActivityEffectsText } from '../src/engine/labels';
import { TEXT } from '../src/i18n/text';

describe.each([['illness_flu', 'convalescence'], ['injury_1', 'reeducation']])('%s', (health, id) => {
  test.each([[1, 1], [1, 2], [1, 3], [1, 4], [2, 1], [2, 4]])(
    'level %i, absence of %i trimesters', (level, time) => {
      const game = new Game({ first_sport: SPORTS_IDS[0] });
      addFirstAthlete(game, SPORTS_IDS[0]);
      const [athlete] = game.team;
      athlete.makeUnavailable(health, time);
      const treatment = ACTIVITIES[`${id}_${level}`];
      const text = getActivityEffectsText(game, athlete, treatment, 0);
      athlete.currentPlanning = Array(3).fill(treatment.id);
      const { returnText } = getAbsenceTexts(athlete);
      treatment.apply(athlete, game);
      athlete.finishTrimester();

      const { schedule } = TEXT.data;
      const timeLeft = athlete.health.time_absent;
      expect(athlete.isHurt).toBe(timeLeft > 0);
      expect(text.includes(schedule.back_next_trimester)).toBe(!athlete.isHurt);
      // Same time in the planning, from the beginning of the trimester
      expect(returnText).toBe(athlete.isHurt
        ? schedule.planning_back.replace('@', `${timeLeft + 1} quarters`)
        : schedule.planning_back_next);
      if (athlete.isHurt) {
        expect(text).toContain(schedule.absence_left.split('@')[0] + timeLeft);
      }
      // The two levels are never described in the same way
      expect(text.includes(schedule[`cured_${health.split('_')[0] as 'injury'}`])).toBe(level === 2);
      expect(text.includes(schedule.healing)).toBe(level === 1);
    });
});

describe('automatic treatment', () => {
  const TREATMENTS = ['convalescence_1', 'convalescence_2', 'reeducation_1', 'reeducation_2'];

  function createHurtAthlete(type: 'illness' | 'injury', time: number, data = {}) {
    const game = new Game({
      first_sport: SPORTS_IDS[0], money: 100000,
      unlocked_activities: ['vacation', 'interview', ...TREATMENTS], ...data,
    });
    addFirstAthlete(game, SPORTS_IDS[0]);
    const [athlete] = game.team;
    game.hurtAthlete(athlete, type, time);
    return { game, athlete };
  }

  test.each([
    // A treatment would not shorten this absence
    ['illness', 1, 'vacation'], ['injury', 1, 'vacation'],
    // The first level is enough
    ['illness', 2, 'convalescence_1'], ['injury', 2, 'reeducation_1'],
    ['illness', 3, 'convalescence_2'], ['injury', 4, 'reeducation_2'],
  ] as const)('%s of %i trimesters: %s', (type, time, id) => {
    expect(createHurtAthlete(type, time).athlete.currentPlanning).toEqual(Array(3).fill(id));
  });

  test('it depends on the rooms and on the money', () => {
    expect(createHurtAthlete('injury', 4, { unlocked_activities: ['vacation'] })
      .athlete.currentPlanning).toEqual(Array(3).fill('vacation'));
    expect(createHurtAthlete('injury', 4, { money: 5000 }).athlete.currentPlanning)
      .toEqual(Array(3).fill('reeducation_1'));
    expect(createHurtAthlete('injury', 4, { money: 0 }).athlete.currentPlanning)
      .toEqual(Array(3).fill('vacation'));
  });

  test('it is updated at each trimester, without replacing the other activities', () => {
    const { game, athlete } = createHurtAthlete('injury', 3, { money: 5000 });
    expect(athlete.currentPlanning[0]).toBe('reeducation_1');
    game.goToNextTrimester();
    // One trimester is left, so there is nothing to pay anymore
    expect(athlete.health.time_absent).toBe(1);
    expect(athlete.currentPlanning).toEqual(Array(3).fill('vacation'));

    const { game: otherGame, athlete: other } = createHurtAthlete('injury', 4);
    const planning = ['interview', 'vacation', 'vacation'];
    other.currentPlanning = [...planning];
    otherGame.cleanPlannings();
    expect(other.currentPlanning).toEqual(planning);
  });
});
