/** Plannings of all the team, and end of the trimester. */
import React from 'react';

import { CalendarAnimation } from '../../animations/CalendarAnimation';
import { Overlay, OVERLAYS } from '../../app/overlays';
import { ROUTER } from '../../app/router';
import { useRememberedState, useToggledIds } from '../../app/screenMemory';
import { SESSION, useGame } from '../../app/session';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Label } from '../../components/Label';
import { SegmentedControl } from '../../components/Options';
import { ProgressiveList } from '../../components/ProgressiveList';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import type { Athlete } from '../../engine/athlete';
import {
  AUTOMATIONS, getAthletesOfGroup, isAutomationUnlocked, PlanningGroupId,
} from '../../engine/automation';
import { sum } from '../../engine/math';
import type { Game } from '../../engine/game';
import { launchNewPhase } from '../../engine/phases';
import { isSeasonOpen } from '../../engine/season';
import { mustChooseSport, mustRecruit } from '../../engine/tasks';
import { getPlanningsWarnings } from '../../engine/warnings';
import { TEXT } from '../../i18n/text';
import { openMessage, openQuestion } from '../../popups';
import { COLORS, RATIOS, SIZES, useLayout } from '../../theme';
import { checkWaitingCharacter } from '../immediateDialogs';
import { BalanceCard } from './BalanceDetails';
import { PlanningCard } from './PlanningCard';
import { PlanningGroup, PlanningGroupMember } from './PlanningGroup';

const MAX_WARNINGS = 5;

function finishTrimester(game: Game, onFinish: () => void): void {
  onFinish();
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

/** `onFinish` is called once the user has confirmed. */
function askFinishTrimester(game: Game, onFinish: () => void): void {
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
    finishTrimester(game, onFinish);
    return;
  }
  const displayed = warnings.length > MAX_WARNINGS
    ? [...warnings.slice(0, MAX_WARNINGS), '...'] : warnings;
  openQuestion({
    title: planification.warning_title,
    text: `${displayed.join('\n')}\n\n${planification.warning_question}`,
    onConfirm: () => finishTrimester(game, onFinish),
  });
}

/** Groups displayed in their own tab, the competitions being with the rest of the team. */
type PlanningTab = Exclude<PlanningGroupId, 'competitions'>;

/** Card of an athlete, who can be inside the group of the competitions, or header of this group. */
type Item = {
  key: string;
  athlete?: Athlete;
  position?: 'inside' | 'last';
};

function getItems(game: Game, tab: PlanningTab, registered: Athlete[], isOpen: boolean): Item[] {
  const athletes = getAthletesOfGroup(game, tab).map(
    (athlete): Item => ({ key: athlete.id, athlete }));
  if (tab !== 'manual' || registered.length === 0) {
    return athletes;
  }
  return [
    ...athletes, { key: 'competitions' }, ...!isOpen ? [] : registered.map(
      (athlete, index): Item => ({
        key: athlete.id, athlete, position: index === registered.length - 1 ? 'last' : 'inside',
      }))];
}

/** Tabs of the buildings, once at least one of them has been unlocked. */
function getTabs(game: Game): PlanningTab[] {
  const buildings = AUTOMATIONS.filter(
    id => isAutomationUnlocked(game, id) || getAthletesOfGroup(game, id).length > 0);
  return ['manual', ...buildings];
}

function getTabName(game: Game, id: PlanningTab): string {
  const { navigation, automation } = TEXT.data;
  const name = id === 'manual' ? navigation.team : automation.filters[id];
  return `${name} (${getAthletesOfGroup(game, id).length})`;
}

export function PlanificationScreen() {
  const layout = useLayout();
  const { height, unit } = layout;
  const game = useGame();
  const [isFolded, toggle] = useToggledIds('planification_folded');
  const [isGroupOpen, toggleGroup] = useToggledIds('planification_groups');
  const [lastTab, setTab] = useRememberedState<PlanningTab>('planification_tab', 'manual');
  const tabs = getTabs(game);
  // The other games may not have the same buildings
  const tab = tabs.includes(lastTab) ? lastTab : 'manual';
  const registered = getAthletesOfGroup(game, 'competitions');
  const items = getItems(game, tab, registered, isGroupOpen('competitions'));
  const { planification } = TEXT.data;
  const tabsHeight = tabs.length > 1 ? 0.8 * RATIOS.tabs * height : 0;
  const tabsSpace = tabs.length > 1 ? RATIOS.tabs * height : 0;
  return (
    <Screen
      money={game.money} remainingMoney={game.money + game.getTrimesterTotalMoney()}
      onBack={() => ROUTER.navigate(isSeasonOpen(game) ? 'season_inscriptions' : 'game')}
      footer={(
        <Button
          label={planification.validate} color="gold" width={RATIOS.cardWidth * layout.width}
          height={RATIOS.buttonBottomBar * height} guideId="validate_button"
          onPress={() => askFinishTrimester(game, () => setTab('manual'))}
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
          <>
            {tabs.length > 1 && (
              <SegmentedControl
                role="tab" options={tabs.map(id => ({ id, name: getTabName(game, id) }))}
                selectedId={tab} onSelect={setTab} width={area.width} height={tabsHeight}
                getGuideId={id => `tab_planning_${id}`}
                style={{ marginBottom: tabsSpace - tabsHeight }}
              />
            )}
            <Card
              width={area.width} title={planification.planification}
              style={{ height: area.height - tabsSpace }}>
              <ScrollArea isMain isLong resetKey={tab}>
                {tab !== 'manual' && items.length > 0 && <BalanceCard id={tab} width={width} />}
                {items.length === 0 && (
                  <Label color={COLORS.grayText}>{planification.empty[tab]}</Label>
                )}
                <ProgressiveList
                  key={tab} isCached items={items} getKey={({ key }) => key}
                  // The pieces of a group are stuck together
                  getStyle={({ position }) =>
                    position === undefined ? undefined : { marginTop: -SIZES.margin * unit }}>
                  {({ athlete, position }, index) => {
                    if (athlete === undefined) {
                      return (
                        <PlanningGroup
                          title={planification.group_competitions} athletes={registered}
                          width={width} isFolded={!isGroupOpen('competitions')}
                          onFold={() => toggleGroup('competitions')}
                        />
                      );
                    }
                    return position === undefined ? renderAthlete(athlete, width, index) : (
                      <PlanningGroupMember width={width} isLast={position === 'last'}>
                        {cardWidth => renderAthlete(athlete, cardWidth, index)}
                      </PlanningGroupMember>
                    );
                  }}
                </ProgressiveList>
              </ScrollArea>
            </Card>
          </>
        );
      }}
    </Screen>
  );
}
