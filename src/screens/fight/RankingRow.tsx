/** Athlete in the ranking of an event, with their points. */
import React from 'react';
import { Text } from 'react-native';

import { AthletePortrait, Flag } from '../../components/AthletePortrait';
import { Label } from '../../components/Label';
import { Medal, MEDALS_TYPES } from '../../components/Medal';
import { Row } from '../../components/Row';
import { COUNTRY_NAME } from '../../engine/constants';
import type { RankedAthlete } from '../../engine/fight';
import { COLORS, FONT_SIZES, useUnit } from '../../theme';

const ROW_HEIGHT = 30;
const POINTS_WIDTH = 95;

type Props = RankedAthlete & {
  index: number;
  isFinished: boolean;
  /** Points of the last round, if there is one. */
  lastPoints?: number;
};

export function RankingRow({ athlete, points, index, isFinished, lastPoints }: Props) {
  const unit = useUnit();
  const height = ROW_HEIGHT * unit;
  const color = athlete.nationality === COUNTRY_NAME ? COLORS.gold : COLORS.white;
  return (
    <Row>
      {isFinished && index < MEDALS_TYPES.length
        ? <Medal type={MEDALS_TYPES[index]} size={height} />
        : <Label color={color} align="center" style={{ width: height }}>{index + 1}</Label>}
      <AthletePortrait athlete={athlete} size={height} />
      <Flag country={athlete.nationality} height={0.6 * height} />
      <Label color={color} style={{ flex: 1 }}>{athlete.fullName}</Label>
      <Label color={color} align="right" style={{ width: POINTS_WIDTH * unit }}>
        {points}
        {lastPoints !== undefined && (
          <Text style={{ fontSize: FONT_SIZES.small * unit }}>{`  (+${lastPoints})`}</Text>
        )}
      </Label>
    </Row>
  );
}
