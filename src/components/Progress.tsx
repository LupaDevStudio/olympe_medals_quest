/** Bars showing the progress of the goals and the fatigue of the athletes. */
import React from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { MIN_FATIGUE_TIRED } from '../engine/constants';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, RADIUS, useUnit } from '../theme';
import { FittedLabel, Label } from './Label';
import { Row } from './Row';

/** The fatigue begins to be important, before being too high. */
const MIN_FATIGUE_WARNING = 0.4;
const FATIGUE_BAR_HEIGHT = 9;
const FATIGUE_MARGIN = 10;

type BarProps = { ratio: number; color: string; height: number };

const BarPart = ({ ratio, color, height }: BarProps) => (
  <View
    style={{
      position: 'absolute', left: 0, height, borderRadius: height / 2, backgroundColor: color,
      width: `${100 * Math.min(ratio, 1)}%`, minWidth: ratio > 0 ? height : 0,
    }}
  />
);

const Bar = ({ parts, height }: { parts: Omit<BarProps, 'height'>[]; height: number }) => (
  <View
    style={{
      flex: 1, height, borderRadius: height / 2, backgroundColor: COLORS.track,
      overflow: 'hidden',
    }}>
    {parts.map((part, index) => <BarPart key={index} {...part} height={height} />)}
  </View>
);

export function ProgressBar({ ratio, color = COLORS.gold }: { ratio: number; color?: string }) {
  const unit = useUnit();
  return <Row><Bar parts={[{ ratio, color }]} height={6 * unit} /></Row>;
}

type GoalRowProps = { text: string; progressText: string; ratio: number };

/** Goal with its progress, which is green once it is reached. */
export function GoalRow({ text, progressText, ratio }: GoalRowProps) {
  const unit = useUnit();
  const color = ratio >= 1 ? COLORS.gain : COLORS.gold;
  return (
    <View accessible style={{ gap: 5 * unit }}>
      <Row>
        <Label style={{ flex: 1 }}>{text}</Label>
        <Label color={color} align="right">{progressText}</Label>
      </Row>
      <ProgressBar ratio={ratio} color={color} />
    </View>
  );
}

function getFatigueColor(fatigue: number): string {
  if (fatigue >= MIN_FATIGUE_TIRED) {
    return COLORS.red;
  }
  return fatigue >= MIN_FATIGUE_WARNING ? COLORS.gold : COLORS.gain;
}

function getFatigueParts(fatigue: number, newFatigue?: number): Omit<BarProps, 'height'>[] {
  if (newFatigue === undefined) {
    return [{ ratio: fatigue, color: getFatigueColor(fatigue) }];
  }
  // An increase is never a good news
  const changeColor = newFatigue < fatigue
    ? COLORS.gain : getFatigueColor(Math.max(newFatigue, MIN_FATIGUE_WARNING));
  return [
    { ratio: Math.max(fatigue, newFatigue), color: changeColor },
    { ratio: Math.min(fatigue, newFatigue), color: COLORS.white }];
}

type FatigueProps = {
  fatigue: number;
  /** Fatigue after the activities. */
  newFatigue?: number;
  /** Whether the bar is below the text. */
  isVertical?: boolean;
  hasBackground?: boolean;
  size?: number;
  width?: number;
  height: number;
  style?: StyleProp<ViewStyle>;
};

export function FatigueBar({
  fatigue, newFatigue, isVertical = false, hasBackground = true, size = FONT_SIZES.small, width,
  height, style,
}: FatigueProps) {
  const unit = useUnit();
  const name = TEXT.data.general.fatigue;
  const margin = hasBackground ? FATIGUE_MARGIN * unit : 0;
  const description = [fatigue, ...newFatigue === undefined ? [] : [newFatigue]]
    .map(value => `${Math.round(100 * value)}${TEXT.percentUnit}`).join(' -> ');
  return (
    <View
      accessible
      accessibilityLabel={`${name}${TEXT.colon}${description}`}
      style={[{
        width, height, alignItems: 'center', gap: (isVertical ? 5 : FATIGUE_MARGIN) * unit,
        flexDirection: isVertical ? 'column' : 'row',
        justifyContent: 'center', paddingHorizontal: margin,
        borderRadius: Math.min(RADIUS.button * unit, height / 2),
        backgroundColor: hasBackground ? COLORS.pill : undefined,
      }, style]}>
      {isVertical && width !== undefined ? (
        <FittedLabel
          size={size} width={width - 2 * margin} height={height} maxLines={1}>
          {name}
        </FittedLabel>
      ) : <Label size={size} lines={1}>{name}</Label>}
      <View style={isVertical ? { alignSelf: 'stretch', flexDirection: 'row' } : { flex: 1, flexDirection: 'row' }}>
        <Bar parts={getFatigueParts(fatigue, newFatigue)} height={FATIGUE_BAR_HEIGHT * unit} />
      </View>
    </View>
  );
}
