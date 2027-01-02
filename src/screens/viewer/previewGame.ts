/** Imaginary game used to read any dialog, which is never saved. */
import type { Athlete } from '../../engine/athlete';
import { MAX_COMPLEX_LEVEL, SPORTS, SPORTS_IDS } from '../../engine/data';
import { Game } from '../../engine/game';
import { addFirstAthlete, generateAthlete } from '../../engine/generation';
import { clamp } from '../../engine/math';
import { SportsComplex } from '../../engine/sportsComplex';
import type { Gender } from '../../engine/types';

const TRAINING_POINTS = 3;

/** All the sports and the athletes mentioned by the dialogs exist in this game. */
function createPreviewGame(): Game {
  const game = new Game();
  const official = SPORTS_IDS.find(id => SPORTS[id].category === 3)!;
  const level2 = SPORTS[official].requirements;
  const level1 = level2.flatMap(id => SPORTS[id].requirements);
  // The dialogs of the first years talk about the last sport, which must be simple
  const last = SPORTS_IDS.find(
    id => SPORTS[id].category === 1 && id !== game.firstSport && !level1.includes(id))!;
  game.sportsUnlockingProgress = Object.fromEntries(
    [...new Set([game.firstSport, ...level1, ...level2, last])].map(id => [id, 1]));
  addFirstAthlete(game, game.firstSport);
  game.team.push(generateAthlete(game, { gender: 'male' }));
  // Some lines are only said by the characters already met
  game.unlockedCharacters.push('clio');
  // Some lines comment the progress of the first athlete
  const [athlete] = game.team;
  game.previousSkills = {
    athlete_id: athlete.id,
    points: Object.fromEntries(athlete.getSkills().map(
      ([id, { points }]) => [id, Math.max(points - TRAINING_POINTS, 0)])),
  };
  return game;
}

let previewGame: Game | undefined;
export const getPreviewGame = (): Game => previewGame ??= createPreviewGame();

/** Same game with the sports complex that the user may have this year. */
export function getGameOfYear(year: number): Game {
  const level = clamp(Math.floor((year - 1) / 4), 1, MAX_COMPLEX_LEVEL);
  const game: Game = Object.create(Game.prototype);
  return Object.assign(game, getPreviewGame(), {
    sportsComplex: new SportsComplex({ current_level: level }) });
}

export const getPreviewAthlete = (gender: Gender = 'female'): Athlete =>
  getPreviewGame().team.find(athlete => athlete.gender === gender)!;
