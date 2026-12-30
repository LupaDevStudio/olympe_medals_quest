/** Order of the athletes in the lists. */
import { STATS } from '../src/engine/constants';
import { SPORTS_IDS } from '../src/engine/data';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { getAthletesForFight, sortAthletes } from '../src/engine/sorting';

const AGES = [24, 31, 19, 27];

function createTeam() {
  const game = new Game({ first_sport: SPORTS_IDS[0] });
  AGES.forEach(age => game.recruitAthlete(generateAthlete(game, { age, mainSport: SPORTS_IDS[0] })));
  return game;
}

test('the oldest athletes of the team come first', () => {
  const { team, unlockedSports } = createTeam();
  expect(sortAthletes(team, 'old_age', unlockedSports).map(({ age }) => age))
    .toEqual([31, 27, 24, 19]);
});

test('the athletes are sorted by seniority, even after a departure and in a loaded save', () => {
  const game = createTeam();
  game.fireAthlete(game.team[1].id);
  game.recruitAthlete(generateAthlete(game, { age: 22, mainSport: SPORTS_IDS[0] }));
  const { team, unlockedSports } = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(sortAthletes(team, 'seniority', unlockedSports).map(({ age }) => age))
    .toEqual([24, 19, 27, 22]);
});

test.each(STATS)('the best athletes in %s come first', stat => {
  const { team, unlockedSports } = createTeam();
  team.forEach((athlete, index) => { athlete.stats[stat].points = [12, 40, 3, 25][index]; });
  expect(sortAthletes(team, stat, unlockedSports).map(({ stats }) => stats[stat].points))
    .toEqual([40, 25, 12, 3]);
});

test('the best athletes in the sport come first for the FIGHT, and the absent ones at the end', () => {
  const [sport, other] = SPORTS_IDS;
  const { team } = createTeam();
  team.forEach((athlete, index) => {
    athlete.sports = { [sport]: { points: [12, 40, 60, 25][index], learning_rate: 1 } };
  });
  // The level in another sport does not matter
  team[0].sports[other] = { points: 90, learning_rate: 1 };
  team[2].makeUnavailable('injury_1', 2);
  expect(getAthletesForFight(team, sport).map(({ age }) => age))
    .toEqual([31, 27, 24, 19]);
  expect(getAthletesForFight(team, other).map(({ age }) => age)).toEqual([24]);
});

test('the first names are in alphabetical order, whatever their accents', () => {
  const { team, unlockedSports } = createTeam();
  const names = [['Zoé', 'Martin'], ['Éva', 'Petit'], ['Fanny', 'Roy'], ['Éva', 'Lemire']];
  team.forEach((athlete, index) => { [athlete.firstName, athlete.name] = names[index]; });
  expect(sortAthletes(team, 'first_name', unlockedSports).map(({ fullName }) => fullName))
    .toEqual(['Éva Lemire', 'Éva Petit', 'Fanny Roy', 'Zoé Martin']);
});
