/** Movements of the whole screen when a character is surprised or angry. */
import { useRef, useState } from 'react';
import { Animated, Easing } from 'react-native';

import type { DialogFrame } from '../../i18n/text';

type ShakeType = NonNullable<DialogFrame['shake']>;

/** Distance, number of movements and speed in pixels per second. */
const SHAKES: Record<Exclude<ShakeType, 'flash'>, [number, number, number]> = {
  strong: [20, 5, 200], medium: [15, 4, 150], weak: [10, 2, 100], weak_no_sound: [10, 2, 100],
};
const BLINK_DURATION = 100;
const NUMBER_FLASHES = 3;

export function useShake() {
  const [position] = useState(() => new Animated.ValueXY());
  const [opacity] = useState(() => new Animated.Value(1));
  /** The user cannot continue during the animation. */
  const isShaking = useRef(false);

  const blink = () => [0, 1].map(toValue => Animated.timing(opacity, {
    toValue, duration: BLINK_DURATION / 2, useNativeDriver: true }));

  const shake = (type: ShakeType) => {
    isShaking.current = true;
    const steps: Animated.CompositeAnimation[] = [];
    if (type === 'flash') {
      for (let index = 0; index < NUMBER_FLASHES; index++) {
        steps.push(...blink(), Animated.delay(BLINK_DURATION));
      }
    } else {
      const [distance, number, speed] = SHAKES[type];
      for (let index = 0; index < number; index++) {
        // The screen goes back to its position at the end
        const isLast = index === number - 1;
        const angle = 2 * Math.PI * Math.random();
        steps.push(Animated.timing(position, {
          toValue: isLast ? { x: 0, y: 0 }
            : { x: distance * Math.cos(angle), y: distance * Math.sin(angle) },
          duration: 1000 * distance / speed, easing: Easing.inOut(Easing.back(1.7)),
          useNativeDriver: true,
        }));
        if (type === 'strong') {
          steps.push(...blink());
        }
      }
    }
    Animated.sequence(steps).start(() => { isShaking.current = false; });
  };

  return {
    shake, isShaking, style: { opacity, transform: position.getTranslateTransform() },
  };
}
