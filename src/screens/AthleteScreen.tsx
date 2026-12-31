/** Profile of an athlete of the team. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../app/router';
import { SESSION, useGame } from '../app/session';
import { AthletePortrait } from '../components/AthletePortrait';
import { getAgeText } from '../components/AthleteSummary';
import { Button } from '../components/Button';
import { Card, StackCard } from '../components/Card';
import { InformationRow } from '../components/InformationRow';
import { Label } from '../components/Label';
import { Medal } from '../components/Medal';
import { Money } from '../components/Money';
import { Pill } from '../components/Pill';
import { FatigueBar } from '../components/Progress';
import { Row } from '../components/Row';
import { Screen } from '../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../components/ScrollArea';
import { SkillsList } from '../components/Skills';
import { Touchable } from '../components/Touchable';
import type { Athlete } from '../engine/athlete';
import { MAX_PINNED_SPORTS } from '../engine/constants';
import { Game, getMedalYear } from '../engine/game';
import { getHealthText, getPotentialText, getTraitDescription } from '../engine/labels';
import { TEXT } from '../i18n/text';
import { openMessage, openQuestion } from '../popups';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../theme';
import { checkWaitingCharacter } from './immediateDialogs';

/** Height of the rows, whatever their number. */
const ROW_HEIGHT = 22;

function askFireAthlete(game: Game, athlete: Athlete): void {
  const { last_athlete: lastAthlete, fire_athlete: fireAthlete } = TEXT.data.popup;
  // The team would be empty
  if (game.team.length <= 1) {
    openMessage(lastAthlete);
    return;
  }
  openQuestion({
    ...fireAthlete,
    onConfirm: () => {
      game.fireAthlete(athlete.id);
      SESSION.save();
      ROUTER.goBack();
    },
  });
}

/** Change the sports displayed on the portrait. */
function togglePinnedSport(game: Game, athlete: Athlete, sportId: string): void {
  if (athlete.togglePinnedSport(sportId, game.unlockedSports)) {
    SESSION.save();
    return;
  }
  const { pin_full_title: title, pin_full: text } = TEXT.data.athlete;
  openMessage({ title, text: text.replace('@', String(MAX_PINNED_SPORTS)) });
}

function MainInformation({ athlete, width }: { athlete: Athlete; width: number }) {
  const unit = useUnit();
  const game = useGame();
  // Everything which has not been introduced yet is hidden
  const isUnlocked = (...modes: string[]) => modes.some(mode => game.unlockedModes.includes(mode));
  const canFire = isUnlocked('fire');
  const portraitSize = SIZES.portrait * unit;
  const margin = SIZES.margin * unit;
  const size = { width: width - portraitSize - 3 * margin - 3 * unit, height: ROW_HEIGHT * unit };
  return (
    <Card width={width}>
      <Row gap={SIZES.margin} style={{ padding: margin }}>
        <View style={{ gap: margin }}>
          <Touchable guideId="portrait" style={{}}>
            <AthletePortrait athlete={athlete} size={portraitSize} hasBadge hasHurtIcon />
          </Touchable>
          {canFire && (
            <Button
              label={TEXT.data.athlete.fire} color="red" width={portraitSize}
              height={SIZES.button * unit} onPress={() => askFireAthlete(game, athlete)}
            />
          )}
        </View>
        <View style={{ gap: margin }}>
          <Touchable guideId="salary" style={{}}>
            <Money amount={athlete.salary} mode="salary" {...size} />
          </Touchable>
          <Pill text={getAgeText(athlete)} {...size} />
          {isUnlocked('fatigue') && (
            <FatigueBar fatigue={athlete.fatigue} size={FONT_SIZES.label} {...size} />
          )}
          {isUnlocked('reputation') && (
            <Pill
              text={TEXT.data.general.reputation.replace(
                '@', TEXT.formatFollowers(athlete.reputation))}
              {...size}
            />
          )}
          {isUnlocked('illness', 'injury') && <Pill text={getHealthText(athlete)} {...size} />}
        </View>
      </Row>
    </Card>
  );
}

function MedalsCard({ athlete, width }: { athlete: Athlete; width: number }) {
  const unit = useUnit();
  const game = useGame();
  const [isFolded, setFolded] = useState(false);
  const { general, sports } = TEXT.data;
  const medals = game.getMedalsFromAthlete(athlete.id);
  const year = general.year[0].toUpperCase() + general.year.slice(1);
  if (medals.length === 0) {
    return null;
  }
  return (
    <Card
      width={width} title={general.medals} isFolded={isFolded} onFold={() => setFolded(!isFolded)}>
      {!isFolded && (
        <View style={{ padding: SIZES.margin * unit, gap: 5 * unit }}>
          {medals.map((medal, index) => (
            <Row key={index} gap={SIZES.margin}>
              <Medal type={medal.type_medal} size={(SIZES.medal - 5) * unit} />
              <Label font="title" style={{ flex: 1 }}>
                {`${sports[medal.sport_id].name} - ${year} ${getMedalYear(medal)}`}
              </Label>
            </Row>
          ))}
        </View>
      )}
    </Card>
  );
}

export function AthleteScreen({ athlete }: ScreensParams['athlete']) {
  const unit = useUnit();
  const game = useGame();
  const [areSkillsFolded, setSkillsFolded] = useState(false);
  const { athlete: texts, traits, general } = TEXT.data;
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const potential = getPotentialText(game, athlete, 'name');
  const canPlan = game.unlockedModes.includes('planification') &&
    game.getMainAction() === 'plan' && game.team.includes(athlete);
  return (
    <Screen
      titleIcon="team" money={game.money} navigationId="team" onBack={() => ROUTER.goBack()}>
      {({ width, height }) => {
        const cardWidth = width - LIST_MARGINS * unit;
        return (
          <Card width={width} title={athlete.fullName} style={{ height }}>
            <ScrollArea isMain>
              <MainInformation athlete={athlete} width={cardWidth} />
              {canPlan && (
                <Button
                  label={texts.plan} width={cardWidth} height={SIZES.button * unit}
                  onPress={() => checkWaitingCharacter(game) ||
                    ROUTER.navigate('schedule', { athlete })}
                />
              )}
              {/* The first athlete does not have any trait before they are introduced */}
              {athlete.trait !== '' && (
                <StackCard backgroundColor={COLORS.cardInCard} gap={3}>
                  <Label font="title" size={FONT_SIZES.button}>
                    {texts.trait + TEXT.colon + traits[athlete.trait].name}
                  </Label>
                  <Label color={COLORS.grayText}>{getTraitDescription(game, athlete.trait)}</Label>
                </StackCard>
              )}
              {potential !== '' && (
                <StackCard backgroundColor={COLORS.cardInCard} guideId="potential">
                  <InformationRow
                    text={potential} size={FONT_SIZES.button} font="title"
                    onPress={() => openMessage({
                      title: potential, text: getPotentialText(game, athlete, 'description'),
                    })}
                  />
                </StackCard>
              )}
              <Card
                width={cardWidth} title={general.skills} isFolded={areSkillsFolded}
                onFold={() => setSkillsFolded(!areSkillsFolded)}>
                {!areSkillsFolded && (
                  <View style={{ paddingHorizontal: 0.05 * cardWidth, paddingVertical: 8 * unit }}>
                    <SkillsList
                      skills={athlete.getSkills(mainSport)} mainSport={mainSport}
                      width={0.9 * cardWidth - 3 * unit}
                      {...game.team.includes(athlete) ? {
                        pinnedSports: athlete.getDisplayedSports(game.unlockedSports),
                        onPin: (sportId: string) => togglePinnedSport(game, athlete, sportId),
                      } : {}}
                    />
                    {game.team.includes(athlete) && (
                      <Label
                        size={FONT_SIZES.small} color={COLORS.grayText}
                        style={{ marginTop: 6 * unit }}>
                        {texts.pin_help.replace('@', String(MAX_PINNED_SPORTS))}
                      </Label>
                    )}
                  </View>
                )}
              </Card>
              <MedalsCard athlete={athlete} width={cardWidth} />
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
