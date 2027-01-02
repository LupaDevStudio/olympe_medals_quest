/** Planning of an athlete for the current trimester. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER } from '../../app/router';
import { useGame } from '../../app/session';
import { AthletePortrait } from '../../components/AthletePortrait';
import { getShortTitle, usePortraitPart } from '../../components/AthleteSummary';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { FittedLabel, Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { Pill } from '../../components/Pill';
import { FatigueBar } from '../../components/Progress';
import { Row } from '../../components/Row';
import type { Athlete } from '../../engine/athlete';
import { formatPercentage, getActivityText } from '../../engine/labels';
import { getRegistration } from '../../engine/season';
import type { GuideTargetId } from '../../guides/targets';
import { TEXT } from '../../i18n/text';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';
import { getActivityWarning } from './activityWarning';

const MONTH_WIDTH = 44;

/** Fatigue and injury risk at the end of the trimester, once the user knows them. */
function AthleteState({ athlete }: { athlete: Athlete }) {
  const unit = useUnit();
  const game = useGame();
  if (!game.unlockedModes.includes('fatigue')) {
    return null;
  }
  const { fatigue, injury_risk: injuryRisk } = athlete.getStateAfterPlanning();
  return (
    <Row gap={8} style={{ height: SIZES.stateRow * unit }}>
      <FatigueBar
        fatigue={athlete.fatigue} newFatigue={fatigue} hasBackground={false}
        height={SIZES.stateRow * unit} style={{ flex: 1 }}
      />
      <Label
        size={FONT_SIZES.small} align="right" style={{ flex: 1 }}
        color={athlete.isInjuryLikely(injuryRisk, fatigue) ? COLORS.expense : COLORS.white}>
        {game.unlockedModes.includes('injury') ? TEXT.data.planification.injury.replace(
          '@', formatPercentage(athlete.getProbabilityInjury(injuryRisk, fatigue))) : ''}
      </Label>
    </Row>
  );
}

type Props = {
  athlete: Athlete;
  width: number;
  isFolded: boolean;
  onFold: () => void;
  guideId?: GuideTargetId;
};

export function PlanningCard({ athlete, width, isFolded, onFold, guideId }: Props) {
  const unit = useUnit();
  const game = useGame();
  const { planification } = TEXT.data;
  const goToAthlete = () => ROUTER.navigate('athlete', { athlete });
  const portrait = usePortraitPart({ athlete, onPress: goToAthlete });
  const money = athlete.getTrimesterMoney();
  const mode = money < 0 ? 'expense' : 'gain';
  const padding = 0.05 * width;
  if (isFolded) {
    const moneyWidth = 0.3 * width;
    return (
      <Card
        width={width} title={getShortTitle(athlete)} titleSize={FONT_SIZES.label}
        headerHeight={SIZES.bigHeader} isFolded onFold={onFold} left={portrait} guideId={guideId}
        right={{
          width: moneyWidth,
          element: (
            <Money
              amount={Math.abs(money)} mode={mode} width={moneyWidth}
              height={0.45 * SIZES.bigHeader * unit}
            />
          ),
        }}>
        <View style={{ paddingHorizontal: padding }}><AthleteState athlete={athlete} /></View>
      </Card>
    );
  }

  const registration = getRegistration(athlete);
  // The complete name is too long for a month
  const registrationText = registration === null ? undefined
    : `${TEXT.data.competitions.types[registration.type]} - ` +
      TEXT.data.sports[registration.sportId].name;
  const portraitSize = SIZES.portrait * unit;
  const margin = SIZES.margin * unit;
  const planningWidth = width - portraitSize - 3 * padding;
  const rowHeight = (portraitSize - 2 * margin) / 3;
  const buttonHeight = SIZES.skill * unit;
  return (
    <Card width={width} title={athlete.fullName} onFold={onFold} guideId={guideId}>
      <View style={{ paddingHorizontal: padding, paddingTop: 3 * unit, paddingBottom: margin, gap: margin }}>
        <AthleteState athlete={athlete} />
        <View style={{ flexDirection: 'row', gap: padding }}>
          <View style={{ gap: margin }}>
            <AthletePortrait
              athlete={athlete} size={portraitSize} hasBadge hasHurtIcon onPress={goToAthlete} />
            <Money
              amount={Math.abs(money)} mode={mode} width={portraitSize} height={buttonHeight} />
          </View>
          <View style={{ gap: margin }}>
            {TEXT.getMonths(game.trimester, true).map((month, index) => (
              <Row key={month} gap={0} style={{ height: rowHeight }}>
                <Label
                  font="title" size={FONT_SIZES.small} color={COLORS.gold}
                  style={{ width: MONTH_WIDTH * unit }}>
                  {month}
                </Label>
                <Pill
                  text={registrationText ?? getActivityText(athlete.currentPlanning[index])} height={rowHeight}
                  color={getActivityWarning(game, athlete, index)?.color}
                  width={planningWidth - MONTH_WIDTH * unit}
                />
              </Row>
            ))}
            {game.unlockedModes.includes('planification') ? (
              <Button
                label={planification.planning} width={planningWidth} height={buttonHeight}
                guideId={`planning_${athlete.id}`}
                onPress={() => ROUTER.navigate('schedule', { athlete })}
              />
            ) : (
              // The planning cannot be changed at the very beginning of the game
              <View style={{ height: buttonHeight, justifyContent: 'center' }}>
                <FittedLabel
                  size={FONT_SIZES.small} color={COLORS.grayText} width={planningWidth}
                  height={buttonHeight}>
                  {planification.locked}
                </FittedLabel>
              </View>
            )}
          </View>
        </View>
      </View>
    </Card>
  );
}
