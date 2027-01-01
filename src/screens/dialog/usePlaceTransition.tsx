/** Black screen between two places of a dialog, with the name of the new one. */
import React, { useEffect, useRef, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { Label } from '../../components/Label';
import { COLORS, FONT_SIZES, LINES, useLayout } from '../../theme';

const [FADE_OUT, FADE_IN] = [220, 320];
/** Time to read the name, and without any name. */
const [NAME_DURATION, SHORT_DURATION] = [900, 100];

export function usePlaceTransition() {
  const { unit } = useLayout();
  const [opacity] = useState(() => new Animated.Value(0));
  const [name, setName] = useState<string | null>(null);
  /** Display of the new place, which has not been done yet. */
  const showPlace = useRef<(() => void) | null>(null);
  useEffect(() => () => {
    showPlace.current = null;
    opacity.stopAnimation();
  }, [opacity]);

  const fade = (toValue: number, duration: number) =>
    Animated.timing(opacity, { toValue, duration, useNativeDriver: true });
  const reveal = () => {
    const show = showPlace.current;
    showPlace.current = null;
    if (show !== null) {
      show();
      fade(0, FADE_IN).start();
    }
  };
  const start = (newName: string | null, show: () => void) => {
    showPlace.current = show;
    setName(newName);
    Animated.sequence([
      fade(1, FADE_OUT), Animated.delay(newName === null ? SHORT_DURATION : NAME_DURATION),
    ]).start(({ finished }) => finished && reveal());
  };
  /** Show the new place at once, and tell whether there was one. */
  const finish = (): boolean => {
    const isRunning = showPlace.current !== null;
    reveal();
    return isRunning;
  };
  const cancel = () => { showPlace.current = null; };

  const screen = (
    <Animated.View
      pointerEvents="none" testID="place_transition"
      style={[
        StyleSheet.absoluteFill,
        { backgroundColor: COLORS.black, alignItems: 'center', justifyContent: 'center', opacity,
          paddingHorizontal: 20 * unit,
        }]}>
      {name !== null && (
        <>
          <Label font="title" align="center" size={1.5 * FONT_SIZES.title} color={COLORS.gold}>
            {name}
          </Label>
          <View
            style={{
              width: 60 * unit, height: LINES.thin * unit, marginTop: 8 * unit,
              backgroundColor: COLORS.gold,
            }}
          />
        </>
      )}
    </Animated.View>
  );
  return { start, finish, cancel, screen };
}
