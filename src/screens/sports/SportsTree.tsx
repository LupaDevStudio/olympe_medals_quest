/** Tree of the sports, which can be scrolled endlessly on both sides. */
import React, { ComponentRef, forwardRef, useImperativeHandle, useRef, useState } from 'react';
import { ScrollView, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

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

export type SportsTreeHandle = { showSport: (sportId: string) => void };

export const SportsTree = forwardRef<SportsTreeHandle, { width: number; height: number; firstSport: string }>(
  ({ width, height, firstSport }, ref) => {
    const unit = useUnit();
    const horizontal = useRef<ComponentRef<typeof ScrollView>>(null);
    const vertical = useRef<ComponentRef<typeof ScrollView>>(null);

    const getOffset = (sportId: string) => {
      const { x, y } = POSITIONS.find(({ id }) => id === sportId) ?? POSITIONS[0];
      const center = x + CARD_WIDTH / 2 + Math.floor(NUMBER_LOOPS / 2) * LOOP_WIDTH;
      return {
        x: center * unit - width / 2,
        y: Math.max(0, (y + CARD_HEIGHT / 2) * unit - height / 2),
      };
    };
    const [firstOffset] = useState(() => getOffset(firstSport));
    /** Number of half columns before the middle of the screen. */
    const [column, setColumn] = useState(
      () => Math.round((firstOffset.x + width / 2) / unit / (COLUMN_WIDTH / 2)));
    const showSport = (sportId: string) => {
      const { x, y } = getOffset(sportId);
      horizontal.current?.scrollTo({ x, animated: false });
      vertical.current?.scrollTo({ y, animated: false });
    };
    useImperativeHandle(ref, () => ({ showSport }));

    const middle = column * COLUMN_WIDTH / 2;
    return (
      <ScrollView
        ref={vertical} showsVerticalScrollIndicator={false} contentOffset={{ x: 0, y: firstOffset.y }}>
        <ScrollView
          ref={horizontal} horizontal showsHorizontalScrollIndicator={false}
          contentOffset={{ x: firstOffset.x, y: 0 }} scrollEventThrottle={16}
          onContentSizeChange={() => showSport(firstSport)}
          onScroll={({ nativeEvent: { contentOffset: { x } } }) =>
            setColumn(Math.round((x + width / 2) / unit / (COLUMN_WIDTH / 2)))}>
          <View
            style={{
              width: NUMBER_LOOPS * LOOP_WIDTH * unit,
              height: Math.max(TREE_HEIGHT * unit, height),
            }}>
            {POSITIONS.map(({ id, level, x, y }) => {
              // Each sport is displayed in the loop which is the closest to the screen
              const loop = Math.round((middle - x - CARD_WIDTH / 2) / LOOP_WIDTH);
              return (
                <View
                  key={id}
                  style={{
                    position: 'absolute', left: (x + loop * LOOP_WIDTH) * unit, top: y * unit,
                  }}>
                  {level < NUMBER_LEVELS - 1 && <Links />}
                  <SportCard sportId={id} />
                </View>
              );
            })}
          </View>
        </ScrollView>
      </ScrollView>
    );
  });
