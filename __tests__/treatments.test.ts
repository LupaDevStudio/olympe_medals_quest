/** Effects of the treatments, compared to what is written for the user. */
import { ACTIVITIES } from '../src/engine/activities';
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';
import { getActivityEffectsText } from '../src/engine/labels';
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
      treatment.apply(athlete, game);
      athlete.finishTrimester();

      const { schedule } = TEXT.data;
      const timeLeft = athlete.health.time_absent;
      expect(athlete.isHurt).toBe(timeLeft > 0);
      expect(text.includes(schedule.back_next_trimester)).toBe(!athlete.isHurt);
      if (athlete.isHurt) {
        expect(text).toContain(schedule.absence_left.split('@')[0] + timeLeft);
      }
      // The two levels are never described in the same way
      expect(text.includes(schedule[`cured_${health.split('_')[0] as 'injury'}`])).toBe(level === 2);
      expect(text.includes(schedule.healing)).toBe(level === 1);
    });
});
