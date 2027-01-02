/** Back button of the phone. */
import { useEffect } from 'react';
import { BackHandler } from 'react-native';

import { OVERLAYS } from './overlays';
import { ROUTER } from './router';

let screenBack: (() => void) | undefined;

/** Choose what the current screen does when the user goes back, nothing by default. */
export function useScreenBack(onBack?: () => void): void {
  useEffect(() => {
    screenBack = onBack;
    return () => {
      if (screenBack === onBack) {
        screenBack = undefined;
      }
    };
  }, [onBack]);
}

function pressBack(): boolean {
  const { top } = OVERLAYS;
  if (top !== undefined) {
    top.onBack?.(top);
    return true;
  }
  // The application is closed from the title screen
  if (ROUTER.current.id === 'home') {
    return false;
  }
  screenBack?.();
  return true;
}

export function useBackButton(): void {
  useEffect(() => {
    const subscription = BackHandler.addEventListener('hardwareBackPress', pressBack);
    return () => subscription.remove();
  }, []);
}
