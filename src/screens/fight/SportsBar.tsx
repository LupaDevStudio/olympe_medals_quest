/** Tabs with the sports of the FIGHT, and buttons to go from one to another. */
import React, { ComponentRef, ReactNode, useEffect, useRef } from 'react';
import { ScrollView, View } from 'react-native';

import { SportBadge } from '../../components/AthletePortrait';
import { Label } from '../../components/Label';
import { FlatIconButton } from '../../components/Options';
import { Touchable } from '../../components/Touchable';
import { TEXT } from '../../i18n/text';
import {
  COLORS, FONT_SIZES, getTextWidth, LINES, RADIUS, RATIOS, useLayout,
} from '../../theme';

const ICON_SIZE = 34;
const TAB_MARGIN = 10;

type Props = { sports: string[]; index: number; onSelect: (index: number) => void };

export function SportsBar({ sports, index, onSelect }: Props) {
  const { width, height, unit } = useLayout();
  const scrollView = useRef<ComponentRef<typeof ScrollView>>(null);
  const tabs = sports.map(id => ({
    id, name: TEXT.data.sports[id].name,
    width: getTextWidth(TEXT.data.sports[id].name, 'title', FONT_SIZES.subtitle * unit) +
      (ICON_SIZE + 3 * TAB_MARGIN) * unit,
  }));

  // Display the selected tab in the middle
  const position = TAB_MARGIN * unit + tabs.slice(0, index).reduce(
    (total, tab) => total + tab.width + TAB_MARGIN * unit, 0) + tabs[index].width / 2;
  useEffect(() => {
    scrollView.current?.scrollTo({ x: Math.max(0, position - width / 2), animated: true });
  }, [position, width]);

  const barHeight = RATIOS.topBar * height;
  return (
    <View
      style={{
        height: barHeight, backgroundColor: COLORS.bar, borderBottomWidth: LINES.large * unit,
        borderBottomColor: COLORS.border,
      }}>
      <ScrollView
        ref={scrollView} horizontal persistentScrollbar indicatorStyle="white"
        contentContainerStyle={{
          alignItems: 'center', gap: TAB_MARGIN * unit, paddingHorizontal: TAB_MARGIN * unit,
        }}>
        {tabs.map((tab, tabIndex) => {
          const isSelected = tabIndex === index;
          return (
            <Touchable
              key={tab.id} role="tab" label={tab.name} state={{ selected: isSelected }}
              onPress={isSelected ? undefined : () => onSelect(tabIndex)}
              style={{
                width: tab.width, height: 0.6 * barHeight, flexDirection: 'row',
                alignItems: 'center', gap: TAB_MARGIN * unit, paddingLeft: TAB_MARGIN * unit,
                borderRadius: RADIUS.button * unit,
                backgroundColor: isSelected ? COLORS.selected : COLORS.segments,
              }}
              pressedStyle={{ backgroundColor: COLORS.border }}>
              <SportBadge sportId={tab.id} size={ICON_SIZE * unit} />
              <Label font="title" size={FONT_SIZES.subtitle} lines={1}>{tab.name}</Label>
            </Touchable>
          );
        })}
      </ScrollView>
    </View>
  );
}

type FooterProps = Props & {
  /** Main button of the screen, between the two arrows. */
  children: (width: number) => ReactNode;
};

export function SportsFooter({ sports, index, onSelect, children }: FooterProps) {
  const { width, height } = useLayout();
  const { previous, next } = TEXT.data.accessibility;
  if (sports.length === 1) {
    return children(RATIOS.cardWidth * width);
  }
  const size = { width: 0.16 * width, height: RATIOS.buttonBottomBar * height };
  return (
    <>
      <FlatIconButton
        icon="left_arrow" label={previous} isDisabled={index === 0} {...size}
        onPress={() => onSelect(index - 1)}
      />
      {children((RATIOS.cardWidth - 0.38) * width)}
      <FlatIconButton
        icon="right_arrow" label={next} isDisabled={index === sports.length - 1} {...size}
        onPress={() => onSelect(index + 1)}
      />
    </>
  );
}
