/** Rewards and rivals of a sport, before the FIGHT. */
import React, { ReactNode, useRef } from 'react';
import { View } from 'react-native';

import { SESSION, useGame } from '../../app/session';
import { AthletePortrait, Flag } from '../../components/AthletePortrait';
import { Button } from '../../components/Button';
import { StackCard } from '../../components/Card';
import { ForecastLabel } from '../../components/ForecastLabel';
import { Label } from '../../components/Label';
import { Medal } from '../../components/Medal';
import { Row } from '../../components/Row';
import type { Athlete } from '../../engine/athlete';
import { SPORTS } from '../../engine/data';
import {
  canScout, estimateProbabilities, getChampionMedals, getRivals, isScoutingUnlocked,
  PRICE_SCOUTING, scoutSport, selectBestAthletes,
} from '../../engine/fight';
import { getRewardsText } from '../../engine/labels';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';

const MAX_CHAMPIONS = 3;
/** Only the last medals can be displayed. */
const MAX_MEDALS = 4;
const CHAMPION_HEIGHT = 32;
const SECTIONS_GAP = 14;
const ROWS_GAP = 8;

function ChampionRow({ athlete, sportId }: { athlete: Athlete; sportId: string }) {
  const unit = useUnit();
  const game = useGame();
  const height = CHAMPION_HEIGHT * unit;
  return (
    <Row>
      <AthletePortrait athlete={athlete} size={height} />
      <Flag country={athlete.nationality} height={0.6 * height} />
      <Label size={FONT_SIZES.small} style={{ flex: 1 }}>
        {`${athlete.fullName}, ${athlete.age} ${TEXT.data.competition_inscriptions.years}`}
      </Label>
      {getChampionMedals(game, sportId, athlete.id).slice(-MAX_MEDALS).map(
        ({ type }, index) => <Medal key={index} type={type} size={0.7 * height} />)}
    </Row>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  const unit = useUnit();
  return (
    <View style={{ gap: ROWS_GAP * unit }}>
      <Label font="title" size={FONT_SIZES.button}>{title}</Label>
      {children}
    </View>
  );
}

/** Chances of the athletes of the user, estimated once for each visit of the screen. */
function useProbabilities() {
  const game = useGame();
  const probabilities = useRef(new Map<string, { medal: number; gold: number }>());
  return (sportId: string, athlete: Athlete) => {
    const key = `${sportId}_${athlete.id}`;
    if (!probabilities.current.has(key)) {
      probabilities.current.set(key, estimateProbabilities(game, sportId, athlete));
    }
    return probabilities.current.get(key)!;
  };
}

export function RivalsCard({ sportId, width }: { sportId: string; width: number }) {
  const unit = useUnit();
  const game = useGame();
  const texts = TEXT.data.competition_inscriptions;
  const getProbabilities = useProbabilities();
  const { category } = SPORTS[sportId];
  const champions = getRivals(game, sportId).filter(
    ({ id }) => getChampionMedals(game, sportId, id).length > 0);
  const prestige = game.getPrestigeFactor(sportId);
  const isScouted = game.scoutedSports.includes(sportId);
  const scoutedAthletes = game.team.filter(
    athlete => sportId in athlete.sports && !athlete.isHurt);
  const canAskScouting = !isScouted && isScoutingUnlocked(game);
  const price = PRICE_SCOUTING[category];
  const button = {
    width: (width - (24 + (canAskScouting ? 8 : 0)) * unit) / (canAskScouting ? 2 : 1),
    height: SIZES.button * unit, size: FONT_SIZES.small,
  };
  const formatChance = (ratio: number) => String(Math.round(100 * ratio));
  return (
    <StackCard backgroundColor={COLORS.cardInCard} gap={SECTIONS_GAP}>
      <Label size={FONT_SIZES.small} color={COLORS.gold}>{getRewardsText(category)}</Label>
      <Section title={texts.champions}>
        {champions.length === 0 && (
          <Label size={FONT_SIZES.small} color={COLORS.grayText}>{texts.no_champion}</Label>
        )}
        {champions.slice(0, MAX_CHAMPIONS).map(
          athlete => <ChampionRow key={athlete.id} athlete={athlete} sportId={sportId} />)}
        {/* The victories of the user attract better rivals */}
        {prestige > 1 && (
          <Label size={FONT_SIZES.small} color={COLORS.grayText}>
            {texts.prestige.replace('@', formatChance(prestige - 1))}
          </Label>
        )}
      </Section>
      {isScouted && scoutedAthletes.length > 0 && (
        <Section title={texts.our_chances}>
          {scoutedAthletes.map(athlete => {
            const { medal, gold } = getProbabilities(sportId, athlete);
            return (
              <Row key={athlete.id}>
                <Label size={FONT_SIZES.small} lines={1} style={{ flex: 1 }}>
                  {athlete.fullName}
                </Label>
                <ForecastLabel podium={medal} gold={gold} />
              </Row>
            );
          })}
        </Section>
      )}
      <Row>
        <Button
          label={texts.auto} {...button}
          onPress={() => {
            selectBestAthletes(game);
            SESSION.save();
          }}
        />
        {canAskScouting && (
          <Button
            label={texts.scout.replace('@', TEXT.formatNumber(price))} {...button}
            isDisabled={!canScout(game, sportId)} guideId="scouting"
            onPress={() => openQuestion({
              title: texts.scout_title,
              text: texts.scout_text.replace('@', TEXT.formatNumber(price)),
              onConfirm: () => {
                scoutSport(game, sportId);
                SESSION.save();
              },
            })}
          />
        )}
      </Row>
    </StackCard>
  );
}
