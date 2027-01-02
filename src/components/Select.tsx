/** Lists of choices which are unfolded when they are pressed. */
import React, { useRef } from 'react';
import { Pressable, ScrollView, StyleProp, View, ViewStyle } from 'react-native';

import { Overlay, OVERLAYS, useOverlays } from '../app/overlays';
import { playEffect } from '../audio/effects';
import { HostView, measureInApp } from '../guides/targets';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, useLayout, useUnit } from '../theme';
import { Icon } from './Icon';
import { FittedLabel, Label } from './Label';
import type { Option } from './Options';
import { Row } from './Row';

const OPTION_HEIGHT = 38;
const PADDING = 5;
const OPTIONS_GAP = 3;
/** Space between the button and its list. */
const LIST_GAP = 5;

type Position = { x: number; y: number; width: number; height: number };
type ListProps<Id extends string> = {
  options: Option<Id>[];
  selectedId: Id;
  size: number;
  onSelect: (id: Id) => void;
  /** Position of the button in the application. */
  button: Position;
  overlay: Overlay;
};

function OptionsList<Id extends string>({
  options, selectedId, size, onSelect, button, overlay,
}: ListProps<Id>) {
  const { unit, height, insets } = useLayout();
  const windowHeight = height + insets.top + insets.bottom;
  const gap = LIST_GAP * unit;
  const listHeight = (options.length * (OPTION_HEIGHT + OPTIONS_GAP) - OPTIONS_GAP +
    2 * PADDING) * unit;
  // The list is on the side with enough space
  const spaceBelow = windowHeight - insets.bottom - button.y - button.height - 2 * gap;
  const spaceAbove = button.y - insets.top - 2 * gap;
  const isBelow = spaceBelow >= listHeight || spaceBelow >= spaceAbove;
  const maxHeight = Math.min(listHeight, isBelow ? spaceBelow : spaceAbove);
  return (
    <Pressable
      accessibilityLabel={TEXT.data.popup.close}
      onPress={() => overlay.close()}
      style={{ flex: 1 }}>
      <View
        style={{
          position: 'absolute', left: button.x, width: button.width, height: maxHeight,
          top: isBelow ? button.y + button.height + gap : button.y - gap - maxHeight,
          backgroundColor: COLORS.select, borderRadius: RADIUS.button * unit,
          borderWidth: LINES.thin * unit, borderColor: COLORS.gold, overflow: 'hidden',
          elevation: 6,
        }}>
        <ScrollView
          contentContainerStyle={{
            padding: (PADDING - LINES.thin) * unit, gap: OPTIONS_GAP * unit,
          }}>
          {options.map(({ id, name }) => (
            <Pressable
              key={id}
              accessibilityRole="menuitem"
              accessibilityState={{ selected: id === selectedId }}
              android_disableSound
              onPress={() => {
                playEffect('click');
                if (overlay.close() && id !== selectedId) {
                  onSelect(id);
                }
              }}
              style={({ pressed }) => ({
                height: OPTION_HEIGHT * unit, justifyContent: 'center',
                paddingHorizontal: 12 * unit, borderRadius: RADIUS.small * unit,
                backgroundColor: pressed
                  ? COLORS.bluePressed : id === selectedId ? COLORS.selected : undefined,
              })}>
              <Label size={size}>{name}</Label>
            </Pressable>
          ))}
        </ScrollView>
      </View>
    </Pressable>
  );
}

type Props<Id extends string> = {
  /** Description read by the screen readers. */
  label: string;
  options: Option<Id>[];
  selectedId: Id;
  onSelect: (id: Id) => void;
  width: number;
  height: number;
  size?: number;
  style?: StyleProp<ViewStyle>;
};

export function Select<Id extends string>({
  label, options, selectedId, onSelect, width, height, size = FONT_SIZES.button, style,
}: Props<Id>) {
  const unit = useUnit();
  const button = useRef<HostView>(null);
  const list = useRef<Overlay | null>(null);
  const isOpen = useOverlays().some(overlay => overlay === list.current);
  const name = options.find(option => option.id === selectedId)?.name ?? '';
  const open = () => {
    playEffect('click');
    if (button.current === null) {
      return;
    }
    measureInApp(button.current, (x, y, buttonWidth, buttonHeight) => {
      list.current = OVERLAYS.open({
        isMenu: true,
        onBack: overlay => overlay.close(),
        render: overlay => (
          <OptionsList
            options={options} selectedId={selectedId} size={size} onSelect={onSelect}
            overlay={overlay} button={{ x, y, width: buttonWidth, height: buttonHeight }}
          />
        ),
      });
    });
  };
  return (
    <Pressable
      ref={button}
      accessibilityRole="button"
      accessibilityLabel={`${label} ${name}`}
      accessibilityState={{ expanded: isOpen }}
      android_disableSound
      onPress={open}
      style={({ pressed }) => [{
        width, height, flexDirection: 'row', alignItems: 'center',
        justifyContent: 'space-between', paddingLeft: 12 * unit, paddingRight: 10 * unit,
        borderRadius: RADIUS.button * unit, borderWidth: LINES.thin * 0.7 * unit,
        borderColor: isOpen ? COLORS.gold : COLORS.selectBorder,
        backgroundColor: pressed ? COLORS.selectPressed : COLORS.select,
      }, style]}>
      <FittedLabel size={size} width={width - 46 * unit} height={0.9 * height}>{name}</FittedLabel>
      <Icon
        name="right_arrow" size={15 * unit} color={isOpen ? COLORS.gold : COLORS.white}
        style={{ transform: [{ rotate: isOpen ? '-90deg' : '90deg' }] }}
      />
    </Pressable>
  );
}

type SortProps<Id extends string> = {
  options: Option<Id>[];
  selectedId: Id;
  onSelect: (id: Id) => void;
  width: number;
};

/** Choice of the order of a list. */
export function SortControl<Id extends string>({
  options, selectedId, onSelect, width,
}: SortProps<Id>) {
  const unit = useUnit();
  return (
    <Row gap={0} style={{ width }}>
      <Label color={COLORS.grayText} style={{ flex: 1 }}>{TEXT.data.team.sort_by}</Label>
      <Select
        label={TEXT.data.team.sort_by} options={options} selectedId={selectedId}
        onSelect={onSelect} width={width / 2} height={32 * unit} size={FONT_SIZES.label}
      />
    </Row>
  );
}
