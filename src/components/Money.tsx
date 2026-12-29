/** Amounts of money, with the icon of the currency. */
import React from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, RADIUS, useUnit } from '../theme';
import { Icon } from './Icon';
import { Label } from './Label';

/** The coin has the same size everywhere, whatever the height of its background. */
const ICON_SIZE = 16;

type Props = {
  amount: number;
  /** Money remaining after the expenses, displayed after an arrow. */
  remaining?: number;
  /** The gains are green, and the expenses are red. */
  mode?: 'gain' | 'expense' | 'salary' | 'recruit';
  width?: number;
  height: number;
  size?: number;
  color?: string;
  hasBackground?: boolean;
  style?: StyleProp<ViewStyle>;
};

function getMoneyText({ amount, remaining, mode }: Pick<Props, 'amount' | 'remaining' | 'mode'>) {
  const { general } = TEXT.data;
  const prefix = mode === undefined ? '' : {
    gain: '+ ', expense: '- ', salary: general.salary, recruit: general.recruit,
  }[mode];
  const suffix = remaining === undefined ? '' : ` -> ${TEXT.formatShortMoney(remaining)}`;
  return prefix + TEXT.formatShortMoney(amount) + suffix;
}

export function Money({
  amount, remaining, mode, width, height, size = FONT_SIZES.money, color = COLORS.white,
  hasBackground = true, style,
}: Props) {
  const unit = useUnit();
  const text = getMoneyText({ amount, remaining, mode });
  const textColor = mode === 'gain' ? COLORS.gain : mode === 'expense' ? COLORS.expense : color;
  return (
    <View
      accessible
      accessibilityLabel={TEXT.spellCurrency(TEXT.addCurrency(text))}
      style={[{
        width, height, flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
        gap: 3 * unit, borderRadius: Math.min(RADIUS.button * unit, height / 2),
        backgroundColor: hasBackground ? COLORS.pill : undefined,
      }, style]}>
      <Label size={size} color={textColor} lines={1}>{text}</Label>
      <Icon name="money" size={ICON_SIZE * unit} color={COLORS.gold} />
    </View>
  );
}
