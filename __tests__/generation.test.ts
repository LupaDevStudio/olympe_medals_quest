/** Creation of the athletes. */
import { LEARNING_RATE_FLAME } from '../src/engine/constants';
import { SPORTS, SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { addFirstAthlete } from '../src/engine/generation';

const FIRST_SPORTS = SPORTS_IDS.filter(id => SPORTS[id].category === 1);

test.each(FIRST_SPORTS)('the first athlete has a talent useful for %s', sportId => {
  for (let index = 0; index < 50; index++) {
    const game = new Game({ first_sport: sportId });
    addFirstAthlete(game, sportId);
    const { stats } = game.team[0];
    expect(stats[SPORTS[sportId].stats[0]].learning_rate)
      .toBeGreaterThanOrEqual(LEARNING_RATE_FLAME);
  }
});
