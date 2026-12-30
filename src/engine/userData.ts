/** Data of the user: settings, achievements and saves. */
import type { Language } from '../i18n/text';
import { HERITAGE_MONEY } from './constants';
import { CustomAthlete, MAX_CUSTOM_ATHLETES } from './customAthletes';
import { Game } from './game';
import { addOnce, sum } from './math';
import type { Data, Difficulty, Heritage } from './types';

export type DialogSize = 'small' | 'normal' | 'large' | 'very_large';

export type Settings = {
  sound_volume: number;
  music_volume: number;
  voice_volume: number;
  language: Language;
  /** Whether the guides are displayed. */
  tutorial: boolean;
  dialog_size: DialogSize;
};

export type GameId = 1 | 2 | 3;
export const GAMES_IDS: GameId[] = [1, 2, 3];

export const DEFAULT_SETTINGS: Settings = {
  sound_volume: 0.5,
  music_volume: 0.4,
  voice_volume: 0.7,
  language: 'english',
  tutorial: true,
  dialog_size: 'normal',
};

type SaveFunction = (data: Data) => void;

class UserData {
  settings: Settings = { ...DEFAULT_SETTINGS };
  games: Record<GameId, Game | null> = { 1: null, 2: null, 3: null };
  /** Dialogs seen in all the games, which can be skipped. */
  seenDialogs: string[] = [];
  achievements: string[] = [];
  /** Achievements whose notification has not been displayed yet. */
  newAchievements: string[] = [];
  /** Athletes created by the user, who may appear in all the games. */
  customAthletes: CustomAthlete[] = [];
  /** In seconds. */
  totalTimePlayed = 0;
  /** Whether the user has already been asked to rate the game. */
  hasAskedReview = false;

  private saveFunction: SaveFunction = () => {};

  /** Choose where the data are written. */
  setSaveFunction(saveFunction: SaveFunction): void {
    this.saveFunction = saveFunction;
  }

  load(data: Data): void {
    this.settings = { ...DEFAULT_SETTINGS, ...data.settings };
    // The guides were only displayed once for all the games in the old saves
    const oldGuides: string[] = data.tutorial?.guides ?? [];
    for (const id of GAMES_IDS) {
      const save: Data | null | undefined = data[`game_${id}`];
      this.games[id] = save === null || save === undefined
        ? null : new Game({ finished_guides: [...oldGuides], ...save });
    }
    this.seenDialogs = data.seen_dialogs ?? [];
    this.achievements = data.achievements ?? [];
    this.newAchievements = data.new_achievements ?? [];
    this.customAthletes = data.custom_athletes ?? [];
    this.totalTimePlayed = data.total_time_played ?? 0;
    this.hasAskedReview = data.has_asked_review ?? false;
  }

  export(): Data {
    return {
      settings: this.settings,
      ...Object.fromEntries(
        GAMES_IDS.map(id => [`game_${id}`, this.games[id]?.export() ?? null])),
      seen_dialogs: this.seenDialogs,
      achievements: this.achievements,
      new_achievements: this.newAchievements,
      custom_athletes: this.customAthletes,
      total_time_played: this.totalTimePlayed,
      has_asked_review: this.hasAskedReview,
    };
  }

  save(): void {
    this.saveFunction(this.export());
  }

  get listGames(): Game[] {
    return GAMES_IDS.map(id => this.games[id]).filter(game => game !== null);
  }

  /** Whether the user has already finished a game and deserves a bonus in the next ones. */
  get hasHeritage(): boolean {
    return ['olympe_ending', 'ariane_ending'].some(id => this.achievements.includes(id));
  }

  get canStartGame(): boolean {
    return sum(GAMES_IDS.map(id => Number(this.games[id] === null))) > 0;
  }

  /** Create a game in the first free place. */
  startGame(difficulty: Difficulty, heritage: Heritage = ''): GameId {
    const id = GAMES_IDS.find(place => this.games[place] === null) ?? 3;
    this.games[id] = new Game({
      difficulty, heritage, money: heritage === 'money' ? HERITAGE_MONEY : 0,
    });
    return id;
  }

  deleteGame(id: GameId): void {
    this.games[id] = null;
  }

  /** Add an athlete created by the user, or replace the previous version. */
  saveCustomAthlete(custom: CustomAthlete): void {
    const index = this.customAthletes.findIndex(({ id }) => id === custom.id);
    if (index >= 0) {
      this.customAthletes[index] = custom;
    } else if (this.customAthletes.length < MAX_CUSTOM_ATHLETES) {
      this.customAthletes.push(custom);
    }
  }

  deleteCustomAthlete(id: string): void {
    this.customAthletes = this.customAthletes.filter(custom => custom.id !== id);
  }

  markDialogsAsSeen(dialogs: string[]): void {
    addOnce(this.seenDialogs, dialogs);
  }
}

export const USER_DATA = new UserData();
