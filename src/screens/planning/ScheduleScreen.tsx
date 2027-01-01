/** Activities of an athlete during the trimester, and their effects. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { ArrowsFooter } from '../../components/ArrowsFooter';
import { Button } from '../../components/Button';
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
  AUTOMATIONS, getNextAthlete, getPlanningGroup, isAutomationUnlocked, isPlanningAutomatic,
  startAutomation, stopAutomation,
} from '../../engine/automation';
import {
  getAbsenceTexts, getActivityText, getInjuryLabel, getReputationLabel,
} from '../../engine/labels';
import { ROOM_CENTER } from '../../engine/constants';
import type { Game } from '../../engine/game';
import { sum } from '../../engine/math';
import { getNextPlanning } from '../../engine/plannings';
import {
  getCenterAthletes, getCenterPlaces, getCenterSports,
} from '../../engine/trainingCenter';
import { TEXT } from '../../i18n/text';
import { openChoice, openMessage, openPopup } from '../../popups';
import { COLORS, FONT_SIZES, getTextWidth, RADIUS, RATIOS, SIZES, useLayout, useUnit } from '../../theme';
import { ActivityPopup } from './ActivityPopup';
import { getActivityWarning } from './activityWarning';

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

/** Choose the sport in which an athlete is about to be trained. */
function chooseCenterSport(game: Game, athlete: Athlete): void {
  const { automation: texts, rooms, sports: names } = TEXT.data;
  const { name: title } = rooms[ROOM_CENTER];
  const sports = getCenterSports(game, athlete);
  if (sports.length === 0) {
    openMessage({ title, text: texts.no_progress.replace('[NAME]', athlete.fullName) });
    return;
  }
  const mainSport = athlete.getMainSport(game.unlockedSports);
  openChoice({
    title,
    text: texts.choose_sport.replace('[NAME]', athlete.fullName)
      .replace('[TAKEN]', String(getCenterAthletes(game).length))
      .replace('[PLACES]', String(getCenterPlaces(game))),
    options: sports.map(id => ({ id, name: names[id].name })),
    defaultId: sports.includes(mainSport) ? mainSport : sports[0],
    onConfirm: sportId => {
      startAutomation(game, athlete, 'center', sportId);
      SESSION.save();
    },
  });
}

/** Buttons to entrust an athlete to a building, or to choose the activities again. */
function AutomationButtons({ athlete, width }: { athlete: Athlete; width: number }) {
  const unit = useUnit();
  const game = useGame();
  const { automation: texts } = TEXT.data;
  const available = AUTOMATIONS.filter(id => isAutomationUnlocked(game, id));
  const gap = SIZES.margin * unit;
  const size = { height: SIZES.skill * unit, size: FONT_SIZES.small };
  if (athlete.automation !== null) {
    return (
      <Button
        {...size} label={texts.stop} width={width} guideId="automation_stop"
        onPress={() => {
          stopAutomation(game, athlete);
          SESSION.save();
        }}
      />
    );
  }
  return available.length === 0 ? null : (
    <View style={{ flexDirection: 'row', gap }}>
      {available.map(id => {
        const isFull = id === 'center' && getCenterAthletes(game).length >= getCenterPlaces(game);
        return (
          <Button
            key={id} {...size} label={isFull ? texts.full.center : texts.start[id]}
            isDisabled={isFull} guideId={`automation_${id}`}
            width={(width - (available.length - 1) * gap) / available.length}
            onPress={() => {
              if (id === 'center') {
                chooseCenterSport(game, athlete);
              } else {
                startAutomation(game, athlete, id);
                SESSION.save();
              }
            }}
          />
        );
      })}
    </View>
  );
}

export function ScheduleScreen({ athlete }: ScreensParams['schedule']) {
  const layout = useLayout();
  const { unit } = layout;
  const game = useGame();
  const { schedule: texts } = TEXT.data;
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const money = athlete.getTrimesterMoney();
  const isAutomatic = isPlanningAutomatic(athlete);

  // The arrows stay in the group of the first athlete, even if one of them is entrusted or taken back
  const [group] = useState(() => getPlanningGroup(athlete));
  const goToAthlete = (offset: number) =>
    ROUTER.updateParams({ athlete: getNextAthlete(game, athlete, group, offset) ?? athlete });
  const changeActivity = (positions: number[], activityId: string) => {
    const nextPlanning = getNextPlanning(game, athlete);
    positions.forEach(position => athlete.changeActivity(position, activityId, nextPlanning));
    SESSION.save();
  };

  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.goBack()}
      footer={(
        <ArrowsFooter
          hasArrows={getNextAthlete(game, athlete, group, 1) !== undefined} onMove={goToAthlete}>
          {(width, height) => (
            <Button
              label={texts.back} color="gold" width={width} height={height}
              guideId="schedule_validate" onPress={() => ROUTER.navigate('planification')}
            />
          )}
        </ArrowsFooter>
      )}>
      {({ width, height }) => {
        const contentWidth = 0.9 * width;
        const moneyWidth = 0.3 * width;
        const age = TEXT.data.general.short_age.replace('@', String(athlete.age));
        const ageGap = 8 * unit;
        const ageWidth = getTextWidth(age, 'text', FONT_SIZES.label * unit);
        const nameWidth = width - moneyWidth - 24 * unit - ageGap - ageWidth;
        const rowHeight = SIZES.button * unit;
        return (
          <Card width={width} style={{ height }}>
            <View
              style={{
                height: SIZES.header * unit, flexDirection: 'row', alignItems: 'center',
                paddingHorizontal: 6 * unit, gap: 6 * unit, borderBottomWidth: 2.2 * unit,
                borderBottomColor: COLORS.border,
              }}>
              <View
                style={{
                  flex: 1, flexDirection: 'row', alignItems: 'center', gap: ageGap,
                  paddingLeft: 4 * unit,
                }}>
                <FittedLabel
                  font="title" size={FONT_SIZES.subtitle} width={nameWidth} isHeader
                  height={0.9 * SIZES.header * unit}>
                  {athlete.fullName}
                </FittedLabel>
                <Label lines={1} color={COLORS.grayText} style={{ flexShrink: 0 }}>{age}</Label>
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
                <Touchable guideId="planning" style={{ gap: SIZES.margin * unit }}>
                {TEXT.getMonths(game.trimester, true).map((month, position) => (
                  <Row key={month} gap={0} style={{ width: contentWidth, justifyContent: 'space-between' }}>
                    <Label
                      font="title" size={FONT_SIZES.small} color={COLORS.gold}
                      style={{ width: 0.14 * width }}>
                      {month}
                    </Label>
                    <ActivityPill
                      athlete={athlete} position={position} height={rowHeight}
                      width={(isAutomatic ? 0.75 : 0.43) * width}
                    />
                    {!isAutomatic && (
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
                    )}
                  </Row>
                ))}
                </Touchable>
                <AutomationButtons athlete={athlete} width={contentWidth} />
              </View>
            </View>
          </Card>
        );
      }}
    </Screen>
  );
}
