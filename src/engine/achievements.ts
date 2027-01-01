/** Achievements of the user, shared by all the games. */
import { POINTS_PER_RANK, RANKS } from './constants';
import { MAX_COMPLEX_LEVEL, ROOMS, SPORTS, SPORTS_IDS } from './data';
import type { Game } from './game';
import { count } from './math';
import { USER_DATA } from './userData';

/** Dialog following a successful decision, for each achievement which needs it. */
export const DIALOGS_DILEMMAS: Record<string, string> = {
  cooking_contest: 'dilemma_theresa_competition_2',
  sandcastle: 'dilemma_simon_sand_3',
  honour_bet: 'dilemma_midas_bet_2',
  fake_athletes: 'dilemma_daphne_training_2',
  speech: 'dilemma_atlas_invitation_2',
  seagulls: 'dilemma_clio_holidays_3',
};
/** Each one with a different job. */
const DIALOGS_ICARUS = [
  'icarus_lawyer', 'icarus_cook', 'icarus_journalist', 'icarus_agency', 'icarus_carpenter',
  'icarus_coach'];
/** Panic of Hector when the team is empty. */
export const DIALOGS_NO_ATHLETES = ['hector_no_athletes', 'hector_no_athletes_early'];

export type Progress = { value: number; target: number };

/** Count the elements of each group. */
function countBy(keys: string[]): Record<string, number> {
  const numbers: Record<string, number> = {};
  for (const key of keys) {
    numbers[key] = (numbers[key] ?? 0) + 1;
  }
  return numbers;
}

/** Compute the progress of all the achievements in a game. */
export function getAchievementsProgress(game: Game): Record<string, Progress> {
  const { medals, team, counters, seenDialogs } = game;
  const getHighest = (values: number[]) => Math.max(0, ...values);
  const getUnique = (values: string[]) => [...new Set(values)];

  /* Medals */

  const golds = medals.filter(medal => medal.type_medal === 'gold');
  const countGolds = (category: number) =>
    count(golds, medal => SPORTS[medal.sport_id].category === category);
  // Different types of medals won in each event, and sports with a medal in each edition
  const medalsEvents = countBy(getUnique(medals.map(
    medal => `${medal.edition} ${medal.sport_id} ${medal.type_medal}`))
    .map(key => key.slice(0, key.lastIndexOf(' '))));
  const sportsEditions = countBy(getUnique(medals.map(
    medal => `${medal.edition} ${medal.sport_id}`)).map(key => key.split(' ')[0]));
  const medalsAthletes = countBy(medals.map(medal => medal.athlete_id));

  /* Competitions and skills */

  const victories = Object.entries(game.competitions).map(
    ([id, { victories: number, titles = 0 }]) => ({ id, number: number ?? titles }));
  const typesVictories = getUnique(
    victories.filter(({ number }) => number > 0).map(({ id }) => id.split('_')[1]));
  const pointsBeginners = team.flatMap(athlete => Object.values(athlete.sports)
    .filter(sport => sport.is_beginner).map(sport => sport.points));
  const points = team.flatMap(athlete => athlete.getSkills().map(([, skill]) => skill.points));

  const numbers: Record<string, [number, number]> = {
    first_medal: [medals.length, 1],
    gold_1: [countGolds(1), 1],
    gold_2: [countGolds(2), 1],
    gold_3: [countGolds(3), 1],
    gold_all: [getUnique(golds.map(medal => medal.sport_id)).length, SPORTS_IDS.length],
    full_podium: [Number(getHighest(Object.values(medalsEvents)) === 3), 1],
    medals_sports: [getHighest(Object.values(sportsEditions)), 5],
    medals_athlete: [getHighest(Object.values(medalsAthletes)), 5],
    fourth_place: [Math.min(counters.fourth_places ?? 0, 1), 1],
    enemy_beaten: [Math.min(counters.enemy_beaten ?? 0, 1), 1],
    world_tour: [typesVictories.length, 3],
    title_holder: [getHighest(victories.map(({ number }) => number)), 3],
    season_podiums: [counters.season_podiums ?? 0, 5],
    medals_10: [medals.length, 10],
    medals_100: [medals.length, 100],
    team_5: [team.length, 5],
    team_20: [team.length, 20],
    from_zero: [getHighest(pointsBeginners), RANKS.indexOf('A') * POINTS_PER_RANK],
    athlete_sports: [getHighest(team.map(athlete => Object.keys(athlete.sports).length)), 4],
    retired_champion: [
      Number(game.retiredTeam.some(athlete => athlete.id in medalsAthletes)), 1],
    hurt_team: [count(team, athlete => athlete.isHurt), 3],
    all_rooms: [
      Object.keys(game.sportsComplex.roomsBought).length, Object.keys(ROOMS).length],
    contracts: [counters.contracts ?? 0, 5],
    money: [Math.max(game.money, 0), 1000000],
    sports_10: [game.unlockedSports.length, 10],
    sports_all: [game.unlockedSports.length, SPORTS_IDS.length],
    sports_complex: [game.sportsComplex.level, MAX_COMPLEX_LEVEL],
    no_athletes: [Number(DIALOGS_NO_ATHLETES.some(id => seenDialogs.includes(id))), 1],
    no_money: [Number(seenDialogs.includes('hector_no_money')), 1],
    bad_potion: [Number(seenDialogs.includes('diana_potions_bad')), 1],
    icarus: [count(DIALOGS_ICARUS, id => seenDialogs.includes(id)), DIALOGS_ICARUS.length],
    // The dialogs of the decisions are only saved for all the games
    ...Object.fromEntries(Object.entries(DIALOGS_DILEMMAS).map(
      ([id, dialogId]) => [id, [Number(USER_DATA.seenDialogs.includes(dialogId)), 1]])),
    reputation: [getHighest(team.map(athlete => athlete.reputation)), 900],
    rank_s: [getHighest(points), RANKS.indexOf('S') * POINTS_PER_RANK],
    secrets: [Number(game.hasCheated), 1],
    olympe_ending: [Number(game.ending === 'olympe'), 1],
    ariane_ending: [Number(game.ending === 'ariane'), 1],
    difficult: [Number(game.ending !== '' && game.difficulty === 'difficult'), 1],
  };
  return Object.fromEntries(
    Object.entries(numbers).map(([id, [value, target]]) => [id, { value, target }]));
}

export function updateAchievements(game: Game): void {
  for (const [id, { value, target }] of Object.entries(getAchievementsProgress(game))) {
    if (value >= target && !USER_DATA.achievements.includes(id)) {
      USER_DATA.achievements.push(id);
      USER_DATA.newAchievements.push(id);
    }
  }
}
