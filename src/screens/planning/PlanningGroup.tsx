/** Athletes whose planning does not have to be chosen, in a card which is usually folded. */
import React, { ReactNode } from 'react';
import { View } from 'react-native';

import { Card } from '../../components/Card';
import { Money } from '../../components/Money';
import type { Athlete } from '../../engine/athlete';
import { sum } from '../../engine/math';
import { SIZES, useUnit } from '../../theme';

const MONEY_WIDTH = 0.3;

type Props = {
  title: string;
  athletes: Athlete[];
  width: number;
  isFolded: boolean;
  onFold: () => void;
  /** Details displayed even if the athletes are hidden. */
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
      right={{
        width: moneyWidth,
        element: (
          <Money
            amount={Math.abs(money)} mode={money < 0 ? 'expense' : 'gain'} width={moneyWidth}
            height={0.65 * SIZES.header * unit}
          />
        ),
      }}>
      {children !== undefined && (
        <View style={{ paddingHorizontal: 0.05 * width, paddingBottom: SIZES.margin * unit }}>
          {children}
        </View>
      )}
    </Card>
  );
}
