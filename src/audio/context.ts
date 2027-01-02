/** Audio engine shared by the effects, the voices and the musics. */
import { AppState } from 'react-native';
import { AudioBuffer, AudioBufferSourceNode, AudioContext, AudioManager, GainNode } from 'react-native-audio-api';

let context: AudioContext | null = null;

export function getAudioContext(): AudioContext {
  if (context === null) {
    // The sounds respect the silent mode, and do not stop the music of the other applications
    AudioManager.setSystemOptions({ ios: { category: 'ambient', options: ['mixWithOthers'] } });
    context = new AudioContext();
  }
  return context;
}

/** Stop the sounds while the application is not displayed. */
export function followAppState(onChange: (isActive: boolean) => void): () => void {
  const subscription = AppState.addEventListener('change', state => {
    // Nothing to do for the state "inactive", for example when the notifications are displayed
    if (state === 'active') {
      getAudioContext().resume().catch(() => {});
      onChange(true);
    } else if (state === 'background') {
      getAudioContext().suspend().catch(() => {});
      onChange(false);
    }
  });
  return () => subscription.remove();
}

export type PlayingSound = { source: AudioBufferSourceNode; gain: GainNode };

export function playBuffer(buffer: AudioBuffer, volume: number): PlayingSound {
  const audioContext = getAudioContext();
  const source = audioContext.createBufferSource();
  const gain = audioContext.createGain();
  source.buffer = buffer;
  gain.gain.value = volume;
  source.connect(gain);
  gain.connect(audioContext.destination);
  source.start();
  return { source, gain };
}

/** Stop a sound progressively, to avoid a crackling. */
export function stopSound({ source, gain }: PlayingSound, duration = 0.06): void {
  const { currentTime } = getAudioContext();
  try {
    gain.gain.setValueAtTime(gain.gain.value, currentTime);
    gain.gain.linearRampToValueAtTime(0, currentTime + duration);
    source.stop(currentTime + duration);
  } catch {
    // The sound is already finished
  }
}
