/** Sports accepted at the FIGHT, and choice of the next one. */
import React, { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';

import { ROUTER, TabId } from '../../app/router';
import { useGame } from '../../app/session';
import { Card } from '../../components/Card';
import { FittedLabel } from '../../components/Label';
import { Screen } from '../../components/Screen';
import { Touchable } from '../../components/Touchable';
import { STATS } from '../../engine/constants';
import type { StatId } from '../../engine/types';
import { setSportsTree } from '../../guides/sportsTree';
import { TEXT } from '../../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, SIZES, STATS_COLORS, useLayout } from '../../theme';
import { SportsTree, SportsTreeHandle } from './SportsTree';

export const SPORTS_TABS: TabId[] = ['sports_menu', 'medals'];
/** Compared to the height of the screen. */
const LEGEND_HEIGHT = 0.09;
const LEGEND_GAP = 0.015;

function Legend() {
  const { width, height, unit } = useLayout();
  const margin = SIZES.margin * unit;
  const itemWidth = (width - 6 * margin) / STATS.length;
  const itemHeight = 0.3 * LEGEND_HEIGHT * height;
  return (
    <View
      style={{
        position: 'absolute', bottom: -LEGEND_GAP * height, left: -0.03 * width, width,
        height: LEGEND_HEIGHT * height, flexDirection: 'row', alignItems: 'center',
        paddingHorizontal: margin, gap: margin, backgroundColor: COLORS.bar,
        borderTopWidth: LINES.large * unit, borderTopColor: COLORS.gold,
      }}>
      {STATS.map(stat => (
        <View key={stat} style={{ flex: 1, alignItems: 'center', gap: 3 * unit }}>
          <View
            style={{
              width: '100%', height: itemHeight, borderRadius: RADIUS.small * unit,
              backgroundColor: STATS_COLORS[stat as StatId],
            }}
          />
          <FittedLabel
            size={FONT_SIZES.small} width={itemWidth} height={itemHeight * 1.2} align="center"
            maxLines={1}>
            {TEXT.data.stats[stat as StatId]}
          </FittedLabel>
        </View>
      ))}
    </View>
  );
}

export function SportsMenuScreen() {
  const { height: screenHeight, unit } = useLayout();
  const game = useGame();
  const tree = useRef<SportsTreeHandle>(null);
  const [firstSport] = useState(() => game.getResearchedSport() ?? game.firstSport);
  useEffect(() => setSportsTree(sportId => tree.current?.showSport(sportId)), []);
  return (
    <Screen
      titleIcon="sports_menu" money={game.money} navigationId="sports_menu" tabs={SPORTS_TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => {
        const cardHeight = height - LEGEND_HEIGHT * screenHeight;
        return (
          <>
            <Card
              width={width} title={TEXT.data.sports_menu.title}
              style={{ height: cardHeight, overflow: 'hidden' }}>
              <Touchable guideId="sports_tree" style={{ flex: 1 }}>
                <SportsTree
                  ref={tree} width={width - 3 * unit} firstSport={firstSport}
                  height={cardHeight - (SIZES.header + 3) * unit}
                />
              </Touchable>
            </Card>
            <Legend />
          </>
        );
      }}
    </Screen>
  );
}
