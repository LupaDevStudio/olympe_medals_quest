/** Events of the FIGHT: choice of the tactics before each round, and ranking. */
import React, { useEffect, useState } from 'react';
import { Image, View } from 'react-native';

import { ROUTER } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { playEffect } from '../../audio/effects';
import { MUSIC } from '../../audio/music';
import { AthletePortrait } from '../../components/AthletePortrait';
import { getArena, getBackground } from '../../components/Background';
import { Button, IconButton } from '../../components/Button';
import { Card, StackCard } from '../../components/Card';
import { Label } from '../../components/Label';
import { MEDALS_TYPES } from '../../components/Medal';
import { SegmentedControl } from '../../components/Options';
import { Row } from '../../components/Row';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import type { Athlete } from '../../engine/athlete';
import { COUNTRY_NAME, MIN_FATIGUE_TIRED } from '../../engine/constants';
import {
  finishEvent, getNextEvent, getOtherEvents, getRanking, isEventFinished, NUMBER_ROUNDS, playRound,
  TACTICS_IDS,
} from '../../engine/fight';
import type { Game } from '../../engine/game';
import type { TacticId } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { Pictogram } from '../../pictograms/Pictogram';
import { openMessage, openQuestion } from '../../popups';
import { COLORS, FONT_SIZES, LINES, RATIOS, useLayout, useUnit } from '../../theme';
import { RankingRow } from './RankingRow';

const ARENA_HEIGHT = 0.18;
const ARENA_GAP = 0.015;
const PORTRAIT_SIZE = 48;
/** The user can play the remaining events automatically after the first FIGHT. */
const FIRST_EDITION = 1;

/** Next event with an athlete of the user, the other ones being played automatically. */
function goToNextEvent(game: Game): string | null {
  let sportId = getNextEvent(game);
  while (sportId !== null && game.selectedAthletesSummer[sportId].length === 0) {
    finishEvent(game, sportId);
    sportId = getNextEvent(game);
  }
  return sportId;
}

function goToResults(): void {
  SESSION.save();
  ROUTER.navigate('competition_results');
}

/** Sounds and music after a round. */
function playRoundEffects(game: Game, sportId: string, isInjured: boolean): void {
  playEffect(isInjured ? 'injury' : 'score');
  if (!isEventFinished(game, sportId)) {
    if (game.fightState[sportId].rounds.length === NUMBER_ROUNDS - 1) {
      MUSIC.play('tension', true);
    }
    return;
  }
  MUSIC.play('fight', true);
  const bestIndex = getRanking(game, sportId)
    .findIndex(({ athlete }) => athlete.nationality === COUNTRY_NAME);
  if (bestIndex < MEDALS_TYPES.length) {
    playEffect(`medal_${MEDALS_TYPES[bestIndex]}`);
    playEffect('crowd');
  } else {
    playEffect('defeat');
  }
}

function getState(game: Game, sportId: string, athlete: Athlete): [string, string] {
  const texts = TEXT.data.competition_event;
  const { injured, efforts } = game.fightState[sportId];
  const effort = efforts[athlete.id] ?? 0;
  if (injured.includes(athlete.id)) {
    return [texts.injured, COLORS.expense];
  }
  if (effort >= 2) {
    return [texts.exhausted, COLORS.expense];
  }
  if (effort === 1) {
    return [texts.effort, COLORS.gold];
  }
  return athlete.fatigue >= MIN_FATIGUE_TIRED
    ? [texts.tired, COLORS.gold] : [texts.fresh, COLORS.gain];
}

/** Tell that the athlete keeps the same fatigue during several events. */
function getOtherEventsText(game: Game, sportId: string, athlete: Athlete): string {
  const { competition_event: texts, sports } = TEXT.data;
  const { rounds, injured, efforts } = game.fightState[sportId];
  const { previous, next } = getOtherEvents(game, sportId, athlete.id);
  const write = (text: string, ids: string[]) =>
    text.replace('@', ids.map(id => sports[id].name).join(', '));
  const isAffected = efforts[athlete.id] > 0 || injured.includes(athlete.id);
  return [
    ...previous.length > 0 && rounds.length === 0
      ? [write(isAffected ? texts.previous_event : texts.previous_event_fresh, previous)] : [],
    ...next.length > 0 ? [write(texts.next_events, next)] : [],
  ].join('\n');
}

/* Cards */

type TacticProps = {
  athlete: Athlete;
  sportId: string;
  position: number;
  tactic: TacticId;
  onSelect: (tactic: TacticId) => void;
  width: number;
  hasGuide: boolean;
};

function TacticCard({
  athlete, sportId, position, tactic, onSelect, width, hasGuide,
}: TacticProps) {
  const unit = useUnit();
  const game = useGame();
  const { competition_event: texts, traits } = TEXT.data;
  const { rounds, injured } = game.fightState[sportId];
  const [state, color] = getState(game, sportId, athlete);
  const otherEvents = getOtherEventsText(game, sportId, athlete);
  return (
    <StackCard accentColor={COLORS.gold} guideId={hasGuide ? 'tactic_card' : undefined}>
      <Row>
        <AthletePortrait athlete={athlete} size={PORTRAIT_SIZE * unit} />
        <Label style={{ flex: 1 }}>
          {athlete.fullName + (athlete.trait === '' ? '' : `\n${traits[athlete.trait].name}`)}
        </Label>
        <Label color={color} align="right" style={{ flex: 0.45 }}>
          {rounds.length > 0 ? `${TEXT.getPosition(position)}\n${state}` : state}
        </Label>
      </Row>
      <SegmentedControl
        options={TACTICS_IDS.map(id => ({ id, name: texts.tactics[id] }))} selectedId={tactic}
        onSelect={onSelect} isDisabled={injured.includes(athlete.id)} width={width - 24 * unit}
        guideId={hasGuide ? 'tactics' : undefined}
      />
      {otherEvents !== '' && (
        <Label size={FONT_SIZES.small} color={COLORS.grayText}>{otherEvents}</Label>
      )}
    </StackCard>
  );
}

/* Screen */

export function EventScreen() {
  const { width: screenWidth, height: screenHeight, unit } = useLayout();
  const game = useGame();
  const { competition_event: texts, tutorial, sports, general, accessibility } = TEXT.data;
  const [sportId, setSportId] = useState(() => goToNextEvent(game));
  const [tactics, setTactics] = useState<Record<string, TacticId>>({});
  /** Points of each athlete during the last round. */
  const [lastPoints, setLastPoints] = useState<Record<string, number> | null>(null);

  useEffect(() => {
    if (sportId === null) {
      goToResults();
      return;
    }
    MUSIC.play('fight', true);
    // Explain the tactics the first time
    if (!('event' in game.counters)) {
      game.increaseCounter('event');
      game.pendingTutorials.push('event');
    }
    // Only when the user arrives on this screen
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  if (sportId === null) {
    return null;
  }

  const isFinished = isEventFinished(game, sportId);
  const state = game.fightState[sportId];
  const ranking = getRanking(game, sportId);
  const hasNextEvent = Object.keys(game.fightState).some(
    id => game.selectedAthletesSummer[id].length > 0 && !isEventFinished(game, id));
  const roundLabel = isFinished ? texts.final : texts.round
    .replace('@', String(state.rounds.length + 1)).replace('€', String(NUMBER_ROUNDS));

  const play = () => {
    const numberInjured = state.injured.length;
    playRound(game, sportId, tactics);
    setLastPoints(state.rounds[state.rounds.length - 1]);
    playRoundEffects(game, sportId, state.injured.length > numberInjured);
    SESSION.save();
  };
  const continueFight = () => {
    const nextSport = goToNextEvent(game);
    if (nextSport === null) {
      goToResults();
      return;
    }
    setSportId(nextSport);
    setTactics({});
    setLastPoints(null);
  };
  const askSkip = () => openQuestion({
    title: texts.skip_title, text: texts.skip_text,
    onConfirm: () => {
      Object.keys(game.fightState).forEach(id => finishEvent(game, id));
      goToResults();
    },
  });

  const canSkip = game.currentEdition > FIRST_EDITION;
  const buttonHeight = RATIOS.buttonBottomBar * screenHeight;
  const buttonsWidth = (RATIOS.cardWidth - (canSkip ? 0.03 : 0)) * screenWidth;
  const arenaHeight = ARENA_HEIGHT * screenHeight;
  const ourAthletes = ranking.map(({ athlete }, index) => ({ athlete, position: index + 1 }))
    .filter(({ athlete }) => game.selectedAthletesSummer[sportId].includes(athlete.id));
  return (
    <Screen
      title={general.edition.replace('@', String(game.currentEdition))} background="stadium"
      action={(
        <IconButton
          icon="tutorial" size={0.65 * RATIOS.topBar * screenHeight}
          label={accessibility.information.replace('@', tutorial.event.title)}
          onPress={() => openMessage(tutorial.event)}
        />
      )}
      footer={(
        <>
          {canSkip && (
            <Button
              label={texts.skip} size={FONT_SIZES.label} width={0.42 * buttonsWidth}
              height={buttonHeight} isDisabled={!hasNextEvent} onPress={askSkip}
            />
          )}
          <Button
            label={!isFinished ? texts.play : hasNextEvent ? texts.next_event : texts.results}
            color="gold" width={(canSkip ? 0.58 : 1) * buttonsWidth} height={buttonHeight}
            onPress={isFinished ? continueFight : play}
          />
        </>
      )}>
      {({ width, height }) => {
        const listWidth = width - LIST_MARGINS * unit;
        return (
          <>
            {/* Sport and place of the event */}
            <View style={{ flexDirection: 'row', gap: 10 * unit, height: arenaHeight }}>
              <Pictogram sportId={sportId} width={arenaHeight} />
              <View
                style={{
                  flex: 1, borderRadius: 3 * unit, overflow: 'hidden',
                  borderWidth: LINES.thin * unit, borderColor: COLORS.border,
                }}>
                <Image
                  source={getBackground(getArena(sportId))} resizeMode="cover" fadeDuration={0}
                  style={{ width: '100%', height: '100%' }}
                />
              </View>
            </View>
            <Card
              width={width} title={`${sports[sportId].name}  -  ${roundLabel}`}
              style={{
                marginTop: ARENA_GAP * screenHeight,
                height: height - arenaHeight - ARENA_GAP * screenHeight,
              }}>
              <ScrollArea
                isMain resetKey={`${sportId}${state.rounds.length}`}
                guideId="ranking">
                {!isFinished && ourAthletes.map(({ athlete, position }, index) => (
                  <TacticCard
                    key={athlete.id} athlete={athlete} sportId={sportId} position={position}
                    tactic={tactics[athlete.id] ?? 'balanced'} width={listWidth}
                    onSelect={tactic => setTactics({ ...tactics, [athlete.id]: tactic })}
                    hasGuide={index === 0}
                  />
                ))}
                <StackCard gap={5} guideId="ranking_card">
                  <Label font="title" size={FONT_SIZES.subtitle} isHeader>
                    {isFinished ? texts.final : texts.ranking}
                  </Label>
                  {ranking.map(({ athlete, points }, index) => (
                    <RankingRow
                      key={athlete.id} athlete={athlete} points={points} index={index}
                      isFinished={isFinished} lastPoints={lastPoints?.[athlete.id]}
                    />
                  ))}
                </StackCard>
              </ScrollArea>
            </Card>
          </>
        );
      }}
    </Screen>
  );
}
