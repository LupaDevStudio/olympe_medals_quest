/** State of each sport in the menu, and information about it. */
import { TEXT } from '../i18n/text';
import { PRICE_FIGHT_SELECTION, START_LOBBYING } from './constants';
import { SPORTS, SPORTS_IDS } from './data';
import type { Game } from './game';
import { getRewardsText } from './labels';
import type { SportCategory } from './types';

/** The name of the unknown sports is hidden. */
export type SportState = 'unlocked' | 'in_research' | 'locked' | 'unknown';

/** Sports of each level, from the ones of the island to the official ones. */
export const SPORTS_BY_LEVEL = ([1, 2, 3] as SportCategory[]).map(
  category => SPORTS_IDS.filter(id => SPORTS[id].category === category));

export function getSportState(game: Game, sportId: string): SportState {
  const progress = game.sportsUnlockingProgress[sportId] ?? 0;
  if (progress === 1) {
    return 'unlocked';
  }
  if (progress > 0) {
    return 'in_research';
  }
  return game.isSportAvailable(sportId) ? 'locked' : 'unknown';
}

export function isSportKnown(game: Game, sportId: string): boolean {
  const state = getSportState(game, sportId);
  return state === 'unlocked' ||
    (state !== 'unknown' && game.unlockedModes.includes('unlock_sports'));
}

/** The official sports need a room, but not any negotiation. */
export const canChooseSport = (game: Game, sportId: string) =>
  SPORTS[sportId].category !== 3 || game.canUnlockOfficialSports();

/** Begin to negotiate a sport, the progress in the previous one being lost. */
export function startResearch(game: Game, sportId: string): void {
  const previousSport = game.getResearchedSport();
  if (previousSport !== null) {
    delete game.sportsUnlockingProgress[previousSport];
  }
  game.sportsUnlockingProgress[sportId] = START_LOBBYING;
}

export function getSportInformation(game: Game, sportId: string): string {
  const { sports, sports_menu: texts, stats } = TEXT.data;
  const { requirements, category, stats: sportStats } = SPORTS[sportId];
  const state = getSportState(game, sportId);
  const lines = [
    sports[sportId].description,
    texts.stats.replace('[STATS]', sportStats.map(stat => stats[stat]).join(', '))];
  if (requirements.length > 0) {
    lines.push(texts.requirements.replace(
      '[SPORTS]', requirements.map(id => sports[id].name).join(', ')));
  }
  if (state === 'locked' && !canChooseSport(game, sportId)) {
    lines.push(texts.official_locked);
  }
  const price = PRICE_FIGHT_SELECTION[category];
  if (price > 0) {
    lines.push(texts.price_inscription.replace('[PRICE]', TEXT.formatNumber(price)));
  }
  lines.push(getRewardsText(category));
  if (state === 'in_research') {
    lines.push(texts.progress.replace(
      '[PROGRESS]', String(Math.floor(100 * game.sportsUnlockingProgress[sportId]))));
  }
  // The user knows the duration before choosing a sport
  if ((state === 'locked' || state === 'in_research') && category !== 3) {
    lines.push((state === 'in_research' ? texts.time_left_help : texts.time_needed)
      .replace('[TIME]', String(game.getLobbyingTime(sportId))));
  }
  return lines.join('\n\n');
}
