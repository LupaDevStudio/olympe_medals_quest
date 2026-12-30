/** Popups and animations displayed above the current screen, the last one being the top one. */
import { ReactNode, useSyncExternalStore } from 'react';

type OverlayOptions = {
  render: (overlay: Overlay) => ReactNode;
  /** Called by the back button of the phone. */
  onBack?: (overlay: Overlay) => void;
  /** The animations are in full screen, contrary to the popups. */
  isAnimation?: boolean;
  /** Displayed at once instead of progressively, to never show the screen below. */
  isImmediate?: boolean;
  /** Lists of choices opened inside a screen or inside a popup. */
  isMenu?: boolean;
  /** Name used by the guides. */
  name?: string;
};

export type Overlay = OverlayOptions & {
  key: number;
  /** The second touch on a popup being closed must be ignored. */
  isClosing: boolean;
  /** Returns whether the popup was still open. */
  close: () => boolean;
};

class Overlays {
  list: Overlay[] = [];
  private lastKey = 0;
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };

  private update(list: Overlay[]): void {
    this.list = list;
    this.listeners.forEach(listener => listener());
  }

  open(options: OverlayOptions): Overlay {
    this.lastKey += 1;
    const overlay: Overlay = {
      ...options, key: this.lastKey, isClosing: false, close: () => this.close(overlay),
    };
    this.update([...this.list, overlay]);
    return overlay;
  }

  private close(overlay: Overlay): boolean {
    if (overlay.isClosing) {
      return false;
    }
    overlay.isClosing = true;
    this.update(this.list.filter(other => other !== overlay));
    return true;
  }

  closeAll(): void {
    this.list.forEach(overlay => { overlay.isClosing = true; });
    this.update([]);
  }

  get top(): Overlay | undefined {
    return this.list[this.list.length - 1];
  }
}

export const OVERLAYS = new Overlays();

export const useOverlays = () => useSyncExternalStore(OVERLAYS.subscribe, () => OVERLAYS.list);
