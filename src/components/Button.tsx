/**
 * Buttons with a relief, which go down when they are pressed.
 *
 * The action begins when the finger is released, and it is cancelled if the finger leaves the
 * button. A disabled button answers with another sound.
 */
import React, { ReactNode } from 'react';
import { Pressable, StyleProp, View, ViewStyle } from 'react-native';

import { EffectId, playEffect } from '../audio/effects';
import { GuideTargetId, useGuideTarget } from '../guides/targets';
import { COLORS, FONT_SIZES, RADIUS, useUnit } from '../theme';
import { Icon } from './Icon';
import { FittedLabel } from './Label';
import { Money } from './Money';

/** Height of the relief, compared to the one of the button. */
const RELIEF = 0.09;
const LIGHT = 'rgba(255, 255, 255, 0.07)';
/** Line with the price, and space above it. */
const PRICE_HEIGHT = 18;
const PRICE_MARGIN = 5;
/** Part of the width used by the text. */
const TEXT_RATIO = 0.92;

export type ButtonColor = 'blue' | 'gold' | 'red';
const BUTTON_COLORS: Record<ButtonColor, { face: string; edge: string; content: string }> = {
  blue: { face: COLORS.blue, edge: COLORS.bluePressed, content: COLORS.white },
  gold: { face: COLORS.gold, edge: COLORS.goldPressed, content: COLORS.darkBlue },
  red: { face: COLORS.red, edge: COLORS.redPressed, content: COLORS.white },
};
const DISABLED = {
  face: COLORS.disabled, edge: COLORS.disabledPressed, content: COLORS.white };

type ReliefProps = {
  /** Description read by the screen readers. */
  label: string;
  onPress: () => void;
  height: number;
  width?: number;
  color?: ButtonColor;
  isDisabled?: boolean;
  /** Sound played when the button is released. */
  effect?: EffectId;
  radius?: number;
  style?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
  children: (contentColor: string) => ReactNode;
};

/** Common part of all the buttons. */
function ReliefButton({
  label, onPress, height, width, color = 'blue', isDisabled = false, effect = 'click',
  radius = RADIUS.button, style, guideId, children,
}: ReliefProps) {
  const unit = useUnit();
  const guideTarget = useGuideTarget(guideId);
  const { face, edge, content } = isDisabled ? DISABLED : BUTTON_COLORS[color];
  const offset = height * RELIEF / 2;
  const borderRadius = radius * unit;
  const layer = (position: number): ViewStyle => ({
    position: 'absolute', left: 0, right: 0, top: position, height, borderRadius });
  return (
    <Pressable
      ref={guideTarget}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: isDisabled }}
      android_disableSound
      onPressIn={() => isDisabled && playEffect('refused')}
      onPress={() => {
        if (!isDisabled) {
          playEffect(effect);
          onPress();
        }
      }}
      style={[{ width, height }, style]}>
      {({ pressed }) => (
        <>
          <View style={[layer(offset), { backgroundColor: edge }]} />
          <View
            style={[layer(pressed && !isDisabled ? offset : -offset), {
              backgroundColor: face, alignItems: 'center', justifyContent: 'center',
            }]}>
            {!isDisabled && (
              <View
                style={{
                  position: 'absolute', left: 0, right: 0, top: 0, height: height / 2,
                  // Hiding what goes beyond the button would be slower to draw
                  borderTopLeftRadius: borderRadius, borderTopRightRadius: borderRadius,
                  backgroundColor: LIGHT,
                }}
              />
            )}
            {children(content)}
          </View>
        </>
      )}
    </Pressable>
  );
}

type ButtonProps = Omit<ReliefProps, 'children' | 'width'> & {
  width: number;
  size?: number;
  /** Icon on the left of the text. */
  icon?: string;
  /** Price displayed below the text. */
  price?: number;
};

export function Button({ size = FONT_SIZES.button, icon, price, ...props }: ButtonProps) {
  const unit = useUnit();
  const { label, width, height } = props;
  const iconSize = icon === undefined ? 0 : height / 2;
  const textHeight = price === undefined ? height : 0.55 * height;
  return (
    <ReliefButton {...props}>
      {color => (
        <>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 * unit }}>
            {icon !== undefined && <Icon name={icon} size={iconSize} color={color} />}
            <FittedLabel
              font="title" size={size} color={color} align="center" height={0.95 * textHeight}
              width={TEXT_RATIO * width - (iconSize > 0 ? iconSize + 16 * unit : 0)}>
              {label}
            </FittedLabel>
          </View>
          {price !== undefined && (
            <Money
              amount={price} height={PRICE_HEIGHT * unit} style={{ marginTop: PRICE_MARGIN * unit }}
              hasBackground={false}
            />
          )}
        </>
      )}
    </ReliefButton>
  );
}

type IconButtonProps = Omit<ReliefProps, 'children' | 'width' | 'height'> & {
  icon: string;
  size: number;
  /** Size of the icon, compared to the one of the button. */
  iconRatio?: number;
};

export const IconButton = ({ icon, size, iconRatio = 0.5, ...props }: IconButtonProps) => (
  <ReliefButton {...props} width={size} height={size}>
    {color => <Icon name={icon} size={iconRatio * size} color={color} />}
  </ReliefButton>
);
