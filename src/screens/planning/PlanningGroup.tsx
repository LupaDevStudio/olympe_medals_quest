/**
 * Athletes whose planning does not have to be chosen, in a card which is usually folded.
 *
 * The card is made of several pieces, one for each athlete, so that the list stays smooth.
 */
import React, { ReactNode } from 'react';
import { View } from 'react-native';

import { Card } from '../../components/Card';
import { Money } from '../../components/Money';
import type { Athlete } from '../../engine/athlete';
import { sum } from '../../engine/math';
import { COLORS, LINES, RADIUS, SIZES, useUnit } from '../../theme';

const MONEY_WIDTH = 0.3;
/** Space on the sides of the athletes, with the border. */
const SIDE_MARGIN = 7;

type Props = {
  title: string;
  athletes: Athlete[];
  width: number;
  isFolded: boolean;
  onFold: () => void;
  /** Details displayed above the athletes. */
  children?: ReactNode;
};

export function PlanningGroup({ title, athletes, width, isFolded, onFold, children }: Props) {
  const unit = useUnit();
  const money = sum(athletes.map(athlete => athlete.getTrimesterMoney()));
  const moneyWidth = MONEY_WIDTH * width;
  return (
    <Card
      width={width} title={`${title} (${athletes.length})`} isFolded={isFolded} onFold={onFold}
      hasLine={false}
      style={isFolded ? undefined : {
        borderBottomWidth: 0, borderBottomLeftRadius: 0, borderBottomRightRadius: 0 }}
      right={{
        width: moneyWidth,
        element: (
          <Money
            amount={Math.abs(money)} mode={money < 0 ? 'expense' : 'gain'} width={moneyWidth}
            height={0.65 * SIZES.header * unit}
          />
        ),
      }}>
      {!isFolded && children !== undefined && (
        <View style={{ paddingHorizontal: 0.05 * width }}>{children}</View>
      )}
    </Card>
  );
}

type MemberProps = {
  width: number;
  /** The last athlete closes the card. */
  isLast: boolean;
  children: (width: number) => ReactNode;
};

/** Piece of the card of a group, around an athlete. */
export function PlanningGroupMember({ width, isLast, children }: MemberProps) {
  const unit = useUnit();
  const border = LINES.thin * unit;
  const radius = isLast ? RADIUS.card * unit : 0;
  return (
    <View
      style={{
        width, alignItems: 'center', paddingBottom: SIDE_MARGIN * unit,
        borderColor: COLORS.border, borderLeftWidth: border, borderRightWidth: border,
        borderBottomWidth: isLast ? border : 0, borderBottomLeftRadius: radius,
        borderBottomRightRadius: radius, backgroundColor: COLORS.cardInCard,
      }}>
      {children(width - 2 * SIDE_MARGIN * unit)}
    </View>
  );
}
