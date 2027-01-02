/** Elements displayed side by side. */
import React, { ReactNode } from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { useUnit } from '../theme';

type Props = { children: ReactNode; gap?: number; style?: StyleProp<ViewStyle> };

export function Row({ children, gap = 8, style }: Props) {
  const unit = useUnit();
  return (
    <View style={[{ flexDirection: 'row', alignItems: 'center', gap: gap * unit }, style]}>
      {children}
    </View>
  );
}
