/**
 * Audio engines.
 *
 * The musics are played all the time, so their engine saves the battery, but it is late. The effects
 * and the voices need an engine which is never late, which only works while there is a sound.
 */
import { AppState } from 'react-native';
import { AudioBuffer, AudioBufferSourceNode, AudioContext, AudioManager, GainNode } from 'react-native-audio-api';

/** Time before stopping the engine of the effects after the last sound, in milliseconds. */
const DELAY_SUSPEND = 5000;

type EngineId = 'music' | 'effects';
const contexts: Partial<Record<EngineId, AudioContext>> = {};

function getContext(id: EngineId): AudioContext {
  let context = contexts[id];
  if (context === undefined) {
    // The sounds respect the silent mode, and do not stop the music of the other applications
    AudioManager.setSystemOptions({ ios: { category: 'ambient', options: ['mixWithOthers'] } });
    context = new AudioContext({ latencyHint: id === 'music' ? 'playback' : 'interactive' });
    contexts[id] = context;
  }
  return context;
}
export const getMusicContext = () => getContext('music');
export const getEffectsContext = () => getContext('effects');

const resume = (context: AudioContext) => { context.resume().catch(() => {}); };
const suspend = (context: AudioContext) => { context.suspend().catch(() => {}); };

let suspendTimer: ReturnType<typeof setTimeout> | null = null;
/** Moment when all the effects are finished. */
let endEffects = 0;

/** Stop the engine of the effects some time after the end of a sound, given in seconds. */
function suspendEffectsLater(duration: number): void {
  endEffects = Math.max(endEffects, Date.now() + 1000 * duration);
  if (suspendTimer !== null) {
    clearTimeout(suspendTimer);
  }
  suspendTimer = setTimeout(() => {
    suspendTimer = null;
    suspend(getEffectsContext());
  }, endEffects - Date.now() + DELAY_SUSPEND);
}

/** Stop the sounds while the application is not displayed. */
export function followAppState(onChange: (isActive: boolean) => void): () => void {
  const subscription = AppState.addEventListener('change', state => {
    // Nothing to do for the state "inactive", for example when the notifications are displayed
    if (state === 'active') {
      resume(getMusicContext());
      // The other engine begins with the next sound, unless it has been interrupted
      if (suspendTimer !== null) {
        resume(getEffectsContext());
      }
      onChange(true);
    } else if (state === 'background') {
      suspend(getMusicContext());
      suspend(getEffectsContext());
      onChange(false);
    }
  });
  return () => subscription.remove();
}

export type PlayingSound = { source: AudioBufferSourceNode; gain: GainNode };

export function playBuffer(buffer: AudioBuffer, volume: number): PlayingSound {
  const audioContext = getEffectsContext();
  const source = audioContext.createBufferSource();
  const gain = audioContext.createGain();
  source.buffer = buffer;
  gain.gain.value = volume;
  source.connect(gain);
  gain.connect(audioContext.destination);
  // The engine is also started if it was stopped
  source.start();
  suspendEffectsLater(buffer.duration);
  return { source, gain };
}

/** Stop a sound progressively, to avoid a crackling. */
export function stopSound({ source, gain }: PlayingSound, duration = 0.06): void {
  const { currentTime } = getEffectsContext();
  try {
    gain.gain.setValueAtTime(gain.gain.value, currentTime);
    gain.gain.linearRampToValueAtTime(0, currentTime + duration);
    source.stop(currentTime + duration);
  } catch {
    // The sound is already finished
  }
}
