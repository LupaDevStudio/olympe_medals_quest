/** Banners announcing the new achievements, above everything else. */
import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, View } from 'react-native';

import { playEffect } from '../audio/effects';
import { Icon } from '../components/Icon';
import { FittedLabel } from '../components/Label';
import { ALL_ACHIEVEMENTS_ICONS } from '../engine/achievementsMenu';
import { USER_DATA } from '../engine/userData';
import { TEXT } from '../i18n/text';
import { isReportDelayed } from '../screens/pendingPopups';
import { COLORS, FONT_SIZES, RADIUS, useLayout } from '../theme';
import { OVERLAYS } from './overlays';
import { ROUTER, ScreenId } from './router';
import { SESSION } from './session';

/** The user is reading a dialog or watching the FIGHT during these screens. */
const SCREENS_WITHOUT_NOTIFICATION: ScreenId[] = [
  'dialog', 'competition_event', 'competition_results'];
/** Beyond this number, there is only one notification for all the achievements. */
const MAX_NOTIFICATIONS = 3;
const UPDATE_DURATION = 250;
const SLIDE_DURATION = 350;
const DISPLAY_DURATION = 2600;

const HEIGHT = 66;
const MARGIN = 10;
const ICON_SIZE = 44;

type Notification = { title: string; text: string; icon: string };

function canDisplay(): boolean {
  if (SCREENS_WITHOUT_NOTIFICATION.includes(ROUTER.current.id)) {
    return false;
  }
  // The animations are in full screen, contrary to the popups
  if (OVERLAYS.list.some(({ isAnimation }) => isAnimation)) {
    return false;
  }
  // The results of the competitions must not be revealed
  const game = USER_DATA.games[SESSION.gameId];
  return game === null || (game.competitionResults.length === 0 && !isReportDelayed(game));
}

/** Take the next notification out of the list. */
function getNextNotification(): Notification | null {
  if (USER_DATA.newAchievements.length === 0 || !canDisplay()) {
    return null;
  }
  const { achievements, achievements_menu: texts } = TEXT.data;
  // The achievements of the previous versions do not have any text
  const ids = USER_DATA.newAchievements.filter(id => id in achievements);
  const isGrouped = ids.length > MAX_NOTIFICATIONS;
  USER_DATA.newAchievements = isGrouped ? [] : ids.slice(1);
  USER_DATA.save();
  if (ids.length === 0) {
    return null;
  }
  return isGrouped ? {
    title: texts.notification_several.replace('@', String(ids.length)),
    text: texts.notification_help, icon: 'achievements',
  } : {
    title: texts.notification, text: achievements[ids[0]].name,
    icon: ALL_ACHIEVEMENTS_ICONS[ids[0]],
  };
}

export function AchievementNotifier() {
  const { width, unit, insets } = useLayout();
  const [notification, setNotification] = useState<Notification | null>(null);
  const isDisplayed = useRef(false);
  const [visibleRatio] = useState(() => new Animated.Value(0));
  useEffect(() => {
    const slide = (toValue: number, easing: (value: number) => number) => Animated.timing(
      visibleRatio, { toValue, duration: SLIDE_DURATION, easing, useNativeDriver: true });
    const timer = setInterval(() => {
      const next = isDisplayed.current ? null : getNextNotification();
      if (next === null) {
        return;
      }
      isDisplayed.current = true;
      setNotification(next);
      playEffect('achievement');
      Animated.sequence([
        slide(1, Easing.out(Easing.back(1.7))), Animated.delay(DISPLAY_DURATION),
        slide(0, Easing.in(Easing.quad)),
      ]).start(() => {
        isDisplayed.current = false;
        setNotification(null);
      });
    }, UPDATE_DURATION);
    return () => clearInterval(timer);
  }, [visibleRatio]);
  if (notification === null) {
    return null;
  }

  const height = HEIGHT * unit;
  const textWidth = 0.92 * width - (ICON_SIZE + 36) * unit;
  return (
    <Animated.View
      pointerEvents="none" accessible accessibilityLiveRegion="polite"
      accessibilityLabel={`${notification.title}. ${notification.text}`}
      style={{
        position: 'absolute', top: insets.top, left: insets.left + 0.04 * width,
        width: 0.92 * width, height, flexDirection: 'row', alignItems: 'center', gap: 12 * unit,
        paddingLeft: 12 * unit, borderRadius: RADIUS.card * unit,
        backgroundColor: COLORS.popupOpaque, borderWidth: 2.2 * unit, borderColor: COLORS.gold,
        transform: [{
          translateY: visibleRatio.interpolate({
            inputRange: [0, 1], outputRange: [-height - insets.top, MARGIN * unit],
          }),
        }],
      }}>
      <View
        style={{
          width: ICON_SIZE * unit, height: ICON_SIZE * unit, borderRadius: ICON_SIZE / 2 * unit,
          alignItems: 'center', justifyContent: 'center', backgroundColor: COLORS.gold,
        }}>
        <Icon name={notification.icon} size={0.6 * ICON_SIZE * unit} color={COLORS.darkBlue} />
      </View>
      <View style={{ gap: 2 * unit }}>
        <FittedLabel color={COLORS.grayText} width={textWidth} height={0.36 * height}>
          {notification.title}
        </FittedLabel>
        <FittedLabel
          font="title" size={FONT_SIZES.subtitle} color={COLORS.gold} width={textWidth}
          height={0.42 * height}>
          {notification.text}
        </FittedLabel>
      </View>
    </Animated.View>
  );
}
