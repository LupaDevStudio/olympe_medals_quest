/** Images of the interface. */
import React from 'react';
import { Image, ImageStyle, StyleProp } from 'react-native';

import { ICONS } from '../assets/images';

type Props = {
  /** Path of the icon in the folder of the icons, without extension. */
  name: string;
  size: number;
  /** Color replacing the one of the icon. */
  color?: string;
  style?: StyleProp<ImageStyle>;
};

export const Icon = ({ name, size, color, style }: Props) => (
  <Image
    source={ICONS[name]}
    resizeMode="contain"
    fadeDuration={0}
    tintColor={color}
    style={[{ width: size, height: size }, style]}
  />
);
