/** Activities of an athlete during the trimester, and their effects. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { FittedLabel, Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { FlatIconButton } from '../../components/Options';
import { Pill } from '../../components/Pill';
import { FatigueBar } from '../../components/Progress';
import { Row } from '../../components/Row';
import { Screen } from '../../components/Screen';
import { ScrollArea } from '../../components/ScrollArea';
import { SkillsList } from '../../components/Skills';
import { Touchable } from '../../components/Touchable';
import type { Athlete } from '../../engine/athlete';
import type { Game } from '../../engine/game';
import { getActivityText, getInjuryLabel, getReputationLabel } from '../../engine/labels';
import { modulo, sum } from '../../engine/math';
import {
  areTemplatesFull, canSaveTemplate, getDefaultPlanning, MAX_PLANNING_TEMPLATES, saveTemplate,
} from '../../engine/plannings';
import { getActivityProblem } from '../../engine/activityProblems';
import { TEXT } from '../../i18n/text';
import { openMessage, openPopup } from '../../popups';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../../theme';
import { ActivityPopup } from './ActivityPopup';

const ARROW_WIDTH = 34;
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

function savePlanning(game: Game, athlete: Athlete): void {
  const texts = TEXT.data.plannings;
  const isNew = canSaveTemplate(game, athlete.currentPlanning);
  if (isNew && areTemplatesFull(game)) {
    openMessage({
      title: texts.full_title,
      text: texts.full_text.replace('@', String(MAX_PLANNING_TEMPLATES)),
    });
    return;
  }
  if (isNew) {
    saveTemplate(game, athlete.currentPlanning);
    SESSION.save();
  }
  openMessage({
    title: isNew ? texts.saved : texts.title, text: isNew ? texts.save_text : texts.already_saved,
  });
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

/** Activity of a month, with a warning if it is almost useless. */
function ActivityPill({ athlete, position, width, height }: ActivityPillProps) {
  const game = useGame();
  const activityId = athlete.currentPlanning[position];
  const text = getActivityText(activityId);
  const problem = getActivityProblem(game, athlete, activityId, position);
  if (problem === null) {
    return <Pill text={text} width={width} height={height} />;
  }
  return (
    <Pill
      text={`${text}\n${TEXT.data.schedule[problem]}`} color={COLORS.expense} maxLines={3}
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
  const hasTemplates = game.unlockedModes.includes('planning_templates');

  const goToAthlete = (offset: number) => {
    const { team } = game;
    ROUTER.updateParams({ athlete: team[modulo(team.indexOf(athlete) + offset, team.length)] });
  };
  const changeActivity = (positions: number[], activityId: string) => {
    const defaultPlanning = getDefaultPlanning(game, athlete);
    positions.forEach(position => athlete.changeActivity(position, activityId, defaultPlanning));
    SESSION.save();
  };

  const footerHeight = RATIOS.buttonBottomBar * layout.height;
  const footerWidth = layout.width *
    (hasTemplates ? (RATIOS.cardWidth - 0.03) / 2 : RATIOS.cardWidth);
  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.goBack()}
      footer={(
        <>
          {hasTemplates && (
            <Button
              label={texts.save_template} width={footerWidth} height={footerHeight}
              onPress={() => savePlanning(game, athlete)}
            />
          )}
          <Button
            label={texts.back} color="gold" width={footerWidth} height={footerHeight}
            guideId="schedule_validate" onPress={() => ROUTER.navigate('planification')}
          />
        </>
      )}>
      {({ width, height }) => {
        const contentWidth = 0.9 * width;
        const moneyWidth = 0.3 * width;
        const arrowSize = { width: ARROW_WIDTH * unit, height: 0.8 * SIZES.header * unit };
        const nameWidth = width - moneyWidth - 2 * (ARROW_WIDTH + 14) * unit;
        const rowHeight = SIZES.button * unit;
        const hasOthers = game.team.length > 1;
        return (
          <Card width={width} style={{ height }}>
            <View
              style={{
                height: SIZES.header * unit, flexDirection: 'row', alignItems: 'center',
                paddingHorizontal: 6 * unit, gap: 6 * unit, borderBottomWidth: 2.2 * unit,
                borderBottomColor: COLORS.border,
              }}>
              {hasOthers && (
                <FlatIconButton
                  icon="left_arrow" label={accessibility.previous} {...arrowSize}
                  onPress={() => goToAthlete(-1)}
                />
              )}
              <View style={{ flex: 1, paddingLeft: hasOthers ? 0 : 4 * unit }}>
                <FittedLabel
                  font="title" size={FONT_SIZES.subtitle} width={nameWidth} isHeader
                  height={0.9 * SIZES.header * unit} align={hasOthers ? 'center' : 'left'}>
                  {athlete.fullName}
                </FittedLabel>
              </View>
              {hasOthers && (
                <FlatIconButton
                  icon="right_arrow" label={accessibility.next} {...arrowSize}
                  onPress={() => goToAthlete(1)}
                />
              )}
              <Money
                amount={Math.abs(money)} mode={money < 0 ? 'expense' : money > 0 ? 'gain' : undefined}
                width={moneyWidth} height={0.65 * SIZES.header * unit}
              />
            </View>
            <View
              style={{ flex: 1, alignItems: 'center', gap: 14 * unit, paddingVertical: 14 * unit }}>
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
