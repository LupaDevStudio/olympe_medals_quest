/** Musics of the game, with a transition between them. */
import { MUSICS } from '../assets/sounds';
import { USER_DATA } from '../engine/userData';

export type MusicId = string;

/** Music used while the one of some scenes does not exist. */
const CLOSEST_MUSICS: Record<string, string> = {
  olympe_ending: 'olympe',
  ariane_ending: 'ariane',
  game_1: 'game',
  game_2: 'game',
  game_3: 'game',
  game_4: 'game',
  game_5: 'game',
};
/** Music of the usual screens, which depends on the level of the sports complex. */
export const getGameMusic = (level: number): MusicId => `game_${level}`;

/** Duration of the transitions, in seconds. */
const DURATION = 1.2;
const STEP = 1 / 30;
/** The voices must be clearly heard above the music. */
const RATIO_DIALOGS = 0.5;

export type Track = {
  id: MusicId;
  isLooping: boolean;
  /** Part of the volume, between 0 and 1. */
  level: number;
  /** Given by the component playing the file. */
  setVolume?: (volume: number) => void;
};

class MusicMixer {
  tracks: Track[] = [];
  private current: MusicId = '';
  /** Volume compared to the one chosen by the user, now and after the transition. */
  private ratio = 1;
  private targetRatio = 1;
  private timer: ReturnType<typeof setInterval> | null = null;
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };

  private setTracks(tracks: Track[]): void {
    this.tracks = tracks;
    this.listeners.forEach(listener => listener());
  }

  getVolume = (track: Track) => USER_DATA.settings.music_volume * this.ratio * track.level;

  /** Apply the volume chosen by the user. */
  updateVolumes(): void {
    this.tracks.forEach(track => track.setVolume?.(this.getVolume(track)));
  }

  /** Nothing happens if this music is already being played, or if it does not exist. */
  play(id: MusicId, isLooping = true): void {
    const musicId = id in MUSICS ? id : CLOSEST_MUSICS[id] ?? id;
    if (!(musicId in MUSICS) || musicId === this.current) {
      return;
    }
    // The first music begins immediately
    const isSilent = this.tracks.every(track => track.level === 0);
    this.current = musicId;
    if (this.tracks.every(track => track.id !== musicId)) {
      this.setTracks([...this.tracks, { id: musicId, isLooping, level: isSilent ? 1 : 0 }]);
    }
    this.startTransition();
  }

  /** Reduce the music during the dialogs. */
  fadeForDialog(volume = 1): void {
    this.targetRatio = RATIO_DIALOGS * volume;
    this.startTransition();
  }

  restoreVolume(): void {
    this.targetRatio = 1;
    this.startTransition();
  }

  /** The music which does not loop is finished. */
  finish(id: MusicId): void {
    if (this.current === id) {
      this.current = '';
    }
    this.setTracks(this.tracks.filter(track => track.id !== id));
  }

  private startTransition(): void {
    this.timer = this.timer ?? setInterval(() => this.updateTransition(), 1000 * STEP);
  }

  private updateTransition(): void {
    const change = STEP / DURATION;
    this.tracks.forEach(track => {
      track.level = track.id === this.current
        ? Math.min(1, track.level + change) : Math.max(0, track.level - change);
    });
    const gap = this.targetRatio - this.ratio;
    this.ratio += Math.max(-change, Math.min(change, gap));
    this.updateVolumes();
    const tracks = this.tracks.filter(track => track.id === this.current || track.level > 0);
    if (tracks.length < this.tracks.length) {
      this.setTracks(tracks);
    }
    const isFinished = tracks.every(track => track.id === this.current && track.level === 1);
    if (isFinished && this.ratio === this.targetRatio && this.timer !== null) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }
}

export const MUSIC = new MusicMixer();
