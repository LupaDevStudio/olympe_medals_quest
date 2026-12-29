/** Plannings of all the team, and end of the trimester. */
import React from 'react';
import { View } from 'react-native';

import { CalendarAnimation } from '../../animations/CalendarAnimation';
import { Overlay, OVERLAYS } from '../../app/overlays';
import { ROUTER } from '../../app/router';
import { useToggledIds } from '../../app/screenMemory';
import { SESSION, useGame } from '../../app/session';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { ProgressiveList } from '../../components/ProgressiveList';
import { Screen } from '../../components/Screen';
import { ScrollArea } from '../../components/ScrollArea';
import { sum } from '../../engine/math';
import type { Game } from '../../engine/game';
import { launchNewPhase } from '../../engine/phases';
import { mustChooseSport, mustRecruit } from '../../engine/tasks';
import { getPlanningsWarnings } from '../../engine/warnings';
import { TEXT } from '../../i18n/text';
import { openMessage, openPopup, openQuestion } from '../../popups';
import { FONT_SIZES, RATIOS, useLayout } from '../../theme';
import { checkWaitingCharacter } from '../immediateDialogs';
import { PlanningCard } from './PlanningCard';
import { TemplatesPopup } from './TemplatesPopup';

const MAX_WARNINGS = 5;

function finishTrimester(game: Game): void {
  const { year, trimester } = TEXT.data.general;
  const title = `${year} ${game.year} - ${trimester} ${game.trimester}`;
  const firstMonth = 3 * (game.trimester - 1);
  const months = TEXT.getMonths(game.trimester);
  launchNewPhase(game);
  SESSION.save();
  months.push(TEXT.getMonths(game.trimester)[0]);
  // Show that the time goes by, before the news of the next trimester
  const finish = (overlay: Overlay) => overlay.close() && ROUTER.navigate('game');
  OVERLAYS.open({
    isAnimation: true,
    onBack: finish,
    render: overlay => (
      <CalendarAnimation
        title={title} months={months} firstMonth={firstMonth}
        onFinish={() => finish(overlay)}
      />
    ),
  });
}

function askFinishTrimester(game: Game): void {
  const { popup, planification } = TEXT.data;
  if (checkWaitingCharacter(game)) {
    return;
  }
  if (mustChooseSport(game)) {
    openMessage({ ...popup.choose_sport, onClose: () => ROUTER.navigate('sports_menu') });
    return;
  }
  if (mustRecruit(game)) {
    openMessage({ ...popup.no_athlete, onClose: () => ROUTER.navigate('recruit') });
    return;
  }
  // The team cannot get into debt to pay the activities
  const price = sum(game.team.map(athlete => athlete.getTrimesterPriceActivities()));
  if (price > Math.max(game.money, 0)) {
    openMessage(popup.not_enough_money);
    return;
  }
  // Ask a confirmation only if there is a problem
  const warnings = getPlanningsWarnings(game);
  if (warnings.length === 0) {
    finishTrimester(game);
    return;
  }
  const displayed = warnings.length > MAX_WARNINGS
    ? [...warnings.slice(0, MAX_WARNINGS), '...'] : warnings;
  openQuestion({
    title: planification.warning_title,
    text: `${displayed.join('\n')}\n\n${planification.warning_question}`,
    onConfirm: () => finishTrimester(game),
  });
}

export function PlanificationScreen() {
  const { width, height, unit } = useLayout();
  const game = useGame();
  const [isFolded, toggle] = useToggledIds('planification_folded');
  const { planification, plannings } = TEXT.data;
  const hasTemplates = game.unlockedModes.includes('planning_templates');
  const buttonHeight = RATIOS.buttonBottomBar * height;
  const buttonWidth = (hasTemplates ? (RATIOS.cardWidth - 0.03) / 2 : RATIOS.cardWidth) * width;
  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.navigate('game')}
      footer={(
        <>
          {hasTemplates && (
            <Button
              label={plannings.button} icon="calendar" size={FONT_SIZES.label} width={buttonWidth}
              height={buttonHeight} guideId="templates_button"
              onPress={() => openPopup(
                overlay => <TemplatesPopup overlay={overlay} />, () => {})}
            />
          )}
          <Button
            label={planification.validate} color="gold" width={buttonWidth} height={buttonHeight}
            guideId="validate_button" onPress={() => askFinishTrimester(game)}
          />
        </>
      )}>
      {area => (
        <Card width={area.width} title={planification.planification} style={{ height: area.height }}>
          <ScrollArea isMain padding={{ top: 5, left: 10, right: 20 }}>
            <ProgressiveList items={game.team} getKey={athlete => athlete.id}>
              {(athlete, index) => (

                  <PlanningCard
                    athlete={athlete} width={area.width - 33 * unit}
                    isFolded={isFolded(athlete.id)} onFold={() => toggle(athlete.id)}
                    guideId={index === 0 ? 'planning_card' : undefined}
                  />
              )}
            </ProgressiveList>
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
