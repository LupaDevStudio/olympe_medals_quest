/** Sounds played during the dialogs. */
import { playDialogSound, stopDialogAmbience, stopLineSound } from '../src/audio/effects';
import * as context from '../src/audio/context';

const wait = () => new Promise(resolve => setTimeout(resolve, 20));

test('the ambience continues behind the next lines, until the characters leave', async () => {
  const play = jest.spyOn(context, 'playBuffer');
  const stop = jest.spyOn(context, 'stopSound');
  playDialogSound('cutlery');
  await wait();
  // Next line, with its own sound
  stopLineSound();
  playDialogSound('meow');
  await wait();
  expect(play).toHaveBeenCalledTimes(2);
  expect(stop).not.toHaveBeenCalled();
  stopLineSound();
  await wait();
  expect(stop).toHaveBeenCalledTimes(1);
  stopDialogAmbience();
  await wait();
  expect(stop).toHaveBeenCalledTimes(2);
});
