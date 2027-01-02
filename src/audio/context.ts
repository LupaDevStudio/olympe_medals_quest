/**
 * Audio engines.
 *
 * The musics are played all the time, so their engine saves the battery, but it is late. The effects
 * need an engine which is never late, but this one crackles when the phone is busy: the dialogs have
 * another one, with a small delay. Both of them only work while there is a sound.
 */
import { AppState } from 'react-native';
import { AudioBuffer, AudioBufferSourceNode, AudioContext, AudioManager, GainNode } from 'react-native-audio-api';

/** Time before stopping the engine of the effects after the last sound, in milliseconds. */
const DELAY_SUSPEND = 5000;

type EngineId = 'music' | 'effects' | 'dialogs';
export type SoundEngineId = Exclude<EngineId, 'music'>;
const LATENCIES = { music: 'playback', effects: 'interactive', dialogs: 'balanced' } as const;
const contexts: Partial<Record<EngineId, AudioContext>> = {};

function getContext(id: EngineId): AudioContext {
  let context = contexts[id];
  if (context === undefined) {
    // The sounds respect the silent mode, and do not stop the music of the other applications
    AudioManager.setSystemOptions({ ios: { category: 'ambient', options: ['mixWithOthers'] } });
    context = new AudioContext({ latencyHint: LATENCIES[id] });
    contexts[id] = context;
  }
  return context;
}
export const getMusicContext = () => getContext('music');
export const getEffectsContext = () => getContext('effects');
export const getDialogsContext = () => getContext('dialogs');

const resume = (context: AudioContext) => { context.resume().catch(() => {}); };
const suspend = (context: AudioContext) => { context.suspend().catch(() => {}); };

/** Engines which are working, with the moment when all their sounds are finished. */
const activeEngines = new Map<SoundEngineId, { end: number; timer: ReturnType<typeof setTimeout> }>();

/** Stop an engine some time after the end of a sound, given in seconds. */
function suspendLater(id: SoundEngineId, duration: number): void {
  const previous = activeEngines.get(id);
  clearTimeout(previous?.timer);
  const end = Math.max(previous?.end ?? 0, Date.now() + 1000 * duration);
  const timer = setTimeout(() => {
    activeEngines.delete(id);
    suspend(getContext(id));
  }, end - Date.now() + DELAY_SUSPEND);
  activeEngines.set(id, { end, timer });
}

/** Stop the sounds while the application is not displayed. */
export function followAppState(onChange: (isActive: boolean) => void): () => void {
  const subscription = AppState.addEventListener('change', state => {
    // Nothing to do for the state "inactive", for example when the notifications are displayed
    if (state === 'active') {
      resume(getMusicContext());
      // The other engines begin with the next sound, unless they have been interrupted
      activeEngines.forEach((_, id) => resume(getContext(id)));
      onChange(true);
    } else if (state === 'background') {
      suspend(getMusicContext());
      activeEngines.forEach((_, id) => suspend(getContext(id)));
      onChange(false);
    }
  });
  return () => subscription.remove();
}

export type PlayingSound = { source: AudioBufferSourceNode; gain: GainNode; engine: SoundEngineId };

export function playBuffer(
  buffer: AudioBuffer, volume: number, engine: SoundEngineId = 'effects',
): PlayingSound {
  const audioContext = getContext(engine);
  const source = audioContext.createBufferSource();
  const gain = audioContext.createGain();
  source.buffer = buffer;
  gain.gain.value = volume;
  source.connect(gain);
  gain.connect(audioContext.destination);
  // The engine is also started if it was stopped
  source.start();
  suspendLater(engine, buffer.duration);
  return { source, gain, engine };
}

/** Stop a sound progressively, to avoid a crackling. */
export function stopSound({ source, gain, engine }: PlayingSound, duration = 0.06): void {
  const { currentTime } = getContext(engine);
  try {
    gain.gain.setValueAtTime(gain.gain.value, currentTime);
    gain.gain.linearRampToValueAtTime(0, currentTime + duration);
    source.stop(currentTime + duration);
  } catch {
    // The sound is already finished
  }
}
