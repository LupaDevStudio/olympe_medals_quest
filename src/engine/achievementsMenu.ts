/** Order, icons and progress of the achievements displayed to the user. */
import { TEXT } from '../i18n/text';
import { DIALOGS_DILEMMAS, getAchievementsProgress, Progress } from './achievements';
import type { Game } from './game';

export type AchievementCategory = 'fight' | 'competitions' | 'team' | 'island' | 'story';

/** Achievements of each category, with their icon. */
export const ACHIEVEMENTS_ICONS: Record<AchievementCategory, Record<string, string>> = {
  fight: {
    first_medal: 'medals',
    gold_1: 'achievements/gold_1',
    gold_2: 'achievements/gold_2',
    gold_3: 'achievements/gold_3',
    gold_all: 'achievements/gold_all',
    full_podium: 'achievements/full_podium',
    medals_sports: 'achievements/medals_sports',
    medals_athlete: 'achievements/medals_athlete',
    enemy_beaten: 'achievements/enemy_beaten',
    fourth_place: 'achievements/fourth_place',
    medals_10: 'achievements',
    medals_100: 'achievements/medals_100',
  },
  competitions: {
    world_tour: 'achievements/world_tour',
    title_holder: 'achievements/title_holder',
    season_podiums: 'categories/competition',
  },
  team: {
    team_5: 'team',
    team_20: 'achievements/team_20',
    rank_s: 'achievements/rank_s',
    from_zero: 'level_up',
    athlete_sports: 'achievements/athlete_sports',
    reputation: 'categories/press',
    retired_champion: 'achievements/retired_champion',
    hurt_team: 'achievements/hurt_team',
  },
  island: {
    sports_10: 'sports_menu',
    sports_all: 'achievements/sports_all',
    sports_complex: 'sports_complex',
    all_rooms: 'achievements/all_rooms',
    money: 'money',
    contracts: 'achievements/contracts',
  },
  story: {
    no_athletes: 'achievements/no_athletes',
    no_money: 'achievements/no_money',
    bad_potion: 'achievements/bad_potion',
    cooking_contest: 'achievements/cooking_contest',
    sandcastle: 'achievements/sandcastle',
    honour_bet: 'achievements/honour_bet',
    fake_athletes: 'achievements/fake_athletes',
    speech: 'achievements/speech',
    seagulls: 'achievements/seagulls',
    icarus: 'categories/job',
    secrets: 'categories/secrets',
    olympe_ending: 'achievements/olympe_ending',
    ariane_ending: 'achievements/ariane_ending',
    difficult: 'flame',
  },
};
export const ALL_ACHIEVEMENTS_ICONS: Record<string, string> =
  Object.assign({}, ...Object.values(ACHIEVEMENTS_ICONS));

/** Achievements whose description would reveal the story. */
export const SECRET_ACHIEVEMENTS = [
  'no_athletes', 'no_money', 'bad_potion', 'icarus', 'hurt_team', 'secrets', 'olympe_ending',
  'ariane_ending', ...Object.keys(DIALOGS_DILEMMAS)];
/** Achievements whose values are not meaningful for the user. */
const PERCENTAGE_ACHIEVEMENTS = ['rank_s', 'from_zero'];

/** Best progress among all the games. */
export function getBestProgress(games: Game[]): Record<string, Progress> {
  const best: Record<string, Progress> = {};
  for (const game of games) {
    for (const [id, progress] of Object.entries(getAchievementsProgress(game))) {
      if (!(id in best) || progress.value > best[id].value) {
        best[id] = progress;
      }
    }
  }
  return best;
}

export function getAchievementText(id: string, { value, target }: Progress): string {
  if (target === 1) {
    return '';
  }
  if (PERCENTAGE_ACHIEVEMENTS.includes(id)) {
    return TEXT.data.achievements_menu.percentage
      .replace('@', String(Math.floor(100 * value / target)));
  }
  if (id === 'money') {
    return `${TEXT.formatShortMoney(value)} / ${TEXT.addCurrency(TEXT.formatShortMoney(target))}`;
  }
  if (id === 'reputation') {
    return `${TEXT.formatFollowers(value)} / ${TEXT.formatFollowers(target)}`;
  }
  return `${Math.floor(value)} / ${Math.floor(target)}`;
}
