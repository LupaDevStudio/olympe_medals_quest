/** Frame of all the popups: title, content which can be scrolled, and buttons. */
import React, { ReactNode, useEffect } from 'react';
import { ScrollView, View } from 'react-native';

import type { Overlay } from '../app/overlays';
import { playEffect } from '../audio/effects';
import { Button, ButtonColor } from '../components/Button';
import { Card, HeaderPart } from '../components/Card';
import type { GuideTargetId } from '../guides/targets';
import { COLORS, LINES, RATIOS, SIZES, useLayout } from '../theme';

const BUTTONS_GAP = 10;
/** Part of the width used when there is only one button. */
const SINGLE_BUTTON_WIDTH = 0.45;

export type PopupButton = {
  label: string;
  /** Called once the popup is closed. */
  onPress?: () => void;
  color?: ButtonColor;
  isDisabled?: boolean;
  guideId?: GuideTargetId;
};

type Props = {
  overlay: Overlay;
  title: string;
  headerRight?: HeaderPart;
  buttons: PopupButton[];
  /** Height in pixels, which depends on the content by default. */
  height?: number;
  maxRatio?: number;
  /** The popups managing their own content do not need to be scrolled. */
  isScrollable?: boolean;
  children: ReactNode;
};

export function Popup({
  overlay, title, headerRight, buttons, height, maxRatio = RATIOS.maxPopup, isScrollable = true,
  children,
}: Props) {
  const layout = useLayout();
  const { unit } = layout;
  const width = RATIOS.cardWidth * layout.width;
  const maxHeight = maxRatio * layout.height;
  const margin = SIZES.margin * unit;
  useEffect(() => { playEffect('popup'); }, []);

  const buttonWidth = buttons.length === 1 ? SINGLE_BUTTON_WIDTH * width
    : (width - 2 * margin - (buttons.length - 1) * BUTTONS_GAP * unit) / buttons.length;
  const contentPadding = { paddingHorizontal: margin, paddingVertical: margin };
  return (
    <View
      style={{
        flex: 1, alignItems: 'center', justifyContent: 'center',
        paddingTop: layout.insets.top, paddingBottom: layout.insets.bottom,
      }}>
      <Card
        width={width} title={title} right={headerRight} backgroundColor={COLORS.popup}
        lineColor={COLORS.gold}
        style={{ height: height && Math.min(height, maxHeight), maxHeight }}>
        {isScrollable ? (
          <ScrollView
            style={{ flexGrow: height === undefined ? 0 : 1, flexShrink: 1 }}
            indicatorStyle="white" persistentScrollbar
            contentContainerStyle={{ ...contentPadding, gap: 10 * unit }}>
            {children}
          </ScrollView>
        ) : <View style={{ flex: 1, ...contentPadding }}>{children}</View>}
        <View
          style={{
            flexDirection: 'row', justifyContent: 'center', gap: BUTTONS_GAP * unit,
            marginHorizontal: 8 * unit, paddingVertical: margin,
            borderTopWidth: LINES.large * unit, borderTopColor: COLORS.border,
          }}>
          {buttons.map(({ label, onPress, color, isDisabled, guideId }) => (
            <Button
              key={label} label={label} color={color} isDisabled={isDisabled} guideId={guideId}
              width={buttonWidth} height={SIZES.button * unit}
              onPress={() => {
                if (overlay.close()) {
                  onPress?.();
                }
              }}
            />
          ))}
        </View>
      </Card>
    </View>
  );
}
