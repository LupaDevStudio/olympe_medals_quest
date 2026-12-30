/** Portrait of an athlete created by the user, which is drawn again after each change. */
import React from 'react';
import { View } from 'react-native';

import type { CustomAthlete } from '../../engine/customAthletes';
import { crc32 } from '../../engine/math';
import { PortraitDrawing } from '../../portraits/PortraitDrawing';
import { COLORS, LINES, RADIUS, useUnit } from '../../theme';

/** Only for the drawing: the real age is chosen in each game. */
const AGE = 20;

export function CustomPortrait({ custom, size }: { custom: CustomAthlete; size: number }) {
  const unit = useUnit();
  const { id, gender, appearance } = custom;
  return (
    <View
      style={{
        width: size, height: size, borderRadius: RADIUS.portrait * unit, overflow: 'hidden',
        backgroundColor: COLORS.portrait, borderWidth: LINES.large * 0.8 * unit,
        borderColor: COLORS.border, alignItems: 'center', justifyContent: 'flex-end',
      }}>
      <PortraitDrawing
        size={0.92 * size}
        portrait={{
          key: `custom_${crc32(JSON.stringify([gender, appearance]))}`, id, gender, age: AGE,
          mood: 'normal', appearance,
        }}
      />
    </View>
  );
}
