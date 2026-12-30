/** Registrations of the athletes to the yearly competitions, before the other plannings. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { getShortTitle, usePortraitPart } from '../../components/AthleteSummary';
import { FIGHT_BACKGROUND } from '../../components/Background';
import { Button } from '../../components/Button';
import { Card, StackCard } from '../../components/Card';
import { Label } from '../../components/Label';
import { FatigueBar } from '../../components/Progress';
import { Row } from '../../components/Row';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import { computeState, CompetitionActivity } from '../../engine/activities';
import type { Athlete } from '../../engine/athlete';
import { estimateCompetition, getFavourite } from '../../engine/competitions';
import { REWARD_COMPETITION } from '../../engine/constants';
import { getActivityText, getHealthText } from '../../engine/labels';
import {
  cancelRegistration, canRegister, getRegisteredAthletes, getRegistration, getRepresentative,
  getSeasonAthletes, getSeasonCompetitions, getSeasonSports, register, registerBestAthletes,
} from '../../engine/season';
import { getAthletesForFight } from '../../engine/sorting';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';
import { SportsBar, SportsFooter } from '../fight/SportsBar';

const BUTTON_WIDTH = 0.36;

const formatChance = (ratio: number) => String(Math.round(100 * ratio));

/* Rewards */

/** Rewards of a competition, and athlete to beat. */
function CompetitionSummary({ activity }: { activity: CompetitionActivity }) {
  const game = useGame();
  const { competitions: texts, sports_menu: sportsTexts, countries } = TEXT.data;
  const rewards = REWARD_COMPETITION[activity.type][activity.sportCategory]!;
  const favourite = getFavourite(game, activity);
  const titleFactor = game.getTitleFactor(activity.id);
  const lines = [
    texts.favourite.replace('[NAME]', favourite.name)
      .replace('[COUNTRY]', countries[favourite.country]),
    // The victories of the user attract better rivals
    ...titleFactor > 1 ? [texts.title.replace('@', formatChance(titleFactor - 1))] : [],
  ];
  return (
    <View>
      <Label font="title" size={FONT_SIZES.button}>{texts.types[activity.type]}</Label>
      <Label size={FONT_SIZES.small} color={COLORS.gold}>
        {sportsTexts.rewards.replace('[GOLD]', TEXT.formatNumber(rewards[1]))
          .replace('[SILVER]', TEXT.formatNumber(rewards[2]))
          .replace('[BRONZE]', TEXT.formatNumber(rewards[3]))}
      </Label>
      <Label size={FONT_SIZES.small} color={COLORS.grayText}>{lines.join('\n')}</Label>
    </View>
  );
}

/* Athletes */

type RowProps = { athlete: Athlete; activity: CompetitionActivity; width: number };

/** Chances of an athlete in a competition, and button to be registered. */
function CompetitionRow({ athlete, activity, width }: RowProps) {
  const unit = useUnit();
  const game = useGame();
  const { competitions, competition_inscriptions: texts, season_inscriptions: seasonTexts } =
    TEXT.data;
  const isRegistered = getRegistration(athlete) === activity;
  const representative = getRepresentative(game, activity);
  const { podium, victory } = estimateCompetition(game, activity, athlete);
  const isTaken = representative !== undefined && !isRegistered;
  const buttonWidth = BUTTON_WIDTH * width;
  const button = {
    width: buttonWidth, height: SIZES.button * unit, size: FONT_SIZES.small,
    guideId: `season_${activity.type}`,
  };
  return (
    <Row>
      <View style={{ flex: 1 }}>
        <Label font="title">{competitions.types[activity.type]}</Label>
        <Label size={FONT_SIZES.small} color={COLORS.grayText}>
          {competitions.chances.replace('[PODIUM]', formatChance(podium))
            .replace('[VICTORY]', formatChance(victory)).replace(/\s+-\s+/, '\n')}
        </Label>
      </View>
      {isRegistered ? (
        <Button
          {...button} label={texts.unselect} color="red"
          onPress={() => {
            cancelRegistration(game, athlete);
            SESSION.save();
          }}
        />
      ) : (
        <Button
          {...button} isDisabled={!canRegister(game, athlete, activity)}
          label={isTaken ? seasonTexts.taken.replace('@', representative.firstName)
            : `${texts.select}\n(${TEXT.addCurrency(TEXT.formatNumber(activity.price))})`}
          onPress={() => {
            register(athlete, activity);
            SESSION.save();
          }}
        />
      )}
    </Row>
  );
}

type CardProps = { athlete: Athlete; competitions: CompetitionActivity[]; width: number };

function AthleteCard({ athlete, competitions, width }: CardProps) {
  const unit = useUnit();
  const game = useGame();
  const portrait = usePortraitPart({
    athlete, onPress: () => ROUTER.navigate('athlete', { athlete }) });
  const registration = getRegistration(athlete);
  const padding = 0.04 * width;
  const isElsewhere = registration !== null && !competitions.includes(registration);
  return (
    <Card
      width={width} title={getShortTitle(athlete)} titleSize={FONT_SIZES.label} left={portrait}
      headerHeight={SIZES.bigHeader}
      backgroundColor={registration !== null && !isElsewhere ? COLORS.selected : undefined}>
      <View style={{ padding, gap: SIZES.margin * unit }}>
        {athlete.isHurt ? <Label color={COLORS.expense}>{getHealthText(athlete)}</Label> : (
          <>
            {game.unlockedModes.includes('fatigue') && (
              <FatigueBar
                fatigue={athlete.fatigue} hasBackground={false} height={SIZES.stateRow * unit}
                newFatigue={registration === null ? undefined : computeState(athlete, 1).fatigue}
              />
            )}
            {isElsewhere && (
              <Label size={FONT_SIZES.small} color={COLORS.gold}>
                {TEXT.data.season_inscriptions.other.replace('@', getActivityText(registration.id))}
              </Label>
            )}
            {competitions.map(activity => (
              <CompetitionRow
                key={activity.id} athlete={athlete} activity={activity} width={width - 2 * padding}
              />
            ))}
          </>
        )}
      </View>
    </Card>
  );
}

/* Screen */

export function SeasonScreen({ sportId: firstSport }: ScreensParams['season_inscriptions']) {
  const unit = useUnit();
  const game = useGame();
  const { season_inscriptions: texts, competition_inscriptions } = TEXT.data;
  const sports = getSeasonSports(game);
  const [index, setIndex] = useState(
    () => Math.max(0, firstSport === undefined ? 0 : sports.indexOf(firstSport)));
  const sportId: string | undefined = sports[index];
  const tabs = {
    sports, index,
    onSelect: (newIndex: number) => {
      setIndex(newIndex);
      // The same sport is displayed when the user comes back
      ROUTER.updateParams({ sportId: sports[newIndex] });
    },
  };
  const registered = getRegisteredAthletes(game);
  const goToPlannings = () => ROUTER.navigate('planification');
  return (
    <Screen
      title={texts.title} money={game.money}
      remainingMoney={game.money + game.getTrimesterTotalMoney()}
      background={FIGHT_BACKGROUND} subBar={sports.length > 0 && <SportsBar {...tabs} />}
      onBack={() => ROUTER.navigate('game')}
      footer={(
        <SportsFooter {...tabs}>
          {(width, height) => (
            <Button
              label={texts.plan} color="gold" width={width} height={height}
              guideId="validate_button"
              onPress={() => registered.length > 0 ? goToPlannings() : openQuestion({
                title: texts.empty_title, text: texts.empty_text, onConfirm: goToPlannings })}
            />
          )}
        </SportsFooter>
      )}>
      {({ width, height }) => {
        const listWidth = width - LIST_MARGINS * unit;
        if (sportId === undefined) {
          return (
            <StackCard style={{ width }}>
              <Label align="center">{texts.no_sport}</Label>
            </StackCard>
          );
        }
        const competitions = getSeasonCompetitions(game, sportId);
        return (
          <Card
            width={width} style={{ height }}
            title={TEXT.replaceNumber(texts.registered, registered.length)}>
            <ScrollArea isMain resetKey={sportId}>
              <StackCard backgroundColor={COLORS.cardInCard} guideId="season_rewards">
                {competitions.map(
                  activity => <CompetitionSummary key={activity.id} activity={activity} />)}
                <Button
                  label={competition_inscriptions.auto} width={listWidth - 24 * unit}
                  height={SIZES.button * unit} size={FONT_SIZES.small}
                  onPress={() => {
                    registerBestAthletes(game);
                    SESSION.save();
                  }}
                />
              </StackCard>
              {getAthletesForFight(getSeasonAthletes(game), sportId).map(athlete => (
                <AthleteCard
                  key={athlete.id} athlete={athlete} competitions={competitions} width={listWidth}
                />
              ))}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
