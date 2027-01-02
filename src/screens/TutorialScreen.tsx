/** Tutorials already introduced by the story, sorted by categories. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { ROUTER } from '../app/router';
import { useUserData } from '../app/session';
import { Card, StackCard } from '../components/Card';
import { Label } from '../components/Label';
import { IconOption } from '../components/Options';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import { getKnownTutorials } from '../engine/events';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, useUnit } from '../theme';

const CATEGORY_HEIGHT = 58;
const NUMBER_COLUMNS = 3;
const GAP = 6;

type Category = keyof typeof TEXT.data.settings.tutorial_categories;

/** Icon and tutorials of each category. */
const CATEGORIES: { id: Category; icon: string; tutorials: string[] }[] = [
  {
    id: 'planning', icon: 'calendar',
    tutorials: ['planning', 'templates', 'fatigue', 'illness', 'injury', 'agency', 'center'],
  },
  {
    id: 'athletes', icon: 'team',
    tutorials: ['skills', 'traits', 'recruit', 'salary', 'fire', 'retirement'],
  },
  {
    id: 'sports', icon: 'sports_menu',
    tutorials: ['learn_sport', 'research', 'transfer', 'transfer_steps', 'official_sports',
      'distribution'],
  },
  { id: 'fight', icon: 'medals', tutorials: ['event', 'competitions', 'scouting', 'endless'] },
  {
    id: 'money', icon: 'money', tutorials: ['money', 'objectives', 'reputation', 'contracts'] },
  {
    id: 'facilities', icon: 'sports_complex',
    tutorials: ['sports_complex', 'expansion', 'secrets'],
  },
];

export function TutorialScreen() {
  const userData = useUserData();
  const unit = useUnit();
  const { settings, tutorial } = TEXT.data;
  const knownTutorials = getKnownTutorials(userData.listGames);
  const categories = CATEGORIES.map(category => ({
    ...category, tutorials: category.tutorials.filter(id => knownTutorials.includes(id)),
  })).filter(({ tutorials }) => tutorials.length > 0);
  const [selectedId, setSelectedId] = useState(categories[0]?.id);
  const selected = categories.find(({ id }) => id === selectedId);
  return (
    <Screen
      background="office" titleIcon="tutorial" onBack={() => ROUTER.navigate('settings')}>
      {({ width, height }) => {
        const gap = GAP * unit;
        const optionWidth = (0.93 * width - (NUMBER_COLUMNS - 1) * gap) / NUMBER_COLUMNS;
        return (
          <Card width={width} title={settings.tutorial} style={{ height }}>
            <View
              style={{
                flexDirection: 'row', flexWrap: 'wrap', gap, width: 0.93 * width,
                alignSelf: 'center', marginVertical: 8 * unit,
              }}>
              {categories.map(({ id, icon }) => (
                <IconOption
                  key={id} icon={icon} label={settings.tutorial_categories[id]} hasText
                  isSelected={id === selectedId} onPress={() => setSelectedId(id)}
                  width={optionWidth - 0.1} height={CATEGORY_HEIGHT * unit}
                />
              ))}
            </View>
            <ScrollArea padding={{ left: 8.5, right: 18.5 }} resetKey={selectedId}>
              {selected === undefined && <Label>{settings.no_tutorial}</Label>}
              {selected?.tutorials.map(id => (
                <StackCard key={id} backgroundColor={COLORS.cardInCard}>
                  <Label font="title" size={FONT_SIZES.button} color={COLORS.gold} isHeader>
                    {tutorial[id].title}
                  </Label>
                  <Label>{tutorial[id].text}</Label>
                </StackCard>
              ))}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
