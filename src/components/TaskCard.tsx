/** Shortcut to something that the user can do. */
import React, { ReactNode } from 'react';
import { View } from 'react-native';

import { COLORS, FONT_SIZES, LINES, RADIUS, useUnit } from '../theme';
import { AccentLine } from './Card';
import { Icon } from './Icon';
import { Label } from './Label';
import { Touchable } from './Touchable';

const MIN_HEIGHT = 60;
export const TASK_PORTRAIT_SIZE = 46;
export const TASK_ICON_SIZE = 28;

type Props = {
  image: ReactNode;
  title: string;
  subtitle: string;
  accentColor?: string;
  onPress: () => void;
};

export function TaskCard({
  image, title, subtitle, accentColor = COLORS.lightBlue, onPress,
}: Props) {
  const unit = useUnit();
  return (
    <Touchable
      onPress={onPress}
      label={`${title}. ${subtitle}`}
      style={{
        flexDirection: 'row', alignItems: 'center', gap: 12 * unit, minHeight: MIN_HEIGHT * unit,
        paddingHorizontal: 12 * unit, paddingVertical: 7 * unit, backgroundColor: COLORS.card,
        borderRadius: RADIUS.card * unit, borderWidth: LINES.thin * unit,
        borderColor: COLORS.border,
      }}
      pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
      <AccentLine color={accentColor} />
      <View style={{ width: TASK_PORTRAIT_SIZE * unit, alignItems: 'center' }}>{image}</View>
      <View style={{ flex: 1, gap: 2 * unit }}>
        <Label font="title" size={FONT_SIZES.button}>{title}</Label>
        {subtitle !== '' && (
          <Label size={FONT_SIZES.small} color={COLORS.grayText}>{subtitle}</Label>
        )}
      </View>
      <Icon name="right_arrow" size={14 * unit} />
    </Touchable>
  );
}
