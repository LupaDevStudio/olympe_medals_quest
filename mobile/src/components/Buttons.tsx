/** Buttons with the relief of the Kivy version. */
import React from 'react';
import { Image, Pressable, StyleProp, StyleSheet, Text, ViewStyle } from 'react-native';

import { ICONS } from '../generated/images';
import { COLORS, FONTS, RADIUS, TOUCH_SIZE } from '../theme';

type Props = {
  /** Text of the button, only read by the screen readers if there is an icon. */
  label: string;
  onPress: () => void;
  icon?: string;
  /** Shorter text displayed instead of the label. */
  text?: string;
  isMain?: boolean;
  style?: StyleProp<ViewStyle>;
};

export function Button({ label, onPress, icon, text = label, isMain = false, style }: Props) {
  const color = isMain ? COLORS.gold : COLORS.blue;
  const pressedColor = isMain ? COLORS.goldPressed : COLORS.bluePressed;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: pressed ? pressedColor : color, borderBottomColor: pressedColor },
        style,
      ]}>
      {icon !== undefined ? (
        <Image source={ICONS[icon]} style={styles.icon} />
      ) : (
        <Text style={[styles.label, isMain && styles.mainLabel]}>{text}</Text>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minWidth: TOUCH_SIZE,
    minHeight: TOUCH_SIZE,
    borderRadius: RADIUS,
    borderBottomWidth: 4,
    alignItems: 'center',
    justifyContent: 'center',
  },
  label: { color: COLORS.white, fontFamily: FONTS.title, fontSize: 16 },
  mainLabel: { color: COLORS.darkBlue, fontSize: 22 },
  icon: { width: 28, height: 28, resizeMode: 'contain' },
});
