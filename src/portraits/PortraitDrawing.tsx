/** Drawing of a portrait, made of many shapes. */
import React, { memo, Ref } from 'react';
import Svg, { ClipPath, Defs, Path, RadialGradient, Stop } from 'react-native-svg';

import { BLUSH, drawPortrait, VIEW_BOX } from './drawing';
import type { PortraitRequest } from './images';

type Props = { portrait: PortraitRequest; size: number; svgRef?: Ref<Svg> };

export const PortraitDrawing = memo(({ portrait, size, svgRef }: Props) => {
  const { key, id, gender, age, mood, appearance } = portrait;
  const shapes = drawPortrait(id, gender, age, mood, appearance);
  const clips = [...new Set(shapes.flatMap(({ clip }) => clip === undefined ? [] : [clip]))];
  return (
    <Svg
      ref={svgRef} width={size} height={size} viewBox={VIEW_BOX} strokeLinecap="round"
      strokeLinejoin="round">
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
}, (previous, next) => previous.portrait.key === next.portrait.key && previous.size === next.size);
