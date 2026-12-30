/** Athletes of the team, in a list or in a grid. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams, TabId, TeamFilters } from '../app/router';
import { useRememberedState } from '../app/screenMemory';
import { useGame } from '../app/session';
import { AthletePortrait } from '../components/AthletePortrait';
import { AthleteSummary } from '../components/AthleteSummary';
import { IconButton } from '../components/Button';
import { Card } from '../components/Card';
import { Label } from '../components/Label';
import { SegmentedControl } from '../components/Options';
import { ProgressiveList } from '../components/ProgressiveList';
import { Screen } from '../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../components/ScrollArea';
import { SortControl } from '../components/Select';
import { SportsFilter } from '../components/SportsFilter';
import { Touchable } from '../components/Touchable';
import type { Athlete } from '../engine/athlete';
import { AUTOMATIONS, getAutomaticAthletes } from '../engine/automation';
import { STATS } from '../engine/constants';
import type { Game } from '../engine/game';
import { getHealthText, getPotentialText } from '../engine/labels';
import { getAthletesFromGroup, getGroups, GroupId } from '../engine/plannings';
import { getRank } from '../engine/skills';
import {
  AthletesOrder, filterAthletes, getSportsOfAthletes, MIN_ATHLETES_TO_SORT, sortAthletes,
} from '../engine/sorting';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, SIZES, useUnit } from '../theme';

export const TEAM_TABS: TabId[] = ['team', 'recruit', 'activities_menu'];
const NUMBER_COLUMNS = 3;
const GAP = 10;
/** Filter on the state of the athletes. */
const GROUPS_HEIGHT = 36;

const goToAthlete = (athlete: Athlete) => ROUTER.navigate('athlete', { athlete });

function getSortedValue(athlete: Athlete, order: AthletesOrder): string {
  const { general } = TEXT.data;
  if (order === 'reputation') {
    return general.reputation.replace('@', TEXT.formatFollowers(athlete.reputation));
  }
  const stat = STATS.find(id => id === order);
  if (stat !== undefined) {
    return TEXT.data.stats[stat] + TEXT.colon + getRank(athlete.stats[stat].points).rank;
  }
  return order === 'old_age' ? general.age.replace('@', String(athlete.age))
    : general.salary + TEXT.addCurrency(TEXT.formatShortMoney(athlete.salary));
}

function getInformation(game: Game, athlete: Athlete, order: AthletesOrder): string {
  const { traits } = TEXT.data;
  const information = [
    // The first athlete does not have any trait before they are introduced
    ...athlete.trait !== '' ? [traits[athlete.trait].name] : [],
    // Display the value used to sort the athletes
    getSortedValue(athlete, order),
  ].join('  -  ');
  // The effects of the age are on their own line
  const potential = athlete.getPhysicalPotential() < 1
    ? getPotentialText(game, athlete, 'name') : '';
  return potential === '' ? information : `${information}\n${potential}`;
}

function AthleteTile({ athlete, size }: { athlete: Athlete; size: number }) {
  const unit = useUnit();
  return (
    <Touchable
      onPress={() => goToAthlete(athlete)} label={athlete.fullName}
      style={{
        width: size, height: size, alignItems: 'center', justifyContent: 'space-between',
        padding: 6 * unit, borderRadius: RADIUS.portrait * unit,
        backgroundColor: COLORS.cardInCard,
      }}
      pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
      <Label size={FONT_SIZES.small} lines={1} align="center">{athlete.firstName}</Label>
      <View style={{ alignSelf: 'stretch', height: LINES.thin * unit, backgroundColor: COLORS.border }} />
      <AthletePortrait
        athlete={athlete} size={0.6 * size} hasBadge hasHurtIcon
        onPress={() => goToAthlete(athlete)}
      />
    </Touchable>
  );
}

export function TeamScreen({ filters: shortcutFilters }: ScreensParams['team']) {
  const unit = useUnit();
  const game = useGame();
  const { team: texts, accessibility, automation } = TEXT.data;
  const [isGrid, setGrid] = useRememberedState('team_grid', false);
  const [chosenOrder, setOrder] = useRememberedState<AthletesOrder>('team_order', 'level');
  const canSort = game.team.length >= MIN_ATHLETES_TO_SORT;
  const orders = Object.entries({ ...texts.sort, ...TEXT.data.stats })
    .map(([id, name]) => ({ id: id as AthletesOrder, name }))
    .filter(({ id }) => !['reputation', 'fatigue'].includes(id) || game.unlockedModes.includes(id));
  // This order may come from another game
  const order = orders.some(({ id }) => id === chosenOrder) ? chosenOrder : 'level';
  const [rememberedFilters, setRememberedFilters] = useRememberedState<TeamFilters>(
    'team_filters', { sportId: '', group: 'all' });
  const filters = shortcutFilters ?? rememberedFilters;
  const changeFilters = (changes: Partial<TeamFilters>) => {
    const newFilters = { ...filters, ...changes };
    if (shortcutFilters === undefined) {
      setRememberedFilters(newFilters);
    } else {
      ROUTER.updateParams({ filters: newFilters });
    }
  };
  const sports = getSportsOfAthletes(game.team);
  const sportId = canSort && sports.includes(filters.sportId) ? filters.sportId : '';
  // The groups depend on the fatigue
  const hasGroups = canSort && game.unlockedModes.includes('fatigue');
  const groups = getGroups(game).map(({ id, name }) => ({
    id, name: `${name} (${filterAthletes(getAthletesFromGroup(game, id), sportId).length})` }));
  const group = hasGroups && groups.some(({ id }) => id === filters.group) ? filters.group : 'all';
  // The athletes entrusted to a building can be hidden
  const modes = canSort ? AUTOMATIONS.filter(id => getAutomaticAthletes(game, id).length > 0) : [];
  const modesOptions = modes.length === 0 ? ['all' as const] : ['all', 'manual', ...modes] as const;
  const mode = modesOptions.find(id => id === filters.mode) ?? 'all';
  const athletes = sortAthletes(
    filterAthletes(group === 'all' ? game.team : getAthletesFromGroup(game, group), sportId)
      .filter(({ automation: id }) => mode === 'all' || (id ?? 'manual') === mode),
    order, game.unlockedSports, sportId);
  const buttonSize = 0.65 * SIZES.header * unit;
  return (
    <Screen
      titleIcon="team" money={game.money} navigationId="team" tabs={TEAM_TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => {
        const listWidth = width - LIST_MARGINS * unit;
        const tileSize = (listWidth - (NUMBER_COLUMNS - 1) * GAP * unit) / NUMBER_COLUMNS - 0.1;
        return (
          <Card
            width={width} style={{ height }}
            title={`${game.team.length} / ${game.maxAthletes}${texts.athletes}`}
            right={{
              width: buttonSize,
              element: (
                <IconButton
                  icon={isGrid ? 'detailed_view' : 'grid_view'} size={buttonSize} iconRatio={0.6}
                  label={isGrid ? accessibility.list_view : accessibility.grid_view}
                  radius={RADIUS.small} onPress={() => setGrid(!isGrid)}
                />
              ),
            }}>
            {canSort && (
              <>
                <View style={{ alignItems: 'center', marginTop: 5 * unit }}>
                  <SortControl
                    options={orders} selectedId={order} onSelect={setOrder}
                    width={width - 20 * unit}
                  />
                </View>
                <SportsFilter sports={sports} selectedId={sportId} onSelect={id => changeFilters({ sportId: id })} />
              </>
            )}
            {hasGroups && (
              <SegmentedControl<GroupId | 'all'>
                options={[{ id: 'all', name: texts.all }, ...groups]} selectedId={group}
                onSelect={id => changeFilters({ group: id })} width={width - 20 * unit} height={GROUPS_HEIGHT * unit}
                size={FONT_SIZES.small} style={{ alignSelf: 'center', marginTop: 8 * unit }}
              />
            )}
            {modes.length > 0 && (
              <SegmentedControl
                options={modesOptions.map(id => ({ id, name: automation.filters[id] }))}
                selectedId={mode} onSelect={id => changeFilters({ mode: id })}
                width={width - 20 * unit} height={GROUPS_HEIGHT * unit} size={FONT_SIZES.small}
                style={{ alignSelf: 'center', marginTop: 8 * unit }}
              />
            )}
            <ScrollArea
              isMain resetKey={`${isGrid}${order}${sportId}${group}${mode}`}
              style={{ marginTop: 13 * unit }}>
              {athletes.length === 0 && <Label>{texts.no_result}</Label>}
              {isGrid ? (
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: GAP * unit }}>
                  <ProgressiveList items={athletes} getKey={athlete => athlete.id}>
                    {athlete => <AthleteTile athlete={athlete} size={tileSize} />}
                  </ProgressiveList>
                </View>
              ) : (
                <ProgressiveList items={athletes} getKey={athlete => athlete.id}>
                  {athlete => (
                    <AthleteSummary
                      athlete={athlete} width={listWidth}
                      information={getInformation(game, athlete, order)}
                      alert={athlete.isHurt ? getHealthText(athlete) : undefined}
                      // The time of absence is more important than the fatigue
                      hasFatigue={game.unlockedModes.includes('fatigue') && !athlete.isHurt}
                      onPress={() => goToAthlete(athlete)}
                    />
                  )}
                </ProgressiveList>
              )}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
