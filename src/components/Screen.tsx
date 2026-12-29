/** Common structure of the screens: background, top bar, tabs, content and navigation bar. */
import React, { ReactNode } from 'react';
import { View } from 'react-native';

import { useScreenBack } from '../app/back';
import { ROUTER, ScreenId, TabId } from '../app/router';
import { useGame, useOptionalGame } from '../app/session';
import { MenuId, getNavigationMenus, getTabBadges, isMenuUnlocked, NAVIGATION_ICONS } from '../engine/tasks';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, LINES, RADIUS, RATIOS, useLayout } from '../theme';
import { Background, getComplexBackground } from './Background';
import { IconButton } from './Button';
import { Icon } from './Icon';
import { Label } from './Label';
import { Money } from './Money';
import { SegmentedControl } from './Options';
import { Touchable } from './Touchable';

/** Height of the content above the navigation bar and below the tabs. */
const NAVIGATION_MARGIN = 0.015;

const goToMenu = (id: ScreenId) => id !== ROUTER.current.id && ROUTER.navigate(id);

/* Top bar */

type TopBarProps = {
  title?: string;
  titleIcon?: string;
  onBack?: () => void;
  /** Money of the team, and money after the expenses. */
  money?: number;
  remainingMoney?: number;
  /** Button on the right. */
  action?: ReactNode;
};

export function TopBar({ title, titleIcon, onBack, money, remainingMoney, action }: TopBarProps) {
  const { width, height, unit, insets } = useLayout();
  const barHeight = RATIOS.topBar * height;
  const buttonSize = 0.65 * barHeight;
  const margin = 0.05 * width;
  const moneyWidth = (remainingMoney === undefined ? 0.25 : 0.35) * width;
  return (
    <View
      style={{
        height: barHeight + insets.top, paddingTop: insets.top, backgroundColor: COLORS.bar,
        borderBottomWidth: LINES.large * unit, borderBottomColor: COLORS.gold,
      }}>
      <View
        style={{
          position: 'absolute', top: insets.top, bottom: 0, alignItems: 'center',
          justifyContent: 'center', left: margin, right: margin,
          paddingHorizontal: buttonSize, transform: [{
            translateX: remainingMoney === undefined ? 0 : -0.125 * width,
          }],
        }}>
        {title !== undefined && (
          <Label font="title" size={FONT_SIZES.title} align="center" isHeader>{title}</Label>
        )}
        {titleIcon !== undefined && (
          <Icon name={titleIcon} size={0.7 * barHeight} color={COLORS.white} />
        )}
      </View>
      <View
        style={{
          flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between',
          paddingHorizontal: margin,
        }}>
        {onBack === undefined ? <View /> : (
          <IconButton
            icon="left_arrow" label={TEXT.data.accessibility.back} size={buttonSize}
            iconRatio={0.6} effect="back" onPress={onBack}
          />
        )}
        {action}
        {money !== undefined && (
          <Touchable guideId="budget" style={{}}>
            <Money
              amount={money} remaining={remainingMoney} width={moneyWidth} height={buttonSize}
            />
          </Touchable>
        )}
      </View>
    </View>
  );
}

/* Navigation bar */

function NavigationBar({ selectedId }: { selectedId: MenuId }) {
  const { height, unit, insets } = useLayout();
  const game = useGame();
  const itemHeight = RATIOS.navigation * height;
  const badgeSize = 16 * unit;
  return (
    <View
      accessibilityRole="tablist"
      style={{
        flexDirection: 'row', height: itemHeight + insets.bottom, paddingBottom: insets.bottom,
        paddingHorizontal: 4 * unit, backgroundColor: COLORS.navigation,
        borderTopWidth: LINES.large * unit, borderTopColor: COLORS.gold,
      }}>
      {getNavigationMenus(game).map(({ id, badge }) => {
        const isSelected = id === selectedId;
        const color = isSelected ? COLORS.gold : COLORS.white;
        const name = TEXT.data.navigation[id];
        return (
          <Touchable
            key={id} role="tab" guideId={`menu_${id}`} state={{ selected: isSelected }}
            label={badge > 0 ? `${name}, ${badge}` : name}
            onPress={id === ROUTER.current.id ? undefined : () => goToMenu(id)}
            style={{
              flex: 1, marginHorizontal: 3 * unit, marginVertical: 3 * unit,
              alignItems: 'center', justifyContent: 'center', gap: 2 * unit,
              borderRadius: RADIUS.button * unit,
              backgroundColor: isSelected ? COLORS.pill : undefined,
            }}
            pressedStyle={{ backgroundColor: COLORS.pill }}>
            <Icon name={NAVIGATION_ICONS[id]} size={0.42 * itemHeight} color={color} />
            <Label size={10} color={color} lines={1}>{name}</Label>
            {badge > 0 && (
              <View
                style={{
                  position: 'absolute', top: 1 * unit, left: '50%', marginLeft: 10 * unit,
                  minWidth: badgeSize, height: badgeSize, borderRadius: badgeSize / 2,
                  backgroundColor: COLORS.red, alignItems: 'center', justifyContent: 'center',
                }}>
                <Label font="title" size={10}>{badge}</Label>
              </View>
            )}
          </Touchable>
        );
      })}
    </View>
  );
}

/* Tabs */

function Tabs({ screens }: { screens: TabId[] }) {
  const { width, height } = useLayout();
  const game = useGame();
  const badges = getTabBadges(game) as Record<string, number>;
  const options = screens.map(id => ({
    id, name: TEXT.data.game[id] + (badges[id] > 0 ? ` (${badges[id]})` : ''),
  }));
  const tabsHeight = 0.8 * RATIOS.tabs * height;
  return (
    <SegmentedControl
      role="tab" options={options} selectedId={ROUTER.current.id as TabId}
      onSelect={goToMenu} width={RATIOS.cardWidth * width} height={tabsHeight}
      getGuideId={id => `tab_${id}`}
      style={{ marginTop: 0.2 * RATIOS.tabs * height, alignSelf: 'center' }}
    />
  );
}

/* Screen */

export type ContentArea = { width: number; height: number };

type Props = TopBarProps & {
  /** Name of the image, the sports complex by default. */
  background?: string;
  navigationId?: MenuId;
  /** Other screens of the same part of the game. */
  tabs?: TabId[];
  /** Buttons at the bottom of the screen. */
  footer?: ReactNode;
  /** Bar just below the top bar. */
  subBar?: ReactNode;
  children: (area: ContentArea) => ReactNode;
};

export function Screen({
  background, navigationId, tabs = [], footer, subBar, children, ...topBar
}: Props) {
  const { width, height, insets } = useLayout();
  const game = useOptionalGame();
  useScreenBack(topBar.onBack);
  const unlockedTabs = tabs.filter(id => game !== null && isMenuUnlocked(game, id));
  const hasTabs = unlockedTabs.length > 1;
  const hasNavigation = navigationId !== undefined;
  const bottom = hasNavigation ? RATIOS.navigation + NAVIGATION_MARGIN
    : footer === undefined ? RATIOS.margin : RATIOS.bottomBar + RATIOS.margin;
  const top = RATIOS.topBar + (hasNavigation ? NAVIGATION_MARGIN : RATIOS.margin) +
    (hasTabs ? RATIOS.tabs : 0) + (subBar === undefined ? 0 : RATIOS.topBar);
  const area = { width: RATIOS.cardWidth * width, height: (1 - top - bottom) * height };
  return (
    <View style={{ flex: 1, backgroundColor: COLORS.darkBlue }}>
      <Background name={background ?? (game === null ? 'office' : getComplexBackground(game))} />
      <TopBar {...topBar} />
      {subBar}
      {hasTabs && <Tabs screens={unlockedTabs} />}
      <View
        style={{
          position: 'absolute', top: insets.top + top * height,
          left: insets.left + (width - area.width) / 2, ...area,
        }}>
        {children(area)}
      </View>
      {footer !== undefined && (
        <View
          style={{
            position: 'absolute', bottom: insets.bottom + 0.01925 * height,
            left: insets.left + (width - area.width) / 2, width: area.width,
            height: RATIOS.buttonBottomBar * height, flexDirection: 'row',
            justifyContent: 'space-between',
          }}>
          {footer}
        </View>
      )}
      {hasNavigation && (
        <View style={{ position: 'absolute', left: 0, right: 0, bottom: 0 }}>
          <NavigationBar selectedId={navigationId} />
        </View>
      )}
    </View>
  );
}
