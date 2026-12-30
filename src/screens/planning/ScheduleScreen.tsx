/** Activities of an athlete during the trimester, and their effects. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { Button, IconButton } from '../../components/Button';
import { Card } from '../../components/Card';
import { Icon } from '../../components/Icon';
import { FittedLabel, Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { Pill } from '../../components/Pill';
import { FatigueBar } from '../../components/Progress';
import { Row } from '../../components/Row';
import { Screen } from '../../components/Screen';
import { ScrollArea } from '../../components/ScrollArea';
import { SkillsList } from '../../components/Skills';
import { Touchable } from '../../components/Touchable';
import type { Athlete } from '../../engine/athlete';
import {
  getAbsenceTexts, getActivityText, getInjuryLabel, getReputationLabel,
} from '../../engine/labels';
import { modulo, sum } from '../../engine/math';
import {
  canLoadPlanning, canSavePlanning, getNextPlanning, isPlanningSaved, loadPlanning, savePlanning,
} from '../../engine/plannings';
import { TEXT } from '../../i18n/text';
import { openPopup } from '../../popups';
import { COLORS, FONT_SIZES, RADIUS, RATIOS, SIZES, useLayout, useUnit } from '../../theme';
import { ActivityPopup } from './ActivityPopup';
import { getActivityWarning } from './activityWarning';

/** Height of the arrows compared to the button between them. */
const ARROW_RATIO = 0.8;
const INJURY_WEIGHT = 1.43;

/** Write the name of an information above its value. */
const splitLabel = (label: string) => label.replace(/\s*:\s*/, '\n');

/** Points won in each skill at the end of the trimester. */
function getGains(athlete: Athlete): Record<string, number> {
  const state = athlete.getStateAfterPlanning();
  const newPoints: Record<string, number> = { ...state.stats, ...state.sports };
  return Object.fromEntries(athlete.getSkills().flatMap(([id, { points }]) =>
    id in newPoints && newPoints[id] !== points ? [[id, newPoints[id] - points]] : []));
}

type SavedPlanningProps = { athlete: Athlete; width: number; height: number };

/** Buttons keeping the usual planning of the athlete, and going back to it with a single touch. */
function SavedPlanningRow({ athlete, width, height }: SavedPlanningProps) {
  const unit = useUnit();
  const game = useGame();
  const { schedule: texts } = TEXT.data;
  const gap = SIZES.margin * unit;
  const size = { width: (width - gap) / 2, height, size: FONT_SIZES.label };
  const change = (action: () => void) => () => {
    action();
    SESSION.save();
  };
  return (
    <Touchable guideId="saved_planning" style={{ flexDirection: 'row', gap }}>
      <Button
        label={isPlanningSaved(athlete) ? texts.planning_saved : texts.save_planning} {...size}
        isDisabled={!canSavePlanning(athlete)} onPress={change(() => savePlanning(athlete))}
      />
      <Button
        label={texts.load_planning} {...size} isDisabled={!canLoadPlanning(game, athlete)}
        onPress={change(() => loadPlanning(game, athlete))}
      />
    </Touchable>
  );
}

/** Illness or injury of an absent athlete, and time before their return with this planning. */
function AbsenceRow({ athlete, width }: { athlete: Athlete; width: number }) {
  const unit = useUnit();
  const { name, returnText } = getAbsenceTexts(athlete);
  const iconSize = 0.8 * SIZES.button * unit;
  const padding = SIZES.margin * unit;
  const textWidth = width - iconSize - 3 * padding;
  return (
    <View
      accessible accessibilityLabel={`${name}. ${returnText}`}
      style={{
        width, flexDirection: 'row', alignItems: 'center', gap: padding, padding,
        borderRadius: RADIUS.button * unit, backgroundColor: COLORS.pill,
      }}>
      <Icon name="hurt" size={iconSize} />
      <View style={{ width: textWidth }}>
        <FittedLabel
          font="title" color={COLORS.expense} width={textWidth} height={0.5 * SIZES.button * unit}
          maxLines={1}>
          {name}
        </FittedLabel>
        <FittedLabel
          size={FONT_SIZES.label} width={textWidth} height={0.5 * SIZES.button * unit} maxLines={1}>
          {returnText}
        </FittedLabel>
      </View>
    </View>
  );
}

/** Fatigue, injury risk and reputation, once they have been introduced. */
function StateRow({ athlete, width }: { athlete: Athlete; width: number }) {
  const unit = useUnit();
  const game = useGame();
  const hasInjury = game.unlockedModes.includes('injury');
  const hasReputation = game.unlockedModes.includes('reputation');
  if (!game.unlockedModes.includes('fatigue')) {
    return null;
  }
  const { fatigue, injury_risk: injuryRisk } = athlete.getStateAfterPlanning();
  const gap = SIZES.margin * unit;
  const height = SIZES.button * unit;
  // The text about the injuries is longer than the other ones
  const weights = [1, ...hasInjury ? [hasReputation ? INJURY_WEIGHT : 1] : [], ...hasReputation ? [1] : []];
  const cellWidth = (width - (weights.length - 1) * gap) / sum(weights);
  const size = { width: cellWidth, height, size: FONT_SIZES.small };
  return (
    <Row gap={SIZES.margin}>
      <Touchable guideId="fatigue" style={{}}>
        <FatigueBar fatigue={athlete.fatigue} newFatigue={fatigue} isVertical {...size} />
      </Touchable>
      {hasInjury && (
        <Touchable guideId="injury_risk" style={{}}>
          <Pill
            text={splitLabel(getInjuryLabel(athlete, fatigue, injuryRisk))} {...size}
            width={weights[1] * cellWidth}
          />
        </Touchable>
      )}
      {hasReputation && (
        <Touchable guideId="reputation" style={{}}>
          <Pill
            text={splitLabel(getReputationLabel(
              athlete.reputation, athlete.getVirtualReputation(athlete.currentPlanning)))}
            {...size}
          />
        </Touchable>
      )}
    </Row>
  );
}

type ActivityPillProps = { athlete: Athlete; position: number; width: number; height: number };

/** Activity of a month, with a warning if it is almost useless or if another one is better. */
function ActivityPill({ athlete, position, width, height }: ActivityPillProps) {
  const game = useGame();
  const text = getActivityText(athlete.currentPlanning[position]);
  const warning = getActivityWarning(game, athlete, position);
  if (warning === null) {
    return <Pill text={text} width={width} height={height} />;
  }
  return (
    <Pill
      text={`${text}\n${warning.text}`} color={warning.color} maxLines={3}
      width={width} height={height}
    />
  );
}

export function ScheduleScreen({ athlete }: ScreensParams['schedule']) {
  const layout = useLayout();
  const { unit } = layout;
  const game = useGame();
  const { schedule: texts, accessibility } = TEXT.data;
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const money = athlete.getTrimesterMoney();
  const canSave = game.unlockedModes.includes('planning_templates');
  const hasOthers = game.team.length > 1;

  const goToAthlete = (offset: number) => {
    const { team } = game;
    ROUTER.updateParams({ athlete: team[modulo(team.indexOf(athlete) + offset, team.length)] });
  };
  const changeActivity = (positions: number[], activityId: string) => {
    const nextPlanning = getNextPlanning(game, athlete);
    positions.forEach(position => athlete.changeActivity(position, activityId, nextPlanning));
    SESSION.save();
  };

  const footerHeight = RATIOS.buttonBottomBar * layout.height;
  const arrowSize = ARROW_RATIO * footerHeight;
  const footerWidth = RATIOS.cardWidth * layout.width -
    (hasOthers ? 2 * (arrowSize + 0.03 * layout.width) : 0);
  const arrow = (icon: string, label: string, offset: number) => hasOthers && (
    <IconButton
      icon={icon} label={label} size={arrowSize} style={{ alignSelf: 'center' }}
      onPress={() => goToAthlete(offset)}
    />
  );
  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.goBack()}
      footer={(
        <>
          {arrow('left_arrow', accessibility.previous, -1)}
          <Button
            label={texts.back} color="gold" width={footerWidth} height={footerHeight}
            guideId="schedule_validate" onPress={() => ROUTER.navigate('planification')}
          />
          {arrow('right_arrow', accessibility.next, 1)}
        </>
      )}>
      {({ width, height }) => {
        const contentWidth = 0.9 * width;
        const moneyWidth = 0.3 * width;
        const nameWidth = width - moneyWidth - 24 * unit;
        const rowHeight = SIZES.button * unit;
        return (
          <Card width={width} style={{ height }}>
            <View
              style={{
                height: SIZES.header * unit, flexDirection: 'row', alignItems: 'center',
                paddingHorizontal: 6 * unit, gap: 6 * unit, borderBottomWidth: 2.2 * unit,
                borderBottomColor: COLORS.border,
              }}>
              <View style={{ flex: 1, paddingLeft: 4 * unit }}>
                <FittedLabel
                  font="title" size={FONT_SIZES.subtitle} width={nameWidth} isHeader
                  height={0.9 * SIZES.header * unit}>
                  {athlete.fullName}
                </FittedLabel>
              </View>
              <Money
                amount={Math.abs(money)} mode={money < 0 ? 'expense' : money > 0 ? 'gain' : undefined}
                width={moneyWidth} height={0.65 * SIZES.header * unit}
              />
            </View>
            <View
              style={{ flex: 1, alignItems: 'center', gap: 14 * unit, paddingVertical: 14 * unit }}>
              {athlete.isHurt && <AbsenceRow athlete={athlete} width={contentWidth} />}
              <Card width={RATIOS.cardWidth * width} title={texts.progression} style={{ flex: 1 }}>
                <ScrollArea
                  isMain gap={0} padding={{ top: 5, bottom: 5, left: 20, right: 20 }}
                  guideId="skills">
                  <SkillsList
                    skills={athlete.getSkills(mainSport)} mainSport={mainSport} hasLevelUp hasGuide
                    gains={getGains(athlete)} width={RATIOS.cardWidth * width - 45 * unit}
                  />
                </ScrollArea>
              </Card>
              <StateRow athlete={athlete} width={contentWidth} />
              <View style={{ gap: SIZES.margin * unit }}>
                {/* The planning of an absent athlete can not be saved */}
                {canSave && !athlete.isHurt && (
                  <SavedPlanningRow athlete={athlete} width={contentWidth} height={rowHeight} />
                )}
                {TEXT.getMonths(game.trimester, true).map((month, position) => (
                  <Row key={month} gap={0} style={{ width: contentWidth, justifyContent: 'space-between' }}>
                    <Label
                      font="title" size={FONT_SIZES.small} color={COLORS.gold}
                      style={{ width: 0.14 * width }}>
                      {month}
                    </Label>
                    <ActivityPill
                      athlete={athlete} position={position} width={0.43 * width} height={rowHeight}
                    />
                    <Button
                      label={texts.change} width={0.3 * width} height={rowHeight}
                      guideId={`activity_${position}`}
                      onPress={() => openPopup(overlay => (
                        <ActivityPopup
                          overlay={overlay} game={game} athlete={athlete} position={position}
                          onConfirm={changeActivity}
                        />
                      ), () => {})}
                    />
                  </Row>
                ))}
              </View>
            </View>
          </Card>
        );
      }}
    </Screen>
  );
}
