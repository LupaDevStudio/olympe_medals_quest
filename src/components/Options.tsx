/** Lists of options, of which only one is selected. */
import React from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { range } from '../engine/math';
import type { GuideTargetId } from '../guides/targets';
import { COLORS, FONT_SIZES, LINES, RADIUS, useUnit } from '../theme';
import { StackCard } from './Card';
import { Icon } from './Icon';
import { FittedLabel, Label } from './Label';
import { Touchable } from './Touchable';

/** Grid of options: maximal number of columns, and of characters in each row. */
const MAX_COLUMNS = 5;
const MAX_CHARACTERS = 55;
const OPTION_HEIGHT = 36;
const GAP = 3;

export type Option<Id extends string = string> = { id: Id; name: string };

type OptionsProps<Id extends string> = {
  options: Option<Id>[];
  selectedId: Id | '';
  onSelect: (id: Id) => void;
  /** In pixels. */
  width: number;
  /** Height of a row, in pixels. */
  height?: number;
  columns?: number;
  size?: number;
  isDisabled?: boolean;
  /** Tabs are other screens. */
  role?: 'radio' | 'tab';
  style?: StyleProp<ViewStyle>;
  /** Id of each option for the guides. */
  getGuideId?: (id: Id) => GuideTargetId;
  guideId?: GuideTargetId;
};

/** Options side by side, in one or in several rows. */
export function SegmentedControl<Id extends string>({
  options, selectedId, onSelect, width, height, columns = options.length,
  size = FONT_SIZES.label, isDisabled = false, role = 'radio', style, getGuideId, guideId,
}: OptionsProps<Id>) {
  const unit = useUnit();
  const gap = GAP * unit;
  const border = LINES.thin * 0.6 * unit;
  const rowHeight = height ?? 38 * unit;
  const optionWidth = (width - 2 * gap - (columns - 1) * gap) / columns;
  const optionHeight = rowHeight - 2 * gap;
  const rows = range(Math.ceil(options.length / columns)).map(
    index => options.slice(index * columns, (index + 1) * columns));
  return (
    <Touchable
      guideId={guideId}
      style={[{
        width, gap, padding: gap - border,
        borderWidth: border, borderColor: COLORS.border, backgroundColor: COLORS.segments,
        borderRadius: RADIUS.button * unit,
      }, style]}>
      {rows.map((row, index) => (
        <View key={index} style={{ flexDirection: 'row', gap }}>
          {row.map(({ id, name }) => {
            const isSelected = id === selectedId;
            return (
              <Touchable
                key={id}
                role={role}
                label={name}
                guideId={getGuideId?.(id)}
                state={{ selected: isSelected, checked: role === 'radio' ? isSelected : undefined, disabled: isDisabled }}
                onPress={isSelected || isDisabled ? undefined : () => onSelect(id)}
                style={{
                  width: optionWidth, height: optionHeight, alignItems: 'center',
                  justifyContent: 'center', borderRadius: (RADIUS.button - 3) * unit,
                  backgroundColor: isSelected ? COLORS.selected : undefined,
                  opacity: isDisabled ? 0.5 : 1,
                }}
                pressedStyle={{ backgroundColor: COLORS.border }}>
                <FittedLabel
                  font="title" size={size} align="center" width={0.92 * optionWidth}
                  height={0.95 * optionHeight} color={isSelected ? COLORS.white : COLORS.grayText}>
                  {name}
                </FittedLabel>
              </Touchable>
            );
          })}
        </View>
      ))}
    </Touchable>
  );
}

/** Grid of options, whose number of columns depends on the length of the names. */
export function OptionsGrid<Id extends string>(props: Omit<OptionsProps<Id>, 'columns' | 'height'>) {
  const unit = useUnit();
  const longest = Math.max(...props.options.map(({ name }) => name.length));
  const columns = Math.max(1, Math.min(
    MAX_COLUMNS, props.options.length, Math.floor(MAX_CHARACTERS / (longest + 2))));
  return (
    <SegmentedControl
      size={FONT_SIZES.small} {...props} columns={columns}
      height={(OPTION_HEIGHT + 2 * GAP) * unit}
    />
  );
}

type IconOptionProps = {
  icon: string;
  /** Name read by the screen readers. */
  label: string;
  /** Whether the name is displayed below the icon. */
  hasText?: boolean;
  isSelected: boolean;
  onPress: () => void;
  width: number;
  height: number;
  guideId?: GuideTargetId;
};

export function IconOption({
  icon, label, hasText = false, isSelected, onPress, width, height, guideId,
}: IconOptionProps) {
  const unit = useUnit();
  const color = isSelected ? COLORS.white : COLORS.grayText;
  const size = Math.min(width, height);
  const hasColors = icon.startsWith('sports/');
  return (
    <Touchable
      role="radio" label={label} guideId={guideId}
      state={{ selected: isSelected, checked: isSelected }}
      onPress={isSelected ? undefined : onPress}
      style={{
        width, height, alignItems: 'center', justifyContent: 'center', gap: 2 * unit,
        borderRadius: RADIUS.button * unit, borderWidth: LINES.thin * 0.6 * unit,
        borderColor: COLORS.border,
        backgroundColor: isSelected ? COLORS.selected : COLORS.segments,
      }}
      pressedStyle={{ backgroundColor: COLORS.border }}>
      <Icon
        name={icon} size={(hasText ? 0.44 : 0.62) * size}
        // The icons of the sports have their own colors
        {...hasColors ? { style: { opacity: isSelected ? 1 : 0.8 } } : { color }}
      />
      {hasText && (
        <FittedLabel
          size={FONT_SIZES.small} width={0.94 * width} height={0.38 * height} maxLines={1}
          align="center" color={color}>
          {label}
        </FittedLabel>
      )}
    </Touchable>
  );
}

type ChoiceCardProps = {
  title: string;
  subtitle: string;
  isSelected: boolean;
  isDisabled?: boolean;
  onPress: () => void;
  style?: StyleProp<ViewStyle>;
};

export const ChoiceCard = ({
  title, subtitle, isSelected, isDisabled = false, onPress, style,
}: ChoiceCardProps) => (
  <StackCard
    gap={3}
    label={`${title}. ${subtitle}`}
    onPress={isDisabled || isSelected ? undefined : onPress}
    backgroundColor={isSelected ? COLORS.selected : COLORS.cardInCard}
    style={[{ opacity: isDisabled ? 0.45 : 1 }, style]}>
    <Label font="title" size={FONT_SIZES.button}>{title}</Label>
    {subtitle !== '' && (
      <Label size={FONT_SIZES.small} color={isSelected ? COLORS.white : COLORS.grayText}>
        {subtitle}
      </Label>
    )}
  </StackCard>
);

type FlatIconButtonProps = {
  icon: string;
  label: string;
  onPress: () => void;
  width: number;
  height: number;
  isDisabled?: boolean;
  style?: StyleProp<ViewStyle>;
};

/** Discreet button without any relief. */
export function FlatIconButton({
  icon, label, onPress, width, height, isDisabled = false, style,
}: FlatIconButtonProps) {
  const unit = useUnit();
  return (
    <Touchable
      label={label}
      onPress={isDisabled ? undefined : onPress}
      style={[{
        width, height, alignItems: 'center', justifyContent: 'center',
        borderRadius: RADIUS.button * unit, backgroundColor: COLORS.segments,
      }, style]}
      pressedStyle={{ backgroundColor: COLORS.border }}>
      <Icon
        name={icon} size={22 * unit} color={COLORS.white} style={{ opacity: isDisabled ? 0.3 : 1 }}
      />
    </Touchable>
  );
}
