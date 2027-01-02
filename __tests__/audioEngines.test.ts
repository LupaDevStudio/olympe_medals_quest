/** The engine of the effects must not work all the time, to save the battery. */
import { AudioBuffer, AudioContext } from 'react-native-audio-api';

import { getDialogsContext, getEffectsContext, getMusicContext, playBuffer } from '../src/audio/context';

const buffer = { duration: 2 } as AudioBuffer;

test('the engine of the effects is stopped some seconds after the last sound', () => {
  jest.useFakeTimers();
  const effects = jest.spyOn(getEffectsContext() as AudioContext, 'suspend');
  const music = jest.spyOn(getMusicContext() as AudioContext, 'suspend');
  playBuffer(buffer, 1);
  jest.advanceTimersByTime(4000);
  // Another sound begins before
  playBuffer(buffer, 1);
  jest.advanceTimersByTime(6000);
  expect(effects).not.toHaveBeenCalled();
  jest.advanceTimersByTime(2000);
  expect(effects).toHaveBeenCalledTimes(1);
  // A long sound is never cut by a short one
  playBuffer({ ...buffer, duration: 20 } as AudioBuffer, 1);
  playBuffer(buffer, 1);
  jest.advanceTimersByTime(20000);
  expect(effects).toHaveBeenCalledTimes(1);
  jest.advanceTimersByTime(6000);
  expect(effects).toHaveBeenCalledTimes(2);
  expect(music).not.toHaveBeenCalled();
  jest.useRealTimers();
});

test('the dialogs have their own engine, stopped in the same way', () => {
  jest.useFakeTimers();
  const effects = jest.spyOn(getEffectsContext() as AudioContext, 'suspend').mockClear();
  const dialogs = jest.spyOn(getDialogsContext() as AudioContext, 'suspend');
  playBuffer(buffer, 1, 'dialogs');
  jest.advanceTimersByTime(8000);
  expect(dialogs).toHaveBeenCalledTimes(1);
  expect(effects).not.toHaveBeenCalled();
  jest.useRealTimers();
});
