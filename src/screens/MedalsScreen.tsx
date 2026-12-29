/** Medals won in each sport. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER } from '../app/router';
import { useGame } from '../app/session';
import { AthletePortrait } from '../components/AthletePortrait';
import { Card } from '../components/Card';
import { Icon } from '../components/Icon';
import { FittedLabel, Label } from '../components/Label';
import { Medal } from '../components/Medal';
import { Row } from '../components/Row';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import { Touchable } from '../components/Touchable';
import { SPORTS_IDS } from '../engine/data';
import { getMedalYear, Medal as MedalData } from '../engine/game';
import { isSportKnown, SPORTS_BY_LEVEL } from '../engine/sportsMenu';
import { TEXT, UNKNOWN_VALUE } from '../i18n/text';
import { openContent } from '../popups';
import { COLORS, FONT_SIZES, LINES, RADIUS, SIZES, useUnit } from '../theme';
import { SPORTS_TABS } from './sports/SportsMenuScreen';

const NUMBER_COLUMNS = 3;
const MEDAL_ROW_HEIGHT = 46;

function MedalRow({ medal }: { medal: MedalData }) {
  const unit = useUnit();
  const game = useGame();
  const { general, medals } = TEXT.data;
  const size = MEDAL_ROW_HEIGHT * unit;
  // The athletes who have left the team are not always known
  const athlete = game.getAthlete(medal.athlete_id);
  const date = medals.date.replace('@', String(medal.edition))
    .replace('€', String(getMedalYear(medal)));
  return (
    <Row>
      <Medal type={medal.type_medal} size={size} />
      {/* Always smiling next to a medal, even if the athlete is hurt today */}
      {athlete !== null && <AthletePortrait athlete={athlete} size={size} mood="normal" />}
      <Label style={{ flex: 1 }}>{`${athlete?.fullName ?? general.retired}\n${date}`}</Label>
    </Row>
  );
}

function MedalSlot({ sportId, size }: { sportId: string; size: number }) {
  const unit = useUnit();
  const game = useGame();
  const medals = game.getMedalsFromSport(sportId);
  const best = game.getBestMedal(sportId);
  const number = medals.length;
  const { name } = TEXT.data.sports[sportId];
  const displayedName = best !== null || isSportKnown(game, sportId) ? name : UNKNOWN_VALUE;
  return (
    <Touchable
      label={`${displayedName}, ${number}`}
      onPress={best === null ? undefined : () => openContent(name, medals.map(
        (medal, index) => <MedalRow key={index} medal={medal} />))}
      style={{
        width: size, height: size, alignItems: 'center', borderRadius: RADIUS.portrait * unit,
        borderWidth: LINES.thin * unit, borderColor: COLORS.border,
        backgroundColor: best === null ? undefined : COLORS.cardInCard,
      }}
      pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
      <View style={{ marginTop: 0.04 * size }}>
        {/* The empty slots contain the shape of a medal */}
        {best === null ? <Icon name="medals" size={0.56 * size} color={COLORS.track} />
          : <Medal type={best.type_medal} size={0.56 * size} />}
      </View>
      {number > 1 && (
        <Label
          font="title" color={COLORS.gold}
          style={{ position: 'absolute', right: 0.06 * size, top: 0.04 * size }}>
          {`x${number}`}
        </Label>
      )}
      <View style={{ height: 0.36 * size, justifyContent: 'center' }}>
        <FittedLabel
          size={FONT_SIZES.small} width={0.9 * size} height={0.34 * size} align="center"
          color={best === null ? COLORS.grayText : COLORS.white}>
          {displayedName}
        </FittedLabel>
      </View>
    </Touchable>
  );
}

export function MedalsScreen() {
  const unit = useUnit();
  const game = useGame();
  const { medals: texts } = TEXT.data;
  const numberSports = new Set(game.medals.map(medal => medal.sport_id)).size;
  return (
    <Screen
      titleIcon="medals" money={game.money} background="medals" navigationId="sports_menu"
      tabs={SPORTS_TABS} onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => {
        const gap = SIZES.margin * unit;
        const slotSize = (width - 33 * unit - (NUMBER_COLUMNS - 1) * gap) / NUMBER_COLUMNS - 0.1;
        return (
          <Card
            width={width} style={{ height }}
            title={texts.title.replace('@', String(numberSports))
              .replace('€', String(SPORTS_IDS.length))}>
            <ScrollArea isMain padding={{ top: 5, left: 10, right: 20 }}>
              {SPORTS_BY_LEVEL.map((ids, level) => (
                <View key={level} style={{ gap }}>
                  <Label font="title" size={FONT_SIZES.subtitle} color={COLORS.gold} isHeader>
                    {texts.levels[level]}
                  </Label>
                  <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap }}>
                    {ids.map(id => <MedalSlot key={id} sportId={id} size={slotSize} />)}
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
