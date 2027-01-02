/** Portrait of an athlete. */
import React, { memo, useEffect, useState } from 'react';
import { Image, View } from 'react-native';

import type { Athlete } from '../engine/athlete';
import type { Mood } from '../engine/types';
import { getPortraitKey, PORTRAITS, usePortraitImage } from './images';
import { PortraitDrawing } from './PortraitDrawing';

type Props = { athlete: Athlete; mood?: Mood; size: number };

export const Portrait = memo(({ athlete, mood = athlete.mood, size }: Props) => {
  const { id, gender, age, appearance } = athlete;
  const key = getPortraitKey(id, age, mood);
  const image = usePortraitImage(key);
  // The drawing stays below the image until it is loaded, so that the portrait never disappears
  const [drawnKey, setDrawnKey] = useState(image === undefined ? key : '');
  if (image === undefined && drawnKey !== key) {
    setDrawnKey(key);
  }
  useEffect(() => {
    if (image === undefined) {
      PORTRAITS.request([{ key, id, gender, age, mood, appearance }]);
    }
  }, [image, key, id, gender, age, mood, appearance]);
  return (
    <View style={{ width: size, height: size }}>
      {drawnKey === key && (
        <PortraitDrawing portrait={{ key, id, gender, age, mood, appearance }} size={size} />
      )}
      {image !== undefined && (
        <Image
          source={{ uri: image }} fadeDuration={0} onLoad={() => setDrawnKey('')}
          style={{ position: 'absolute', width: size, height: size }}
        />
      )}
    </View>
  );
});
