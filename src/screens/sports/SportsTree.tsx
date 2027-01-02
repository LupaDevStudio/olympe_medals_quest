/** Tree of the sports, which can be scrolled endlessly on both sides. */
import React, { forwardRef, memo, useImperativeHandle, useRef, useState } from 'react';
import { View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { PanArea, PanAreaHandle } from '../../components/PanArea';
import { clamp } from '../../engine/math';
import { SPORTS_BY_LEVEL } from '../../engine/sportsMenu';
import { COLORS, useUnit } from '../../theme';
import { CARD_HEIGHT, CARD_WIDTH, SportCard } from './SportCard';

const X_GAP = 25;
const Y_GAP = 30;
const COLUMN_WIDTH = CARD_WIDTH + X_GAP;
const ROW_HEIGHT = CARD_HEIGHT + Y_GAP;
/** The user begins in the middle, and never reaches the ends. */
const NUMBER_LOOPS = 41;
const NUMBER_LEVELS = SPORTS_BY_LEVEL.length;

type SportPosition = { id: string; level: number; x: number; y: number };

/** Position of each sport in the first loop, the first level being at the bottom. */
const POSITIONS: SportPosition[] = SPORTS_BY_LEVEL.flatMap((ids, level) =>
  ids.map((id, index) => ({
    id, level, x: (index + level / 2) * COLUMN_WIDTH + X_GAP,
    y: (NUMBER_LEVELS - 1 - level) * ROW_HEIGHT + Y_GAP,
  })));
const LOOP_WIDTH = SPORTS_BY_LEVEL[0].length * COLUMN_WIDTH;
const TREE_HEIGHT = NUMBER_LEVELS * ROW_HEIGHT + Y_GAP;

/** Curves between a sport and the two sports of the next level which need it. */
function Links() {
  const unit = useUnit();
  const width = COLUMN_WIDTH;
  const middle = width / 2;
  return (
    <Svg
      width={width * unit} height={Y_GAP * unit} viewBox={`0 0 ${width} ${Y_GAP}`}
      style={{ position: 'absolute', top: -Y_GAP * unit, left: -X_GAP / 2 * unit }}>
      {[0, width].map(x => (
        <Path
          key={x} fill="none" stroke={COLORS.lightBlue} strokeWidth={3}
          d={`M${middle} ${Y_GAP}C${middle} 0 ${x} ${Y_GAP} ${x} 0`}
        />
      ))}
    </Svg>
  );
}

type ItemProps = { id: string; level: number; left: number; top: number };

/** Sport and its links. */
const TreeItem = memo(({ id, level, left, top }: ItemProps) => (
  <View style={{ position: 'absolute', left, top }}>
    {level < NUMBER_LEVELS - 1 && <Links />}
    <SportCard sportId={id} />
  </View>
));

/** Sports, each one being displayed in the loop which is the closest to the screen. */
const TreeContent = memo(({ column }: { column: number }) => {
  const unit = useUnit();
  const middle = column * COLUMN_WIDTH / 2;
  return POSITIONS.map(({ id, level, x, y }) => {
    const loop = Math.round((middle - x - CARD_WIDTH / 2) / LOOP_WIDTH);
    return (
      <TreeItem
        key={id} id={id} level={level} left={(x + loop * LOOP_WIDTH) * unit} top={y * unit} />
    );
  });
});

export type SportsTreeHandle = { showSport: (sportId: string) => void };

type Props = { width: number; height: number; firstSport: string };

export const SportsTree = forwardRef<SportsTreeHandle, Props>(
  ({ width, height, firstSport }, ref) => {
    const unit = useUnit();
    const area = useRef<PanAreaHandle>(null);
    const contentHeight = Math.max(TREE_HEIGHT * unit, height);

    const getPosition = (sportId: string) => {
      const { x, y } = POSITIONS.find(({ id }) => id === sportId) ?? POSITIONS[0];
      const center = x + CARD_WIDTH / 2 + Math.floor(NUMBER_LOOPS / 2) * LOOP_WIDTH;
      return {
        x: center * unit - width / 2,
        y: clamp((y + CARD_HEIGHT / 2) * unit - height / 2, 0, contentHeight - height),
      };
    };
    /** Number of half columns before the middle of the screen. */
    const getColumn = (x: number) => Math.round((x + width / 2) / unit / (COLUMN_WIDTH / 2));
    const [firstPosition] = useState(() => getPosition(firstSport));
    const [column, setColumn] = useState(() => getColumn(firstPosition.x));
    useImperativeHandle(ref, () => ({
      showSport: sportId => area.current?.moveTo(getPosition(sportId)) }));

    return (
      <PanArea
        ref={area} width={width} height={height} firstPosition={firstPosition}
        contentWidth={NUMBER_LOOPS * LOOP_WIDTH * unit} contentHeight={contentHeight}
        onMove={({ x }) => setColumn(getColumn(x))}>
        <TreeContent column={column} />
      </PanArea>
    );
  });
