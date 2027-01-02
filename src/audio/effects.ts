/** Short sounds of the interface and of the dialogs. */
import type { AudioBuffer } from 'react-native-audio-api';

import { DIALOG_SOUNDS, EFFECTS, SHAKE_SOUNDS } from '../assets/sounds';
import { USER_DATA } from '../engine/userData';
import type { ReportEvent } from '../engine/types';
import { getEffectsContext, playBuffer, PlayingSound, SoundEngineId, stopSound } from './context';

export type EffectId =
  | 'achievement' | 'back' | 'click' | 'crowd' | 'defeat' | 'fight_start' | 'injury'
  | 'medal_bronze' | 'medal_gold' | 'medal_silver' | 'objective' | 'page' | 'popup' | 'refused'
  | 'score' | 'victory';

/** Sound of each event of the report of the trimester. */
const REPORT_EFFECTS: Record<string, EffectId> = {
  sport_unlocked: 'objective',
  first_sport_unlocked: 'objective',
};
const SHAKES: Record<string, string> = { medium: 'tchak', strong: 'bom', weak: 'pat' };

const buffers = new Map<number, Promise<AudioBuffer | null>>();

/** Decode a file the first time it is needed. */
function loadBuffer(file: number): Promise<AudioBuffer | null> {
  let buffer = buffers.get(file);
  if (buffer === undefined) {
    // The game can continue without its sounds
    buffer = getEffectsContext().decodeAudioData(file).catch(() => null);
    buffers.set(file, buffer);
  }
  return buffer;
}

async function playFile(
  file: number | undefined, engine: SoundEngineId = 'effects',
): Promise<PlayingSound | null> {
  const volume = USER_DATA.settings.sound_volume;
  if (file === undefined || volume === 0) {
    return null;
  }
  const buffer = await loadBuffer(file);
  try {
    return buffer === null ? null : playBuffer(buffer, volume, engine);
  } catch {
    return null;
  }
}

/** Prepare the effects, so that the first ones are not late. */
export function loadEffects(): void {
  Object.values(EFFECTS).forEach(loadBuffer);
}

export function playEffect(id: EffectId): void {
  playFile(EFFECTS[id]);
}

export function playShake(type: string): void {
  playFile(SHAKE_SOUNDS[SHAKES[type]], 'dialogs');
}

/** Play the sound of the most important event of the trimester. */
export function playReportEffect(report: ReportEvent[]): void {
  const effect = Object.keys(REPORT_EFFECTS).find(code => report.some(event => event.code === code));
  if (effect !== undefined) {
    playEffect(REPORT_EFFECTS[effect]);
  }
}

/** Sounds of the dialogs which continue behind the next lines. */
const AMBIENCES = [
  'applause', 'bubbles', 'cutlery', 'drops', 'fans', 'pans', 'party', 'sea', 'ship_horn',
  'snores', 'wheel'];
const AMBIENCE_FADE = 0.5;

type DialogSound = Promise<PlayingSound | null> | null;
let lineSound: DialogSound = null;
let ambience: DialogSound = null;

/** Only one sound and one ambience of the dialogs are played at the same time. */
export function playDialogSound(id: string): void {
  if (AMBIENCES.includes(id)) {
    stopDialogAmbience();
    ambience = playFile(DIALOG_SOUNDS[id], 'dialogs');
  } else {
    stopLineSound();
    lineSound = playFile(DIALOG_SOUNDS[id], 'dialogs');
  }
}

/** Stop the sound of the current line, but not the ambience. */
export function stopLineSound(): void {
  lineSound?.then(sound => sound !== null && stopSound(sound));
  lineSound = null;
}

/** Stop the ambience when the characters leave the place. */
export function stopDialogAmbience(): void {
  ambience?.then(sound => sound !== null && stopSound(sound, AMBIENCE_FADE));
  ambience = null;
}

export function stopDialogSounds(): void {
  stopLineSound();
  stopDialogAmbience();
}
