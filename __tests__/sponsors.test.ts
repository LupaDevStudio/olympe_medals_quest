/** Offers of the sponsors. */
import { generateSponsorOffers, MAX_CONTRACTS, signContract } from '../src/engine/goals';
import { createGame } from './helpers/interface';

test('the contracts and the offers never have the same goal', () => {
  const numbers: Record<number, number> = {};
  for (let index = 0; index < 400; index++) {
    const game = createGame({
      year: 10, trimester: 1, unlocked_characters: ['narcisse', 'ariane'],
      unlocked_activities: ['interview'], unlocked_menus: ['recruit'],
      sports_complex: { current_level: 3 },
    });
    for (let year = 0; year <= MAX_CONTRACTS; year++) {
      generateSponsorOffers(game);
      const goals = [...game.contracts, ...game.sponsorOffers].map(({ type }) => type);
      expect(new Set(goals).size).toBe(goals.length);
      numbers[game.sponsorOffers.length] = (numbers[game.sponsorOffers.length] ?? 0) + 1;
      expect(game.sponsorOffers.length).toBeGreaterThan(0);
      signContract(game, game.sponsorOffers[0]);
    }
  }
  // There are nearly always enough different goals to give a choice
  expect(numbers[3]).toBeGreaterThan(0.95 * 400 * (MAX_CONTRACTS + 1));
});
