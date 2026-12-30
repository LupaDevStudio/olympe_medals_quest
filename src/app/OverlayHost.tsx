/** Display of the current screen, and of the popups above it. */
import React, { ReactNode, useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { COLORS } from '../theme';
import { Overlay, useOverlays } from './overlays';

const FADE_DURATION = 110;

/**
 * Only the top layer can be read by the screen readers.
 *
 * The native view must always exist: without `collapsable`, it would only be created when the
 * layer is hidden from the screen readers, and all its content would move from one parent to
 * another. Android can not do it when the content changes at the same time, for example when the
 * calendar is closed, and then it does not display anything new anymore.
 */
function Layer({ isTop, children }: { isTop: boolean; children: ReactNode }) {
  return (
    <View
      collapsable={false}
      style={StyleSheet.absoluteFill} accessibilityElementsHidden={!isTop}
      importantForAccessibility={isTop ? 'auto' : 'no-hide-descendants'}>
      {children}
    </View>
  );
}

function OverlayLayer({ overlay }: { overlay: Overlay }) {
  const [opacity] = useState(
    () => new Animated.Value(overlay.isMenu || overlay.isImmediate ? 1 : 0));
  useEffect(() => {
    Animated.timing(opacity, {
      toValue: 1, duration: FADE_DURATION, useNativeDriver: true }).start();
  }, [opacity]);
  return (
    <Animated.View
      // The screen below can not be touched because this view covers it. It must not become the
      // responder of the touches, because Android would then prevent the lists inside from scrolling
      collapsable={false}
      style={[StyleSheet.absoluteFill, {
        opacity, backgroundColor: overlay.isMenu ? undefined : COLORS.overlay,
      }]}>
      {overlay.render(overlay)}
    </Animated.View>
  );
}

export function OverlayHost({ children }: { children: ReactNode }) {
  const overlays = useOverlays();
  return (
    <>
      <Layer isTop={overlays.length === 0}>{children}</Layer>
      {overlays.map((overlay, index) => (
        <Layer key={overlay.key} isTop={index === overlays.length - 1}>
          <OverlayLayer overlay={overlay} />
        </Layer>
      ))}
    </>
  );
}
