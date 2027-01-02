/** Lists which can be scrolled, with the bar of the game. */
import React, { ComponentRef, ReactNode, useCallback, useEffect, useRef, useState } from 'react';
import { Animated, ScrollView, StyleProp, View, ViewStyle } from 'react-native';

import { GuideTargetId, HostView, setMainScroll, useGuideTarget } from '../guides/targets';
import { PAUSE_MOVING, PAUSE_STOPPED, PORTRAITS } from '../portraits/images';
import { COLORS, SIZES, useUnit } from '../theme';

/** Usual margins of the lists inside the cards, the bar being on the right. */
export const LIST_PADDING = { top: 5, left: 8.5, right: 18.5 };
/** Space around the elements of these lists, with the borders of the card. */
export const LIST_MARGINS = 30;
/** Space above the lists. */
const LIST_TOP = 8;
const BAR_WIDTH = 5;
const MIN_BAR_HEIGHT = 24;
/** Space above an element shown by the guides. */
const GUIDE_MARGIN = 40;

type Props = {
  children: ReactNode;
  /** Space around the content and between its elements, in units. */
  padding?: { top?: number; bottom?: number; left?: number; right?: number };
  gap?: number;
  /** Distance between the bar and the right border, in units. */
  barMargin?: number;
  /** Whether it is the main list of the screen, scrolled by the guides. */
  isMain?: boolean;
  /** Whether the elements outside the visible part are not drawn at all. */
  isLong?: boolean;
  /** The list goes back to its beginning when this value changes. */
  resetKey?: string | number;
  style?: StyleProp<ViewStyle>;
  contentStyle?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
};

export function ScrollArea({
  children, padding = LIST_PADDING, gap = SIZES.margin, barMargin = 8, isMain = false, isLong = false,
  resetKey, style, contentStyle, guideId,
}: Props) {
  const unit = useUnit();
  const guideTarget = useGuideTarget(guideId);
  const scrollView = useRef<ComponentRef<typeof ScrollView>>(null);
  const content = useRef<HostView>(null);
  const [offset] = useState(() => new Animated.Value(0));
  const [viewHeight, setViewHeight] = useState(0);
  const [contentHeight, setContentHeight] = useState(0);
  const heights = useRef({ view: 0, content: 0 });
  /** Element to show as soon as the size of the list is known. */
  const waitingView = useRef<HostView | null>(null);
  const [isScrolling, setScrolling] = useState(false);

  useEffect(() => {
    scrollView.current?.scrollTo({ y: 0, animated: false });
  }, [resetKey]);
  const scrollToView = useCallback((view: HostView) => {
    const { view: visible, content: total } = heights.current;
    if (visible === 0 || total === 0 || content.current === null) {
      // The list has just been created: wait for its size
      waitingView.current = view;
      return;
    }
    view.measureLayout(content.current, (_x, y) => {
      const target = Math.min(Math.max(0, y - GUIDE_MARGIN * unit), Math.max(0, total - visible));
      scrollView.current?.scrollTo({ y: target, animated: false });
    });
  }, [unit]);
  useEffect(() => isMain ? setMainScroll(scrollToView) : undefined, [isMain, scrollToView]);

  useEffect(() => {
    heights.current = { view: viewHeight, content: contentHeight };
    const view = waitingView.current;
    if (view !== null && viewHeight > 0 && contentHeight > 0) {
      waitingView.current = null;
      scrollToView(view);
    }
  }, [viewHeight, contentHeight, scrollToView]);

  const hiddenHeight = contentHeight - viewHeight;
  const barHeight = Math.max(viewHeight ** 2 / contentHeight, MIN_BAR_HEIGHT * unit);
  const { top = 0, bottom = SIZES.margin, left = 0, right = 0 } = padding;
  return (
    <View
      ref={guideTarget} collapsable={guideId === undefined} style={[{ flex: 1, marginTop: LIST_TOP * unit }, style]}
      onLayout={event => setViewHeight(event.nativeEvent.layout.height)}>
      <Animated.ScrollView
        ref={scrollView}
        removeClippedSubviews={isLong}
        showsVerticalScrollIndicator={false}
        scrollEventThrottle={16}
        onScroll={Animated.event(
          [{ nativeEvent: { contentOffset: { y: offset } } }], { useNativeDriver: true })}
        onScrollBeginDrag={() => {
          PORTRAITS.pause(PAUSE_MOVING);
          setScrolling(true);
        }}
        onScrollEndDrag={() => {
          PORTRAITS.pause(PAUSE_MOVING);
          setScrolling(false);
        }}
        onMomentumScrollEnd={() => PORTRAITS.pause(PAUSE_STOPPED)}
        onContentSizeChange={(_, height) => setContentHeight(height)}
        contentContainerStyle={[{
          paddingTop: top * unit, paddingBottom: bottom * unit, paddingLeft: left * unit,
          paddingRight: right * unit,
        }, contentStyle]}>
        <View
          ref={content} collapsable={false} removeClippedSubviews={isLong}
          style={{ gap: gap * unit }}>
          {children}
        </View>
      </Animated.ScrollView>
      {hiddenHeight > 1 && (
        <Animated.View
          pointerEvents="none"
          style={{
            position: 'absolute', top: 0, right: barMargin * unit, width: BAR_WIDTH * unit,
            height: barHeight, borderRadius: BAR_WIDTH * unit / 2,
            backgroundColor: isScrolling ? COLORS.blue : COLORS.bluePressed,
            transform: [{
              translateY: offset.interpolate({
                inputRange: [0, hiddenHeight], outputRange: [0, viewHeight - barHeight],
                extrapolate: 'clamp',
              }),
            }],
          }}
        />
      )}
    </View>
  );
}
