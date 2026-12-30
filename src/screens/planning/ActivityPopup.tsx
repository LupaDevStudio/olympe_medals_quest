/** Choice of an activity: category, activity, then level. */
import React, { useEffect, useRef, useState } from 'react';
import { ScrollView, View } from 'react-native';

import type { Overlay } from '../../app/overlays';
import { IconOption, OptionsGrid } from '../../components/Options';
import { Label } from '../../components/Label';
import { Money } from '../../components/Money';
import { Touchable } from '../../components/Touchable';
import { ACTIVITIES } from '../../engine/activities';
import type { Athlete } from '../../engine/athlete';
import { getCompetitionText } from '../../engine/competitions';
import type { Game } from '../../engine/game';
import {
  ActivityGroup, getActivityEffectsText, getActivityText, getFullActivitiesIds, groupActivities,
} from '../../engine/labels';
import { range } from '../../engine/math';
import { suggestActivity } from '../../engine/suggestions';
import { getBetterTraining, getUselessSkills, isRestLost } from '../../engine/activityProblems';
import type { ActivityCategory } from '../../engine/types';
import { ACTIVITY_POPUP_STATE } from '../../guides/popupState';
import { TEXT } from '../../i18n/text';
import { Popup } from '../../popups/Popup';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../../theme';

const getSkillName = (id: string): string =>
  (TEXT.data.stats as Record<string, string>)[id] ?? TEXT.data.sports[id].name;

const POPUP_HEIGHT = 600;
const ICONS_GAP = 6;
/** Buttons of the categories, which always stay at the same place when a new one is available. */
const CATEGORY_HEIGHT = 46;
const COLUMNS_CATEGORIES = 4;
/** Buttons of the sports. */
const NUMBER_VISIBLE_SPORTS = 5;
const MAX_SPORTS_ROW = 12;

/** Activities that the athlete can perform, sorted by categories. */
function getActivitiesByCategory(game: Game, athlete: Athlete, currentId: string) {
  const ids = getFullActivitiesIds(
    game.unlockedActivities, Object.keys(athlete.sports), athlete, game.unlockedSports)
    // Only one athlete represents Elysia in each competition, during the season
    .filter(id => game.isActivityOpen(id, athlete));
  const allIds = ids.includes(currentId) ? ids : [...ids, currentId];
  const categories = Object.keys(TEXT.data.activity_categories) as ActivityCategory[];
  return new Map(categories.map(
    (category): [ActivityCategory, string[]] =>
      [category, allIds.filter(id => ACTIVITIES[id].category === category)])
    .filter(([, activities]) => activities.length > 0));
}

type CategoriesProps = {
  categories: ActivityCategory[];
  selected: ActivityCategory;
  onSelect: (category: ActivityCategory) => void;
  width: number;
};

function Categories({ categories, selected, onSelect, width }: CategoriesProps) {
  const unit = useUnit();
  const gap = ICONS_GAP * unit;
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap }}>
      {categories.map(category => (
        <IconOption
          key={category} icon={`categories/${category}`} guideId={`category_${category}`}
          label={TEXT.data.activity_categories[category].name} isSelected={category === selected}
          onPress={() => onSelect(category)} height={CATEGORY_HEIGHT * unit}
          width={(width + gap) / COLUMNS_CATEGORIES - gap - 0.1}
        />
      ))}
    </View>
  );
}

type SportsProps = {
  groups: ActivityGroup[];
  selected: ActivityGroup;
  onSelect: (group: ActivityGroup) => void;
  width: number;
};

/** The sports which can be learned are too numerous for a single row. */
function Sports({ groups, selected, onSelect, width }: SportsProps) {
  const unit = useUnit();
  const numberRows = groups.length <= MAX_SPORTS_ROW ? 1 : 2;
  const canScroll = Math.ceil(groups.length / numberRows) > NUMBER_VISIBLE_SPORTS;
  const gap = ICONS_GAP * unit;
  // A part of the next sport is visible if there are others
  const size = (width + gap) / (NUMBER_VISIBLE_SPORTS + (canScroll ? 0.5 : 0)) - gap;
  return (
    <ScrollView
      horizontal scrollEnabled={canScroll} indicatorStyle="white" persistentScrollbar={canScroll}
      style={{ flexGrow: 0, marginHorizontal: 0 }}
      contentContainerStyle={{
        height: numberRows * (size + gap) - gap + (canScroll ? 1.5 * gap : 0),
        flexDirection: 'column', flexWrap: 'wrap', gap,
      }}>
      {groups.map(group => (
        <IconOption
          key={group.name} icon={`sports/${group.sportId}`} label={group.name}
          isSelected={group === selected} onPress={() => onSelect(group)} width={size}
          height={size - 0.1} guideId={`group_${group.name}`}
        />
      ))}
    </ScrollView>
  );
}

type Props = {
  overlay: Overlay;
  game: Game;
  athlete: Athlete;
  /** Position of the activity in the planning. */
  position: number;
  onConfirm: (positions: number[], activityId: string) => void;
};

export function ActivityPopup({ overlay, game, athlete, position, onConfirm }: Props) {
  const layout = useLayout();
  const { unit } = layout;
  const { popup, schedule, activity_categories: categoriesTexts } = TEXT.data;
  const [activityId, setActivityId] = useState(athlete.currentPlanning[position]);
  const [activitiesByCategory] = useState(
    () => getActivitiesByCategory(game, athlete, activityId));
  const activity = ACTIVITIES[activityId];
  const { category } = activity;
  const groups = groupActivities(activitiesByCategory.get(category) ?? [activityId]);
  const group = groups.find(({ options }) => options.some(({ id }) => id === activityId))!;
  const hasSports = groups.every(({ sportId }) => sportId !== '');

  const description = useRef<ScrollView>(null);
  useEffect(() => {
    (description.current as any)?.scrollTo?.({ y: 0, animated: false });
    ACTIVITY_POPUP_STATE.set({
      athlete, groups, group, category, activities: [...activitiesByCategory.values()].flat(),
    });
    return () => ACTIVITY_POPUP_STATE.set(null);
  });

  const chooseGroup = (newGroup: ActivityGroup) =>
    setActivityId(suggestActivity(game, athlete, newGroup.options.map(({ id }) => id), position));
  const chooseCategory = (newCategory: ActivityCategory) => setActivityId(
    suggestActivity(game, athlete, activitiesByCategory.get(newCategory)!, position));

  const betterTraining = getBetterTraining(game, athlete, activityId, position);

  const money = activity.getGain(athlete, position) - activity.price;
  const effects = [
    ...activity.allTrimester ? [schedule.take_all_trimester] : [],
    // The user knows the risks before the registration
    ...category === 'competition' ? [getCompetitionText(game, activityId, athlete)] : [],
    getActivityEffectsText(game, athlete, activity, position) || schedule.no_effect,
  ].join('\n\n');

  const width = RATIOS.cardWidth * layout.width - (2 * SIZES.margin + 3) * unit;
  const moneyWidth = 0.27 * width;
  return (
    <Popup
      overlay={overlay} height={POPUP_HEIGHT * unit} isScrollable={false}
      title={`${athlete.firstName} - ${TEXT.getMonths(game.trimester)[position]}`}
      headerRight={{
        width: moneyWidth,
        element: (
          <Money
            amount={Math.abs(money)} width={moneyWidth} height={0.5 * SIZES.header * unit}
            mode={money < 0 ? 'expense' : money > 0 ? 'gain' : undefined}
          />
        ),
      }}
      buttons={[
        { label: popup.cancel },
        // Same activity for the whole trimester
        {
          label: schedule.three_times, guideId: 'confirm_all_button',
          onPress: () => onConfirm(range(athlete.currentPlanning.length), activityId),
        },
        {
          label: popup.validate, color: 'gold', guideId: 'confirm_button',
          onPress: () => onConfirm([position], activityId),
        }]}>
      <View style={{ flex: 1, gap: SIZES.margin * unit }}>
        <Categories
          categories={[...activitiesByCategory.keys()]} selected={category}
          onSelect={chooseCategory} width={width}
        />
        <Label font="title" align="center">{categoriesTexts[category].name}</Label>
        {hasSports ? (
          <Sports
            key={category} groups={groups} selected={group} onSelect={chooseGroup} width={width} />
        ) : (
          <OptionsGrid
            options={groups.map(({ name }) => ({ id: name, name }))} selectedId={group.name}
            onSelect={name => chooseGroup(groups.find(other => other.name === name)!)}
            width={width} getGuideId={name => `group_${name}`}
          />
        )}
        {/* Levels of the activity, or types of competitions */}
        {group.options.length > 1 && (
          <OptionsGrid
            options={group.options.map(({ id, text }) => ({ id, name: text }))}
            selectedId={activityId} onSelect={setActivityId} width={width}
          />
        )}
        <Touchable guideId="description" style={{ flex: 1 }}>
          <ScrollView
            ref={description as any} indicatorStyle="white" persistentScrollbar
            contentContainerStyle={{ gap: 8 * unit, paddingHorizontal: 8 * unit }}>
            <Label font="title" color={COLORS.gold}>{getActivityText(activityId)}</Label>
            {getUselessSkills(athlete, activityId, position).map(({ id, problem, rank, limitRank }) => (
              <Label key={id} font="title" color={COLORS.expense}>
                {schedule[`${problem}_details`].replace('[SKILL]', getSkillName(id))
                  .replace('[RANK]', limitRank).replace('[CURRENT_RANK]', rank)}
              </Label>
            ))}
            {isRestLost(game, athlete, activityId, position) && (
              <Label font="title" color={COLORS.expense}>{schedule.rest_lost}</Label>
            )}
            {betterTraining !== null && (
              <Label font="title" color={COLORS.advice}>
                {schedule.better_training_details.replace('@', String(betterTraining.level))}
              </Label>
            )}
            <Label>{effects}</Label>
            <Label size={FONT_SIZES.small} color={COLORS.grayText}>
              {getActivityText(activityId, 'description')}
            </Label>
          </ScrollView>
        </Touchable>
      </View>
    </Popup>
  );
}
