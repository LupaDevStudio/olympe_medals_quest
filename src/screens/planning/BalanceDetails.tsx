/** Money won and spent by a building, during this trimester and the last ones. */
import React from 'react';
import { View } from 'react-native';

import { useGame } from '../../app/session';
import { Card } from '../../components/Card';
import { Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { Row } from '../../components/Row';
import { getAutomationBalance, getAutomationRoom, getTotalBalance } from '../../engine/automation';
import { sum } from '../../engine/math';
import type { AutomationId } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { FONT_SIZES, SIZES, useUnit } from '../../theme';

const ROW_HEIGHT = 24;

function BalanceDetails({ id }: { id: AutomationId }) {
  const unit = useUnit();
  const game = useGame();
  const { automation: texts } = TEXT.data;
  const balance = getAutomationBalance(game, id);
  const past = game.automationBalances[id] ?? [];
  const rows: [string, number][] = [
    [texts.income, balance.income],
    [texts.expenses, -balance.expenses],
    [texts.salaries, -balance.salaries],
    [texts.total, getTotalBalance(balance)],
    ...past.length === 0 ? [] : [[
      TEXT.replaceNumber(texts.past, past.length), sum(past.map(getTotalBalance)),
    ] as [string, number]],
  ];
  return (
    <View style={{ gap: 2 * unit, paddingBottom: SIZES.margin * unit }}>
      {rows.map(([name, amount]) => (
        <Row key={name} style={{ height: ROW_HEIGHT * unit }}>
          <Label size={FONT_SIZES.label} lines={1} style={{ flex: 1 }}>{name}</Label>
          <Money
            amount={Math.abs(amount)}
            mode={amount === 0 ? undefined : amount < 0 ? 'expense' : 'gain'}
            height={ROW_HEIGHT * unit} size={FONT_SIZES.label} hasBackground={false}
          />
        </Row>
      ))}
    </View>
  );
}

/** Name of the building, with its balance. */
export function BalanceCard({ id, width }: { id: AutomationId; width: number }) {
  return (
    <Card width={width} title={TEXT.data.rooms[getAutomationRoom(id)].name}>
      <View style={{ paddingHorizontal: 0.05 * width }}><BalanceDetails id={id} /></View>
    </Card>
  );
}
