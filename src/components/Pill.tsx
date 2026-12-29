/** Short information on a rounded background. */
import React from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { COLORS, FONT_SIZES, FontId, RADIUS, useUnit } from '../theme';
import { FittedLabel } from './Label';

const MARGIN = 8;

type Props = {
  text: string;
  width: number;
  height: number;
  size?: number;
  font?: FontId;
  color?: string;
  maxLines?: number;
  style?: StyleProp<ViewStyle>;
};

export function Pill({ text, width, height, size = FONT_SIZES.money, font, color, maxLines = 2, style }: Props) {
  const unit = useUnit();
  return (
    <View
      style={[{
        width, height, alignItems: 'center', justifyContent: 'center',
        borderRadius: Math.min(RADIUS.button * unit, height / 2), backgroundColor: COLORS.pill,
      }, style]}>
      <FittedLabel
        size={size} font={font} color={color} width={width - MARGIN * unit} height={height} maxLines={maxLines}
        align="center">
        {text}
      </FittedLabel>
    </View>
  );
}
