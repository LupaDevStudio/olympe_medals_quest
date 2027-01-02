import { MUSICS } from '../src/assets/sounds';
import { getGameMusic, MUSIC } from '../src/audio/music';
import sportsComplex from '../resources/sports_complex.json';

const getCurrent = () => MUSIC.tracks.map(track => track.id);

test('each level of the sports complex has its music', () => {
  jest.useFakeTimers();
  for (const level of Object.keys(sportsComplex)) {
    const id = getGameMusic(Number(level));
    MUSIC.play(id);
    jest.advanceTimersByTime(3000);
    // The previous music of the menus is used while this one does not exist
    expect(getCurrent()).toEqual([id in MUSICS ? id : 'game']);
  }
  jest.useRealTimers();
});
