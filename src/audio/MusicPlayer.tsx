/** Component playing the musics. Nothing is displayed. */
import React, { useEffect, useRef, useSyncExternalStore } from 'react';
import { Audio, AudioTagHandle } from 'react-native-audio-api';

import { MUSICS } from '../assets/sounds';
import { followAppState, getAudioContext } from './context';
import { MUSIC, Track } from './music';

function TrackPlayer({ track }: { track: Track }) {
  const handle = useRef<AudioTagHandle>(null);
  useEffect(() => {
    track.setVolume = volume => handle.current?.setVolume(volume);
    return () => { track.setVolume = undefined; };
  }, [track]);
  useEffect(() => followAppState(isActive =>
    isActive ? handle.current?.play() : handle.current?.pause()), []);
  return (
    <Audio
      ref={handle}
      context={getAudioContext()}
      source={MUSICS[track.id]}
      autoPlay
      loop={track.isLooping}
      volume={MUSIC.getVolume(track)}
      onEnded={() => MUSIC.finish(track.id)}
    />
  );
}

export function MusicPlayer() {
  const tracks = useSyncExternalStore(MUSIC.subscribe, () => MUSIC.tracks);
  return <>{tracks.map(track => <TrackPlayer key={track.id} track={track} />)}</>;
}
