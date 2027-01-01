/** Sports practised by the team, and the ones without anybody. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER } from '../app/router';
import { useGame } from '../app/session';
import { SportBadge } from '../components/AthletePortrait';
import { Card } from '../components/Card';
import { FittedLabel, Label } from '../components/Label';
import { Screen } from '../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../components/ScrollArea';
import { Touchable } from '../components/Touchable';
import { SPORTS, SPORTS_IDS } from '../engine/data';
import { getRank } from '../engine/skills';
import { getAthletesForFight } from '../engine/sorting';
import type { GuideTargetId } from '../guides/targets';
import { TEXT } from '../i18n/text';
import { openMessage } from '../popups';
import { COLORS, FONT_SIZES, LINES, RADIUS, RANK_COLORS, useUnit } from '../theme';
import { TEAM_TABS } from './TeamScreen';

const COLUMNS = 3;
const GAP = 8;
const NAME_HEIGHT = 28;
const BADGE_SIZE = 46;

type TileProps = {
  sportId: string;
  size: number;
  guideId?: GuideTargetId;
};

function Tile({ sportId, size, guideId }: TileProps) {
  const unit = useUnit();
  const game = useGame();
  const texts = TEXT.data.distribution;
  const athletes = getAthletesForFight(game.team, sportId);
  const recruits = getAthletesForFight(game.recrutableAthletes, sportId).length;
  const isCovered = athletes.length > 0;
  const rank = isCovered ? getRank(athletes[0].sports[sportId].points).rank : '';
  const { name } = TEXT.data.sports[sportId];
  const text = isCovered ? TEXT.replaceNumber(texts.athletes, athletes.length)
    : recruits > 0 ? TEXT.replaceNumber(texts.candidates, recruits) : texts.nobody;
  return (
    <Touchable
      label={`${name}, ${text}`} guideId={guideId}
      onPress={() => {
        if (isCovered) {
          ROUTER.navigate('team', { filters: { sportId, group: 'all' } });
        } else if (recruits > 0) {
          ROUTER.navigate('recruit', { sportId });
        } else {
          openMessage({ title: name, text: texts.nobody_text });
        }
      }}
      style={{
        width: size, alignItems: 'center', gap: 5 * unit, paddingVertical: 8 * unit,
        borderRadius: RADIUS.button * unit, borderWidth: LINES.thin * unit,
        borderColor: isCovered ? COLORS.border : COLORS.expense, backgroundColor: COLORS.cardInCard,
      }}
      pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
      <View style={{ opacity: isCovered ? 1 : 0.45 }}>
        <SportBadge sportId={sportId} size={BADGE_SIZE * unit} />
      </View>
      <FittedLabel
        size={FONT_SIZES.small} width={0.9 * size} height={NAME_HEIGHT * unit} maxLines={2} align="center"
        color={isCovered ? COLORS.white : COLORS.grayText}
        style={{ height: NAME_HEIGHT * unit }}>
        {name}
      </FittedLabel>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5 * unit, height: 20 * unit }}>
        {isCovered ? (
          <>
            <View
              style={{
                width: 20 * unit, height: 20 * unit, borderRadius: 5 * unit, alignItems: 'center',
                justifyContent: 'center', backgroundColor: RANK_COLORS[rank],
              }}>
              <Label font="title" size={FONT_SIZES.label} color={COLORS.black}>{rank}</Label>
            </View>
            <Label size={FONT_SIZES.small}>{`× ${athletes.length}`}</Label>
          </>
        ) : (
          <FittedLabel
            size={FONT_SIZES.small} width={0.92 * size} height={20 * unit} maxLines={1}
            align="center" color={recruits > 0 ? COLORS.gold : COLORS.expense}>
            {text}
          </FittedLabel>
        )}
      </View>
    </Touchable>
  );
}

export function DistributionScreen() {
  const unit = useUnit();
  const game = useGame();
  const { distribution: texts, general } = TEXT.data;
  const sports = SPORTS_IDS.filter(id => game.unlockedSports.includes(id));
  const covered = sports.filter(id => game.team.some(athlete => id in athlete.sports));
  // The guide shows a sport with somebody, then one without anybody
  const explainedSport = sports.find(id => !covered.includes(id)) ?? sports[0];
  const getGuideId = (id: string) => id === explainedSport ? 'distribution_tile'
    : id === covered[0] ? 'distribution_covered' : undefined;
  const levels = [1, 2, 3].map(level => sports.filter(id => SPORTS[id].category === level));
  return (
    <Screen
      titleIcon="team" money={game.money} navigationId="team" tabs={TEAM_TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => {
        const listWidth = width - LIST_MARGINS * unit;
        const size = (listWidth - (COLUMNS - 1) * GAP * unit) / COLUMNS - 0.1;
        return (
          <Card
            width={width} style={{ height }}
            title={texts.title.replace('@', String(covered.length))
              .replace('€', String(sports.length))}>
            <ScrollArea isMain>
              {levels.map((ids, index) => ids.length > 0 && (
                <View key={index} style={{ gap: GAP * unit }}>
                  <Label font="title" color={COLORS.grayText}>{`${general.level} ${index + 1}`}</Label>
                  <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: GAP * unit }}>
                    {ids.map(id =>
                      <Tile key={id} sportId={id} size={size} guideId={getGuideId(id)} />)}
                  </View>
                </View>
              ))}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
