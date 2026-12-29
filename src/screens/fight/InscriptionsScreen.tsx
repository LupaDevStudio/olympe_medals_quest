/** Inscriptions of the athletes to the events of the FIGHT. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { playEffect } from '../../audio/effects';
import { FIGHT_BACKGROUND } from '../../components/Background';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { Pill } from '../../components/Pill';
import { Screen } from '../../components/Screen';
import { ScrollArea } from '../../components/ScrollArea';
import { MAX_ATHLETES_TO_SELECT } from '../../engine/constants';
import { prepareRivals, simulateFight, startFight } from '../../engine/fight';
import type { Game } from '../../engine/game';
import { getContractsWarnings } from '../../engine/goals';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import { COLORS, LINES, RATIOS, SIZES, useLayout } from '../../theme';
import { InscriptionCard } from './InscriptionCard';
import { RivalsCard } from './RivalsCard';
import { SportsBar, SportsFooter } from './SportsBar';

const FIRST_EDITION = 1;

function canLaunchFight(game: Game): boolean {
  const price = game.computeSelectionPrice();
  if (price > 0 && price > game.money) {
    return false;
  }
  // The user must select their athlete for the first FIGHT, if it is possible
  const sportId = game.firstSport;
  return game.currentEdition > FIRST_EDITION || game.selectedAthletesSummer[sportId].length > 0 ||
    !game.team.some(
      athlete => sportId in athlete.sports && game.canSelectAthlete(athlete, sportId));
}

function launchFight(game: Game): void {
  playEffect('fight_start');
  startFight(game);
  const hasAthletes = Object.values(game.selectedAthletesSummer).some(ids => ids.length > 0);
  if (!hasAthletes) {
    simulateFight(game);
  }
  SESSION.save();
  ROUTER.navigate(hasAthletes ? 'competition_event' : 'competition_results');
}

function askLaunchFight(game: Game): void {
  const { competition_inscriptions: texts, popup } = TEXT.data;
  const ids = Object.values(game.selectedAthletesSummer).flat();
  // A contract may end just after the FIGHT
  const warnings = getContractsWarnings(game);
  const onConfirm = () => launchFight(game);
  if (ids.length === 0) {
    const { title, text } = popup.no_inscription;
    openQuestion({ title, text: [text, ...warnings].join('\n\n'), onConfirm });
    return;
  }
  const text = texts.launch_text.replace('@', String(ids.length))
    .replace('€', TEXT.formatNumber(game.computeSelectionPrice()));
  openQuestion({
    title: texts.launch_title,
    text: [
      text,
      // The other athletes do not follow any planning
      ...new Set(ids).size < game.team.length ? [texts.supporters] : [],
      ...warnings,
    ].join('\n\n'),
    onConfirm,
  });
}

export function InscriptionsScreen({ sportId: firstSport }: ScreensParams['competition_inscriptions']) {
  const { height: screenHeight, unit } = useLayout();
  const game = useGame();
  useState(() => prepareRivals(game));
  const sports = game.unlockedSports;
  const [index, setIndex] = useState(
    () => Math.max(0, firstSport === undefined ? 0 : sports.indexOf(firstSport)));
  const [foldedIds, setFoldedIds] = useState<string[]>([]);
  const texts = TEXT.data.competition_inscriptions;
  const sportId = sports[index];
  const tabs = {
    sports, index,
    onSelect: (newIndex: number) => {
      setIndex(newIndex);
      setFoldedIds([]);
    },
  };
  const athletes = game.team.filter(athlete => sportId in athlete.sports);
  return (
    <Screen
      title={TEXT.data.general.edition.replace('@', String(game.currentEdition))}
      money={game.money} remainingMoney={game.money - game.computeSelectionPrice()}
      background={FIGHT_BACKGROUND} subBar={<SportsBar {...tabs} />}
      onBack={() => ROUTER.navigate('game')}
      footer={(
        <SportsFooter {...tabs}>
          {width => (
            <Button
              label={texts.launch} color="gold" width={width} guideId="validate_button"
              height={RATIOS.buttonBottomBar * screenHeight} isDisabled={!canLaunchFight(game)}
              onPress={() => askLaunchFight(game)}
            />
          )}
        </SportsFooter>
      )}>
      {({ width, height }) => {
        const listWidth = width - 33 * unit;
        const labelSize = { width: 0.4 * width, height: 0.65 * SIZES.header * unit };
        return (
          <Card width={width} style={{ height }}>
            <View
              style={{
                height: SIZES.header * unit, flexDirection: 'row', alignItems: 'center',
                justifyContent: 'space-between', marginHorizontal: 8 * unit,
                borderBottomWidth: LINES.large * unit, borderBottomColor: COLORS.border,
              }}>
              <Pill
                text={texts.number_athletes
                  .replace('@', String(game.selectedAthletesSummer[sportId].length))
                  .replace('€', String(MAX_ATHLETES_TO_SELECT))}
                {...labelSize}
              />
              <Money amount={game.computeSelectionPrice(sportId)} {...labelSize} />
            </View>
            <ScrollArea isMain resetKey={sportId} padding={{ top: 5, left: 10, right: 20 }}>
              {/* The first FIGHT is as simple as possible */}
              {game.currentEdition > FIRST_EDITION && (
                <RivalsCard sportId={sportId} width={listWidth} />
              )}
              {athletes.length === 0 && <Label>{texts.no_athlete}</Label>}
              {athletes.map(athlete => (
                <InscriptionCard
                  key={athlete.id} athlete={athlete} sportId={sportId} width={listWidth}
                  isFolded={foldedIds.includes(athlete.id)}
                  onFold={() => setFoldedIds(ids => ids.includes(athlete.id)
                    ? ids.filter(id => id !== athlete.id) : [...ids, athlete.id])}
                />
              ))}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
