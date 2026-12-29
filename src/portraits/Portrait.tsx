/** Portrait of an athlete. */
import React, { memo, useRef } from 'react';
import { Image } from 'react-native';
import Svg, { ClipPath, Defs, Path, RadialGradient, Stop } from 'react-native-svg';

import type { Athlete } from '../engine/athlete';
import type { Mood } from '../engine/types';
import { BLUSH, drawPortrait, VIEW_BOX } from './drawing';
import { getAgeStage } from './features';

/** Size in pixels of the images kept in memory. */
const IMAGE_SIZE = 300;
/** Time to be sure that the drawing is visible, in milliseconds. */
const EXPORT_DELAY = 400;

/** Portraits already drawn, which are displayed again much faster as images. */
const images = new Map<string, string>();

type Props = { athlete: Athlete; mood?: Mood; size: number };

export const Portrait = memo(({ athlete, mood = athlete.mood, size }: Props) => {
  const { id, gender, age } = athlete;
  const key = `${id}_${getAgeStage(age)}_${mood}`;
  const drawing = useRef<Svg>(null);
  const image = images.get(key);
  if (image !== undefined) {
    return <Image source={{ uri: image }} style={{ width: size, height: size }} fadeDuration={0} />;
  }

  const shapes = drawPortrait(id, gender, age, mood);
  const clips = [...new Set(shapes.flatMap(({ clip }) => clip === undefined ? [] : [clip]))];
  const exportImage = () => setTimeout(() => {
    drawing.current?.toDataURL?.(
      data => { images.set(key, `data:image/png;base64,${data.replace(/\s/g, '')}`); },
      { width: IMAGE_SIZE, height: IMAGE_SIZE });
  }, EXPORT_DELAY);
  return (
    <Svg
      ref={drawing} width={size} height={size} viewBox={VIEW_BOX} strokeLinecap="round"
      strokeLinejoin="round" onLayout={exportImage}>
      <Defs>
        <RadialGradient id={BLUSH}>
          <Stop offset="0" stopColor="#ee5a62" stopOpacity="0.42" />
          <Stop offset="1" stopColor="#ee5a62" stopOpacity="0" />
        </RadialGradient>
        {clips.map((clip, index) => (
          <ClipPath key={index} id={`${key}_${index}`}>
            <Path d={clip} />
          </ClipPath>
        ))}
      </Defs>
      {shapes.map(({ clip, fill = 'none', ...shape }, index) => (
        <Path
          key={index}
          {...shape}
          fill={fill === BLUSH ? `url(#${BLUSH})` : fill}
          clipPath={clip === undefined ? undefined : `url(#${key}_${clips.indexOf(clip)})`}
        />
      ))}
    </Svg>
  );
});
