/** Text written by the user. */
import React from 'react';
import { TextInput } from 'react-native';

import { COLORS, FONTS, FONT_SIZES, LINES, RADIUS, SIZES, useUnit } from '../theme';

type Props = {
  /** Name of the field, displayed as long as it is empty. */
  label: string;
  value: string;
  onChange: (text: string) => void;
  maxLength: number;
  /** In pixels. */
  width: number;
};

export function TextField({ label, value, onChange, maxLength, width }: Props) {
  const unit = useUnit();
  return (
    <TextInput
      accessibilityLabel={label} placeholder={label} placeholderTextColor={COLORS.grayText}
      value={value} onChangeText={onChange} maxLength={maxLength} allowFontScaling={false}
      autoCapitalize="words" autoCorrect={false} autoComplete="off" returnKeyType="done"
      selectionColor={COLORS.gold}
      style={{
        width, height: SIZES.button * unit, paddingVertical: 0, paddingHorizontal: 10 * unit,
        borderRadius: RADIUS.button * unit, borderWidth: LINES.thin * unit,
        borderColor: COLORS.border, backgroundColor: COLORS.segments, color: COLORS.white,
        fontFamily: FONTS.title, fontSize: FONT_SIZES.button * unit, includeFontPadding: false,
      }}
    />
  );
}
