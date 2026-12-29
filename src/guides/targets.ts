/** Parts of the screen which can be highlighted by the guides. */
import { ComponentRef, RefCallback, useCallback } from 'react';
import type { View } from 'react-native';

export type GuideTargetId = string;
export type HostView = ComponentRef<typeof View>;

/** Left, top, right and bottom, in pixels. */
export type Box = [number, number, number, number];

/** View containing the whole application, to which all the positions are compared. */
let root: HostView | null = null;
export const setRootView = (view: HostView | null) => { root = view; };

/**
 * Position of a view in the application.
 *
 * The positions in the window include the bars of the system on some phones only.
 */
export function measureInApp(
  view: HostView, onMeasure: (x: number, y: number, width: number, height: number) => void,
): void {
  const callback = (rootX: number, rootY: number) => view.measureInWindow(
    (x, y, width, height) => onMeasure(x - rootX, y - rootY, width, height));
  if (root === null) {
    callback(0, 0);
  } else {
    root.measureInWindow(callback);
  }
}

const targets = new Map<GuideTargetId, HostView>();
/** Register an element, if it has an id. */
export function useGuideTarget(id?: GuideTargetId): RefCallback<HostView> | undefined {
  const register = useCallback((view: HostView | null) => {
    if (id === undefined || view === null) {
      return undefined;
    }
    targets.set(id, view);
    return () => {
      if (targets.get(id) === view) {
        targets.delete(id);
      }
    };
  }, [id]);
  return id === undefined ? undefined : register;
}

export const hasTarget = (id: GuideTargetId) => targets.has(id);

type ScrollFunction = (view: HostView) => void;
let mainScroll: ScrollFunction | null = null;

/** Choose the list of the current screen which can be scrolled by the guides. */
export function setMainScroll(scroll: ScrollFunction): () => void {
  mainScroll = scroll;
  return () => {
    if (mainScroll === scroll) {
      mainScroll = null;
    }
  };
}

/** Make an element of the main list visible. */
export function scrollToTarget(id: GuideTargetId): void {
  const view = targets.get(id);
  if (view !== undefined) {
    mainScroll?.(view);
  }
}

/** First target whose id begins with a prefix, in the order of the ids. */
export const findTarget = (prefix: string): GuideTargetId | undefined =>
  [...targets.keys()].filter(id => id.startsWith(prefix)).sort()[0];

export function measureTarget(id: GuideTargetId): Promise<Box | null> {
  return new Promise(resolve => {
    const view = targets.get(id);
    if (view === undefined) {
      resolve(null);
      return;
    }
    measureInApp(view, (x, y, width, height) =>
      resolve(width > 0 && height > 0 ? [x, y, x + width, y + height] : null));
  });
}
