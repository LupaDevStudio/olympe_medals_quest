/** Size of the screen, and unit used by all the elements of the interface. */
import React, { createContext, ReactNode, useContext, useMemo } from 'react';
import { PixelRatio } from 'react-native';
import { useSafeAreaFrame, useSafeAreaInsets } from 'react-native-safe-area-context';

/** Width of the screen, in units, on the phones. */
const PHONE_WIDTH = 362;
const HEIGHT_REFERENCE = 600;

export type Layout = {
  /** Space without the system bars and the notch. */
  width: number;
  height: number;
  /** Size of one unit. */
  unit: number;
  insets: { top: number; bottom: number; left: number; right: number };
};

const LayoutContext = createContext<Layout>({
  width: PHONE_WIDTH, height: 2 * PHONE_WIDTH, unit: 1,
  insets: { top: 0, bottom: 0, left: 0, right: 0 },
});

function computeUnit(width: number, height: number): number {
  const density = PixelRatio.get();
  const ratio = height * density / HEIGHT_REFERENCE + (width / height - 1) * 0.5;
  // On the long screens, the width is the limit
  return Math.min(ratio, width * density / PHONE_WIDTH) / density;
}

export function LayoutProvider({ children }: { children: ReactNode }) {
  const window = useSafeAreaFrame();
  const { top, bottom, left, right } = useSafeAreaInsets();
  const layout = useMemo(() => {
    const width = window.width - left - right;
    const height = window.height - top - bottom;
    return {
      width, height, unit: computeUnit(width, height), insets: { top, bottom, left, right },
    };
  }, [window.width, window.height, top, bottom, left, right]);
  return <LayoutContext.Provider value={layout}>{children}</LayoutContext.Provider>;
}

export const useLayout = () => useContext(LayoutContext);
/** Size of the whole application, including the space below the system bars. */
export function useFullSize(): { width: number; height: number } {
  const { width, height, insets } = useLayout();
  return {
    width: width + insets.left + insets.right, height: height + insets.top + insets.bottom,
  };
}
export const useUnit = () => useLayout().unit;
