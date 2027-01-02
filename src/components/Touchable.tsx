/** Elements which can be pressed without having the relief of a button. */
import React, { ReactNode } from 'react';
import { AccessibilityState, Pressable, StyleProp, View, ViewStyle } from 'react-native';

import { playEffect } from '../audio/effects';
import { GuideTargetId, useGuideTarget } from '../guides/targets';

type Props = {
  /** Nothing happens if it is not defined. */
  onPress?: () => void;
  label?: string;
  role?: 'button' | 'tab' | 'radio' | 'menuitem';
  state?: AccessibilityState;
  style: StyleProp<ViewStyle>;
  pressedStyle?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
  children?: ReactNode;
};

export function Touchable({
  onPress, label, role = 'button', state, style, pressedStyle, guideId, children,
}: Props) {
  const guideTarget = useGuideTarget(guideId);
  if (onPress === undefined) {
    return (
      <View
        ref={guideTarget}
        collapsable={guideId === undefined}
        accessible={label !== undefined}
        accessibilityRole={label === undefined ? undefined : role}
        accessibilityLabel={label}
        accessibilityState={state}
        style={style}>
        {children}
      </View>
    );
  }
  return (
    <Pressable
      ref={guideTarget}
      accessibilityRole={role}
      accessibilityLabel={label}
      accessibilityState={state}
      android_disableSound
      onPress={() => {
        playEffect('click');
        onPress();
      }}
      style={({ pressed }) => [style, pressed && pressedStyle]}>
      {children}
    </Pressable>
  );
}
