/** Plannings of all the team, and end of the trimester. */
import React from 'react';

import { CalendarAnimation } from '../../animations/CalendarAnimation';
import { Overlay, OVERLAYS } from '../../app/overlays';
import { ROUTER } from '../../app/router';
import { useToggledIds } from '../../app/screenMemory';
import { SESSION, useGame } from '../../app/session';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { ProgressiveList } from '../../components/ProgressiveList';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import type { Athlete } from '../../engine/athlete';
import {
  AUTOMATIONS, getAutomaticAthletes, getAutomationRoom, isPlanningAutomatic,
} from '../../engine/automation';
import { sum } from '../../engine/math';
import type { Game } from '../../engine/game';
import { launchNewPhase } from '../../engine/phases';
import { getRegisteredAthletes, isSeasonOpen } from '../../engine/season';
import { mustChooseSport, mustRecruit } from '../../engine/tasks';
import { getPlanningsWarnings } from '../../engine/warnings';
import type { AutomationId } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { openMessage, openQuestion } from '../../popups';
import { RATIOS, SIZES, useLayout } from '../../theme';
import { checkWaitingCharacter } from '../immediateDialogs';
import { BalanceDetails } from './BalanceDetails';
import { PlanningCard } from './PlanningCard';
import { PlanningGroup, PlanningGroupMember } from './PlanningGroup';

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

type Group = { id: 'competitions' | AutomationId; athletes: Athlete[] };
/** Card of an athlete, who can be inside a group, or header of a group. */
type Item = {
  key: string;
  athlete?: Athlete;
  group?: Group;
  position?: 'inside' | 'last';
};

const getGroupName = (id: Group['id']): string => id === 'competitions'
  ? TEXT.data.planification.group_competitions : TEXT.data.rooms[getAutomationRoom(id)].name;

/** The athletes whose planning has to be chosen come first, then the groups of the other ones. */
function getItems(game: Game, isGroupOpen: (id: string) => boolean): Item[] {
  const groups: Group[] = [
    { id: 'competitions', athletes: getRegisteredAthletes(game) },
    ...AUTOMATIONS.map(id => ({
      id, athletes: getAutomaticAthletes(game, id).filter(isPlanningAutomatic) })),
  ];
  const createItem = (athlete: Athlete): Item => ({ key: athlete.id, athlete });
  const others = game.team.filter(
    athlete => !groups.some(({ athletes }) => athletes.includes(athlete)));
  return [
    ...others.map(createItem),
    ...groups.filter(({ athletes }) => athletes.length > 0).flatMap(group => [
      { key: group.id, group }, ...isGroupOpen(group.id) ? group.athletes.map(
        (athlete, index): Item => ({
          ...createItem(athlete),
          position: index === group.athletes.length - 1 ? 'last' : 'inside',
        })) : []]),
  ];
}

export function PlanificationScreen() {
  const layout = useLayout();
  const { height, unit } = layout;
  const game = useGame();
  const [isFolded, toggle] = useToggledIds('planification_folded');
  const [isGroupOpen, toggleGroup] = useToggledIds('planification_groups');
  const items = getItems(game, isGroupOpen);
  const { planification } = TEXT.data;
  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.navigate(isSeasonOpen(game) ? 'season_inscriptions' : 'game')}
      footer={(
        <Button
          label={planification.validate} color="gold" width={RATIOS.cardWidth * layout.width}
          height={RATIOS.buttonBottomBar * height} guideId="validate_button"
          onPress={() => askFinishTrimester(game)}
        />
      )}>
      {area => {
        const width = area.width - LIST_MARGINS * unit;
        const renderAthlete = (athlete: Athlete, cardWidth: number, index: number) => (
          <PlanningCard
            athlete={athlete} width={cardWidth}
            isFolded={isFolded(athlete.id)} onFold={() => toggle(athlete.id)}
            guideId={index === 0 ? 'planning_card' : undefined}
          />
        );
        return (
          <Card width={area.width} title={planification.planification} style={{ height: area.height }}>
            <ScrollArea isMain isLong>
              <ProgressiveList
                isCached items={items} getKey={({ key }) => key}
                // The pieces of a group are stuck together
                getStyle={({ position }) =>
                  position === undefined ? undefined : { marginTop: -SIZES.margin * unit }}>
                {({ group, athlete, position }, index) => athlete !== undefined ? (
                  position === undefined ? renderAthlete(athlete, width, index) : (
                    <PlanningGroupMember width={width} isLast={position === 'last'}>
                      {cardWidth => renderAthlete(athlete, cardWidth, index)}
                    </PlanningGroupMember>
                  )
                ) : (
                  <PlanningGroup
                    title={getGroupName(group!.id)} athletes={group!.athletes}
                    width={width} isFolded={!isGroupOpen(group!.id)}
                    onFold={() => toggleGroup(group!.id)}>
                    {group!.id !== 'competitions' && <BalanceDetails id={group!.id} />}
                  </PlanningGroup>
                )}
              </ProgressiveList>
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
