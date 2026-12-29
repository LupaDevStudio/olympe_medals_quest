/** Medals of the FIGHT. */
import React from 'react';
import { Image } from 'react-native';

import { MEDALS } from '../assets/images';
import type { MedalType } from '../engine/types';

export const MEDALS_TYPES: MedalType[] = ['gold', 'silver', 'bronze'];

export const Medal = ({ type, size }: { type: MedalType; size: number }) => (
  <Image
    source={MEDALS[type]} resizeMode="contain" fadeDuration={0}
    style={{ width: size, height: size }}
  />
);
