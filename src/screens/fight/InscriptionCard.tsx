/** Athlete who can be registered in an event of the FIGHT. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { AthletePortrait } from '../../components/AthletePortrait';
import { getShortTitle, usePortraitPart } from '../../components/AthleteSummary';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Medal } from '../../components/Medal';
import { Pill } from '../../components/Pill';
import { FatigueBar } from '../../components/Progress';
import { SkillsList } from '../../components/Skills';
import type { Athlete } from '../../engine/athlete';
import { FATIGUE_FIGHT, PRICE_FIGHT_SELECTION } from '../../engine/constants';
import { SPORTS } from '../../engine/data';
import { getHealthText, getInjuryLabel } from '../../engine/labels';
import { clamp } from '../../engine/math';
import { TEXT } from '../../i18n/text';
import { FONT_SIZES, SIZES, useUnit } from '../../theme';

const MEDAL_RATIO = 0.35;

type Props = {
  athlete: Athlete;
  sportId: string;
  width: number;
  isFolded: boolean;
  onFold: () => void;
};

export function InscriptionCard({ athlete, sportId, width, isFolded, onFold }: Props) {
  const unit = useUnit();
  const game = useGame();
  const texts = TEXT.data.competition_inscriptions;
  const isUnlocked = (...modes: string[]) => modes.some(mode => game.unlockedModes.includes(mode));
  const goToAthlete = () => {
    // The same sport is displayed when the user comes back
    ROUTER.updateParams({ sportId });
    ROUTER.navigate('athlete', { athlete });
  };
  const best = game.getBestMedal(sportId, athlete.id);
  const getMedal = (size: number) => best === null ? undefined
    : <Medal type={best.type_medal} size={MEDAL_RATIO * size} />;

  const isSelected = game.isAthleteSelected(athlete, sportId);
  const price = PRICE_FIGHT_SELECTION[SPORTS[sportId].category];
  const priceText = price > 0 && !isFolded
    ? ` (${TEXT.addCurrency(TEXT.formatShortMoney(price))})` : '';
  const button = {
    label: isSelected ? texts.unselect : texts.select + priceText,
    color: isSelected ? 'red' as const : 'blue' as const,
    isDisabled: !game.canSelectAthlete(athlete, sportId),
    onPress: () => {
      game.toggleSelection(athlete.id, sportId);
      SESSION.save();
    },
  };

  const portrait = usePortraitPart({
    athlete, onPress: goToAthlete, medal: getMedal(0.8 * SIZES.bigHeader * unit) });
  if (isFolded) {
    const buttonWidth = 0.3 * width;
    return (
      <Card
        width={width} title={getShortTitle(athlete)} titleSize={FONT_SIZES.label}
        headerHeight={SIZES.bigHeader} isFolded onFold={onFold} left={portrait}
        right={{
          width: buttonWidth,
          element: (
            <Button
              {...button} width={buttonWidth} height={0.5 * SIZES.bigHeader * unit}
              size={FONT_SIZES.label}
            />
          ),
        }}
      />
    );
  }

  const portraitSize = SIZES.portrait * unit;
  const padding = 0.05 * width;
  const size = { width: width - 3 * padding - portraitSize, height: portraitSize / 3 - 8 * unit };
  const fatigue = clamp(athlete.fatigue + FATIGUE_FIGHT * athlete.getTraitFactor('fatigue'));
  // The sport and the skills that it needs are at the end
  const skills = athlete.getSkills(sportId).slice(-SPORTS[sportId].stats.length - 1);
  return (
    <Card width={width} title={athlete.fullName} onFold={onFold}>
      <View
        style={{
          paddingHorizontal: padding, paddingVertical: SIZES.margin * unit,
          gap: SIZES.margin * unit,
        }}>
        <View style={{ flexDirection: 'row', gap: padding }}>
          <AthletePortrait
            athlete={athlete} size={portraitSize} hasBadge onPress={goToAthlete}
            medal={getMedal(portraitSize)}
          />
          <View style={{ justifyContent: 'center', gap: 10 * unit }}>
            {isUnlocked('illness', 'injury') && <Pill text={getHealthText(athlete)} {...size} />}
            <FatigueBar
              fatigue={athlete.fatigue} newFatigue={fatigue} size={FONT_SIZES.label} {...size} />
            {isUnlocked('injury') && (
              <Pill text={getInjuryLabel(athlete, fatigue, athlete.injuryRisk)} {...size} />
            )}
          </View>
        </View>
        <SkillsList skills={skills} width={0.9 * width} />
        <Button
          {...button} width={0.5 * width} height={SIZES.button * unit}
          style={{ alignSelf: 'center' }} guideId={`inscription_${athlete.id}`}
        />
      </View>
    </Card>
  );
}
