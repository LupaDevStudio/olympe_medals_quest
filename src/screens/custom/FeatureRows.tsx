/** Ways to choose each part of the appearance of an athlete. */
import React from 'react';
import { View } from 'react-native';

import { IconButton } from '../../components/Button';
import { Label } from '../../components/Label';
import { SegmentedControl } from '../../components/Options';
import { Pill } from '../../components/Pill';
import { Row } from '../../components/Row';
import { Touchable } from '../../components/Touchable';
import { modulo } from '../../engine/math';
import { TEXT } from '../../i18n/text';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';

const SWATCH_SIZE = 34;
const POSITION_WIDTH = 64;
const SWITCH_WIDTH = 130;

type ShapeProps<T> = {
  name: string;
  options: readonly T[];
  selected: T;
  onSelect: (option: T) => void;
};

/** Shape chosen with two arrows, the result being visible on the portrait. */
export function ShapeRow<T extends string | null>({
  name, options, selected, onSelect,
}: ShapeProps<T>) {
  const unit = useUnit();
  const { accessibility, custom_athletes: texts } = TEXT.data;
  const index = options.indexOf(selected);
  const move = (offset: number) => onSelect(options[modulo(index + offset, options.length)]);
  const size = SIZES.skill * unit;
  return (
    <Row>
      <Label style={{ flex: 1 }}>{name}</Label>
      <IconButton
        icon="left_arrow" label={`${name}, ${accessibility.previous}`} size={size}
        onPress={() => move(-1)}
      />
      <Pill
        text={selected === null ? texts.none : `${index + 1} / ${options.length}`}
        width={POSITION_WIDTH * unit} height={size} size={FONT_SIZES.label}
      />
      <IconButton
        icon="right_arrow" label={`${name}, ${accessibility.next}`} size={size}
        onPress={() => move(1)}
      />
    </Row>
  );
}

type ColorsProps = {
  name: string;
  /** Main color and details, `null` if there is not any color. */
  colors: readonly (readonly string[] | null)[];
  selected: string | null;
  onSelect: (colors: readonly string[] | null) => void;
};

export function ColorsRow({ name, colors, selected, onSelect }: ColorsProps) {
  const unit = useUnit();
  const size = SWATCH_SIZE * unit;
  return (
    <View style={{ gap: 6 * unit }}>
      <Label>{name}</Label>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 * unit }}>
        {colors.map((color, index) => {
          const isSelected = (color?.[0] ?? null) === selected;
          return (
            <Touchable
              key={index} role="radio" label={`${name}, ${index + 1}`}
              state={{ selected: isSelected, checked: isSelected }}
              onPress={() => onSelect(color)}
              style={{
                width: size, height: size, borderRadius: size / 2, overflow: 'hidden',
                borderWidth: 3 * unit, borderColor: isSelected ? COLORS.gold : COLORS.border,
                backgroundColor: color?.[0] ?? COLORS.segments, alignItems: 'center',
                justifyContent: 'flex-end',
              }}
              pressedStyle={{ opacity: 0.7 }}>
              {color === null && (
                <View
                  style={{
                    position: 'absolute', width: size, height: 3 * unit, top: size / 2 - 4.5 * unit,
                    backgroundColor: COLORS.red, transform: [{ rotate: '45deg' }],
                  }}
                />
              )}
              {color?.[1] !== undefined && (
                <View
                  style={{ width: size, height: 0.35 * size, backgroundColor: color[1] }}
                />
              )}
            </Touchable>
          );
        })}
      </View>
    </View>
  );
}

type SwitchProps = { name: string; isSelected: boolean; onSelect: (isSelected: boolean) => void };

export function SwitchRow({ name, isSelected, onSelect }: SwitchProps) {
  const unit = useUnit();
  const { yes, no } = TEXT.data.popup;
  return (
    <Row>
      <Label style={{ flex: 1 }}>{name}</Label>
      <SegmentedControl
        options={[{ id: 'no', name: no }, { id: 'yes', name: yes }]}
        selectedId={isSelected ? 'yes' : 'no'} onSelect={id => onSelect(id === 'yes')}
        width={SWITCH_WIDTH * unit} height={34 * unit} size={FONT_SIZES.small}
      />
    </Row>
  );
}
