/** Final rankings of the FIGHT. */
import React, { useEffect, useState } from 'react';
import { View } from 'react-native';

import { askReview } from '../../app/review';
import { ROUTER } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { playEffect } from '../../audio/effects';
import { MUSIC } from '../../audio/music';
import { AthletePortrait, Flag } from '../../components/AthletePortrait';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Label } from '../../components/Label';
import { Medal, MEDALS_TYPES } from '../../components/Medal';
import { Screen } from '../../components/Screen';
import { ScrollArea } from '../../components/ScrollArea';
import { COUNTRY_NAME, REWARD_FIGHT } from '../../engine/constants';
import { SPORTS } from '../../engine/data';
import type { Athlete } from '../../engine/athlete';
import { finishFight } from '../../engine/fight';
import type { Game } from '../../engine/game';
import { TEXT } from '../../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, RATIOS, SIZES, useLayout, useUnit } from '../../theme';
import { SportsBar, SportsFooter } from './SportsBar';

const isOurAthlete = ({ nationality }: Athlete) => nationality === COUNTRY_NAME;

const getRanking = (game: Game, sportId: string) =>
  game.fightResults[sportId].map(id => game.getAthlete(id)!);

type RowProps = { athlete: Athlete; index: number; sportId: string; width: number };

function ResultRow({ athlete, index, sportId, width }: RowProps) {
  const unit = useUnit();
  const { countries, competition_results: texts } = TEXT.data;
  const isOurs = isOurAthlete(athlete);
  const medal = MEDALS_TYPES[index];
  const positionWidth = 0.085 * width;
  // Money won with the medals of the user
  const reward = isOurs && medal !== undefined
    ? '\n' + texts.reward.replace(
      '@', TEXT.formatShortMoney(REWARD_FIGHT[SPORTS[sportId].category][medal])) : '';
  return (
    <View
      accessible
      style={{
        width, height: SIZES.header * unit, flexDirection: 'row', alignItems: 'center',
        gap: SIZES.margin * unit, paddingHorizontal: SIZES.margin * unit,
        borderRadius: RADIUS.card * unit, borderWidth: LINES.thin * unit,
        borderColor: COLORS.border, backgroundColor: isOurs ? COLORS.blue : COLORS.cardInCard,
      }}>
      {medal === undefined ? (
        <Label size={FONT_SIZES.subtitle} align="center" style={{ width: positionWidth }}>
          {index + 1}
        </Label>
      ) : <Medal type={medal} size={positionWidth} />}
      <AthletePortrait athlete={athlete} size={0.8 * SIZES.header * unit} />
      <Label style={{ flex: 1 }}>
        {`${athlete.fullName} - ${countries[athlete.nationality]}${reward}`}
      </Label>
      <Flag country={athlete.nationality} height={0.5 * SIZES.header * unit} />
    </View>
  );
}

export function ResultsScreen() {
  const { height: screenHeight, unit } = useLayout();
  const game = useGame();
  // Display first the sports in which the user has registered athletes
  const [sports] = useState(() => {
    const ids = Object.keys(game.fightResults);
    const hasAthletes = (id: string) => getRanking(game, id).some(isOurAthlete);
    return [...ids.filter(hasAthletes), ...ids.filter(id => !hasAthletes(id))];
  });
  const [index, setIndex] = useState(0);
  // The results are deleted as soon as the user leaves this screen
  const [rankings] = useState(() => sports.map(id => getRanking(game, id)));
  const hasMedal = rankings.some(ranking => ranking.slice(0, MEDALS_TYPES.length).some(isOurAthlete));
  const [edition] = useState(game.currentEdition);
  useEffect(() => {
    // Celebrate the medals of the edition
    MUSIC.play('fight', true);
    playEffect(hasMedal ? 'victory' : 'crowd');
  }, [hasMedal]);

  const tabs = { sports, index, onSelect: setIndex };
  return (
    <Screen
      title={TEXT.data.general.edition.replace('@', String(edition))} money={game.money}
      background="fight_podium" subBar={<SportsBar {...tabs} />}
      footer={(
        <SportsFooter {...tabs}>
          {width => (
            <Button
              label={TEXT.data.general.continue} color="gold" width={width}
              height={RATIOS.buttonBottomBar * screenHeight}
              onPress={() => {
                finishFight(game);
                SESSION.save();
                ROUTER.navigate('game');
                if (hasMedal) {
                  askReview();
                }
              }}
            />
          )}
        </SportsFooter>
      )}>
      {({ width, height }) => (
        <Card width={width} style={{ height }}>
          <ScrollArea isMain resetKey={index} gap={4} padding={{ top: 5, left: 10, right: 20 }}>
            {rankings[index].map((athlete, position) => (
              <ResultRow
                key={athlete.id} athlete={athlete} index={position} sportId={sports[index]}
                width={width - 33 * unit}
              />
            ))}
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
