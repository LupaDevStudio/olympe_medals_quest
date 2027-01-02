/** Activities unlocked for each category. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER } from '../app/router';
import { useGame } from '../app/session';
import { Card } from '../components/Card';
import { Icon } from '../components/Icon';
import { InformationRow } from '../components/InformationRow';
import { Label } from '../components/Label';
import { IconOption } from '../components/Options';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import { getActivityText, getFullActivitiesIds } from '../engine/labels';
import type { ActivityCategory } from '../engine/types';
import { TEXT } from '../i18n/text';
import { openMessage } from '../popups';
import { FONT_SIZES, SIZES, useUnit } from '../theme';
import { TEAM_TABS } from './TeamScreen';

/** The buttons do not become huge on the tablets. */
const MAX_CATEGORY_SIZE = 64;
const NUMBER_COLUMNS = 5;

export function ActivitiesMenuScreen() {
  const unit = useUnit();
  const game = useGame();
  const { activities_menu: texts, activity_categories: categories } = TEXT.data;
  // Same order as in the planning
  const categoriesIds = (Object.keys(categories) as ActivityCategory[]).filter(
    id => game.unlockedActivityCategories.includes(id));
  const [selectedId, setSelectedId] = useState(categoriesIds[0]);
  const activities = getFullActivitiesIds(
    game.getUnlockedActivitiesFromCategory(selectedId), game.unlockedSports);
  return (
    <Screen
      titleIcon="activities_menu" money={game.money} navigationId="team" tabs={TEAM_TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width }) => {
        const gap = SIZES.margin * unit;
        const size = Math.min(
          (width - 3 * unit - (NUMBER_COLUMNS + 1) * gap) / NUMBER_COLUMNS,
          MAX_CATEGORY_SIZE * unit);
        return (
          <View style={{ flex: 1, gap }}>
            <Card width={width} title={texts.categories}>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: gap - 0.1, padding: gap }}>
                {categoriesIds.map(id => (
                  <IconOption
                    key={id} icon={`categories/${id}`} label={categories[id].name}
                    isSelected={id === selectedId} onPress={() => setSelectedId(id)} width={size}
                    height={size}
                  />
                ))}
              </View>
            </Card>
            {selectedId !== undefined && (
              <Card
                width={width} title={categories[selectedId].name} style={{ flex: 1 }}
                left={{
                  width: 30 * unit,
                  element: <Icon name={`categories/${selectedId}`} size={30 * unit} />,
                }}>
                <ScrollArea isMain resetKey={selectedId}>
                  {activities.length === 0 && <Label>{texts.no_activity}</Label>}
                  {activities.map(id => (
                    <InformationRow
                      key={id} text={getActivityText(id)} size={FONT_SIZES.label}
                      onPress={() => openMessage({
                        title: getActivityText(id), text: getActivityText(id, 'description'),
                      })}
                    />
                  ))}
                </ScrollArea>
              </Card>
            )}
          </View>
        );
      }}
    </Screen>
  );
}
