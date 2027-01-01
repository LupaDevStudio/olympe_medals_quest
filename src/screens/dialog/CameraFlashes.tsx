/** Flashes of the cameras of the journalists, in front of the background. */
import React, { useEffect, useState } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';
import Svg, { Circle, Defs, RadialGradient, Stop } from 'react-native-svg';

import { COLORS, useLayout } from '../../theme';

/** Sound of the dialogs which comes with the flashes. */
export const CAMERA_SOUND = 'journalists_camera';
/**
 * Loudest clicks of the sound in seconds, and position of the flash on the screen. There are never
 * more than three flashes a second, which could be dangerous for some players.
 */
export const FLASHES: [time: number, x: number, y: number][] = [
  [0.65, 0.82, 0.45], [1.01, 0.12, 0.52], [1.51, 0.6, 0.28], [1.87, 0.93, 0.55],
  [2.38, 0.25, 0.36], [2.79, 0.72, 0.5], [3.24, 0.08, 0.42], [3.6, 0.9, 0.33],
  [4.0, 0.35, 0.55],
];
/** Diameter compared with the width of the screen. */
const SIZE = 0.75;
/** Light on the whole background. */
const GLOW_OPACITY = 0.28;
const [APPEARANCE, DISAPPEARANCE] = [40, 260];

export function CameraFlashes() {
  const { width, height } = useLayout();
  const [flashes] = useState(() => FLASHES.map(() => new Animated.Value(0)));
  useEffect(() => {
    const animation = Animated.parallel(flashes.map((opacity, index) => Animated.sequence([
      Animated.delay(1000 * FLASHES[index][0]),
      Animated.timing(opacity, { toValue: 1, duration: APPEARANCE, useNativeDriver: true }),
      Animated.timing(opacity, {
        toValue: 0, duration: DISAPPEARANCE, easing: Easing.out(Easing.quad), useNativeDriver: true,
      }),
    ])));
    animation.start();
    return () => animation.stop();
  }, [flashes]);

  const size = SIZE * width;
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill} testID="camera_flashes">
      {flashes.map((opacity, index) => {
        const [, x, y] = FLASHES[index];
        return (
          <Animated.View key={index} style={[StyleSheet.absoluteFill, { opacity }]}>
            <View
              style={[
                StyleSheet.absoluteFill, { backgroundColor: COLORS.white, opacity: GLOW_OPACITY }]}
            />
            <View
              style={{ position: 'absolute', left: x * width - size / 2, top: y * height - size / 2 }}>
              <Svg width={size} height={size} viewBox="0 0 100 100">
                <Defs>
                  <RadialGradient id="flash" cx="50%" cy="50%" r="50%">
                    <Stop offset="0" stopColor={COLORS.white} stopOpacity={1} />
                    <Stop offset="0.18" stopColor={COLORS.white} stopOpacity={0.95} />
                    <Stop offset="0.45" stopColor={COLORS.white} stopOpacity={0.3} />
                    <Stop offset="1" stopColor={COLORS.white} stopOpacity={0} />
                  </RadialGradient>
                </Defs>
                <Circle cx="50" cy="50" r="50" fill="url(#flash)" />
              </Svg>
            </View>
          </Animated.View>
        );
      })}
    </View>
  );
}
