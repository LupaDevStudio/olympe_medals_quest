/** Achievements unlocked in all the games. */
import React, { useMemo } from 'react';
import { View } from 'react-native';

import { ROUTER } from '../app/router';
import { useUserData } from '../app/session';
import { Card } from '../components/Card';
import { Icon } from '../components/Icon';
import { Label } from '../components/Label';
import { GoalRow, ProgressBar } from '../components/Progress';
import { Row } from '../components/Row';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import {
  AchievementCategory, ACHIEVEMENTS_ICONS, getAchievementText, getBestProgress,
  SECRET_ACHIEVEMENTS,
} from '../engine/achievementsMenu';
import type { Progress } from '../engine/achievements';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, useUnit } from '../theme';

const ICON_SIZE = 42;
const MIN_HEIGHT = 62;

type AchievementProps = {
  id: string;
  icon: string;
  isUnlocked: boolean;
  isSecret: boolean;
  progress: Progress;
};

function AchievementCard({ id, icon, isUnlocked, isSecret, progress }: AchievementProps) {
  const unit = useUnit();
  const { achievements, achievements_menu: menu } = TEXT.data;
  // The steps of a secret achievement would reveal it
  const progressText = isUnlocked || isSecret ? '' : getAchievementText(id, progress);
  const iconSize = ICON_SIZE * unit;
  return (
    <View
      accessible
      style={{
        flexDirection: 'row', alignItems: 'center', gap: 12 * unit, minHeight: MIN_HEIGHT * unit,
        paddingHorizontal: 12 * unit, paddingVertical: 9 * unit,
        borderRadius: RADIUS.card * unit, borderWidth: LINES.thin * unit,
        borderColor: isUnlocked ? COLORS.gold : COLORS.border,
        backgroundColor: isUnlocked ? COLORS.cardInCard : COLORS.card,
      }}>
      <View
        style={{
          width: iconSize, height: iconSize, borderRadius: iconSize / 2, alignItems: 'center',
          justifyContent: 'center', backgroundColor: isUnlocked ? COLORS.gold : COLORS.track,
        }}>
        <Icon
          name={icon} size={0.58 * iconSize} color={isUnlocked ? COLORS.darkBlue : COLORS.grayText}
        />
      </View>
      <View style={{ flex: 1, gap: 3 * unit }}>
        <Label
          font="title" size={FONT_SIZES.button} color={isUnlocked ? COLORS.gold : COLORS.white}>
          {achievements[id].name}
        </Label>
        <Label size={FONT_SIZES.small} color={COLORS.grayText}>
          {isSecret ? menu.secret : achievements[id].description}
        </Label>
        {progressText !== '' && (
          <Row>
            <View style={{ flex: 1 }}>
              <ProgressBar ratio={progress.value / progress.target} />
            </View>
            <Label size={FONT_SIZES.small} color={COLORS.gold}>{progressText}</Label>
          </Row>
        )}
      </View>
    </View>
  );
}

export function AchievementsScreen() {
  const userData = useUserData();
  const { achievements, achievements_menu: menu } = TEXT.data;
  const games = userData.listGames;
  // Everything is computed only once, since nothing changes in this screen
  const bestProgress = useMemo(() => getBestProgress(userData.listGames), [userData]);
  const isReputationKnown = games.some(game => game.unlockedModes.includes('reputation'));
  const isUnlocked = (id: string) => userData.achievements.includes(id);
  const total = Object.keys(achievements).length;
  const number = Object.keys(achievements).filter(isUnlocked).length;
  return (
    <Screen background="medals" titleIcon="achievements" onBack={() => ROUTER.navigate('home')}>
      {({ width, height }) => (
        <Card width={width} title={menu.title} style={{ height }}>
          <ScrollArea padding={{ top: 5, left: 10, right: 20 }}>
            <GoalRow
              text={menu.unlocked} progressText={`${number} / ${total}`} ratio={number / total}
            />
            {(Object.keys(ACHIEVEMENTS_ICONS) as AchievementCategory[]).flatMap(category => [
              <Label
                key={category} font="title" size={FONT_SIZES.subtitle} color={COLORS.gold}
                isHeader>
                {menu.categories[category]}
              </Label>,
              ...Object.entries(ACHIEVEMENTS_ICONS[category]).map(([id, icon]) => (
                <AchievementCard
                  key={id} id={id} icon={icon} isUnlocked={isUnlocked(id)}
                  isSecret={!isUnlocked(id) && (SECRET_ACHIEVEMENTS.includes(id) ||
                    (id === 'reputation' && !isReputationKnown))}
                  progress={bestProgress[id] ?? { value: 0, target: 1 }}
                />
              )),
            ])}
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
