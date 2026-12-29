/** Texts of the interface. */
import React, { ReactNode } from 'react';
import { StyleProp, Text, TextStyle } from 'react-native';

import { COLORS, fitText, FONT_SIZES, FontId, FONTS, getCenteringOffset, getLineHeight, useUnit } from '../theme';

const ACCENT_RATIO = 0.2;

type Props = {
  children: ReactNode;
  /** Size of the letters, in units. */
  size?: number;
  font?: FontId;
  color?: string;
  align?: 'left' | 'center' | 'right';
  /** Maximal number of lines, the end of the text being hidden beyond. */
  lines?: number;
  style?: StyleProp<TextStyle>;
  /** Titles are announced by the screen readers. */
  isHeader?: boolean;
};

export function Label({
  children, size = FONT_SIZES.label, font = 'text', color = COLORS.white, align = 'left', lines,
  style, isHeader = false,
}: Props) {
  const unit = useUnit();
  // The accents of the capital letters go beyond the line, and must not be cut
  const accentSpace = ACCENT_RATIO * size * unit;
  const offset = getCenteringOffset(font, size * unit);
  return (
    <Text
      allowFontScaling={false}
      accessibilityRole={isHeader ? 'header' : undefined}
      numberOfLines={lines}
      style={[{
        color, fontFamily: FONTS[font], fontSize: size * unit, textAlign: align,
        includeFontPadding: false, lineHeight: getLineHeight(font, size * unit),
        paddingTop: accentSpace, marginTop: offset - accentSpace, marginBottom: -offset,
      }, style]}>
      {children}
    </Text>
  );
}

type FittedProps = Omit<Props, 'children' | 'lines'> & {
  children: string;
  /** Space available, in pixels. */
  width: number;
  height: number;
  maxLines?: number;
};

/** Text whose size is reduced to be entirely visible in a given space. */
export function FittedLabel({
  children, width, height, maxLines, size = FONT_SIZES.label, font = 'text', style, ...props
}: FittedProps) {
  const unit = useUnit();
  const fitted = fitText(children, { font, size: size * unit, width, height, maxLines });
  return (
    <Label
      {...props} font={font} size={fitted.size / unit} lines={fitted.lines}
      style={[{ maxWidth: width }, style]}>
      {children}
    </Label>
  );
}
