/** Flashes of the cameras during the dialogs. */
import { getContent, Language, LANGUAGES } from '../src/i18n/text';
import { CAMERA_SOUND, FLASHES } from '../src/screens/dialog/CameraFlashes';

test('there are never more than three flashes a second', () => {
  const times = FLASHES.map(([time]) => time);
  times.slice(1).forEach((time, index) => expect(time - times[index]).toBeGreaterThanOrEqual(0.33));
});

test('the screen does not blink at the same time as the flashes', () => {
  for (const language of Object.keys(LANGUAGES) as Language[]) {
    const frames = Object.values(getContent(language).dialogs).flat()
      .filter(({ sound }) => sound === CAMERA_SOUND);
    expect(frames).toHaveLength(10);
    expect(frames.filter(({ shake }) => shake === 'flash')).toEqual([]);
  }
});
