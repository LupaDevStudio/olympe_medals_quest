/** Voices of the characters, played while their text is being displayed. */
import { decodeAudioData } from 'react-native-audio-api';

import { VOICES } from '../assets/sounds';
import { USER_DATA } from '../engine/userData';
import { getDialogsContext, playBuffer, PlayingSound, stopSound } from './context';
import { createSpeech, SAMPLE_RATE } from './speech';

/** Suffix of the voice used for the text between parentheses, if the character has one. */
const THOUGHTS_SUFFIX = '_thoughts';

const voices = new Map<string, Promise<Float32Array | null>>();

function loadVoice(id: string): Promise<Float32Array | null> {
  let voice = voices.get(id);
  if (voice === undefined) {
    voice = id in VOICES
      ? decodeAudioData(VOICES[id], SAMPLE_RATE)
        .then(buffer => buffer.getChannelData(0)).catch(() => null)
      : Promise.resolve(null);
    voices.set(id, voice);
  }
  return voice;
}

let currentSpeech: { sound: PlayingSound | null; isStopped: boolean } | null = null;

export function stopTalking(): void {
  if (currentSpeech !== null) {
    currentSpeech.isStopped = true;
    if (currentSpeech.sound !== null) {
      stopSound(currentSpeech.sound);
    }
    currentSpeech = null;
  }
}

/** Say a text, `delay` being the duration of a letter in seconds. */
export async function startTalking(
  text: string, voiceId: string, expression: string, delay: number,
): Promise<void> {
  stopTalking();
  const volume = USER_DATA.settings.voice_volume;
  if (volume === 0) {
    return;
  }
  const speech: typeof currentSpeech = { sound: null, isStopped: false };
  currentSpeech = speech;
  const [voice, thoughtsVoice] = await Promise.all(
    [loadVoice(voiceId), loadVoice(voiceId + THOUGHTS_SUFFIX)]);
  if (voice === null || speech.isStopped) {
    return;
  }
  const samples = createSpeech({ text, voice, thoughtsVoice, expression, delay });
  const buffer = getDialogsContext().createBuffer(1, samples.length, SAMPLE_RATE);
  buffer.copyToChannel(samples, 0);
  speech.sound = playBuffer(buffer, volume, 'dialogs');
}
