/**
 * Images of the portraits.
 *
 * A drawing is made of many shapes, which are slow to display in the long lists. Each portrait is
 * thus converted into an image, one after the other so that the screens stay smooth.
 */
import { useSyncExternalStore } from 'react';

import type { Gender, Mood } from '../engine/types';
import { Appearance, getAgeStage } from './features';

export type PortraitRequest = {
  key: string;
  id: string;
  gender: Gender;
  age: number;
  mood: Mood;
  /** Face chosen by the user. */
  appearance?: Appearance | null;
};

/** Time without any conversion while a list is moving, then once it stops, in milliseconds. */
export const PAUSE_MOVING = 3000;
export const PAUSE_STOPPED = 300;

export const getPortraitKey = (id: string, age: number, mood: Mood) =>
  `${id}_${getAgeStage(age)}_${mood}`;

class PortraitImages {
  private images = new Map<string, string>();
  private queue: PortraitRequest[] = [];
  private listeners = new Set<() => void>();
  private endPause = 0;

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };
  getNext = (): PortraitRequest | null => this.queue[0] ?? null;
  get = (key: string): string | undefined => this.images.get(key);

  /** Convert a portrait later, after the ones which are already waiting. */
  request(requests: PortraitRequest[]): void {
    const isEmpty = this.queue.length === 0;
    for (const request of requests) {
      if (!this.images.has(request.key) && !this.queue.some(({ key }) => key === request.key)) {
        this.queue.push(request);
      }
    }
    if (isEmpty && this.queue.length > 0) {
      this.notify();
    }
  }

  /** Save the image of the first portrait of the queue, or give up if there is not any image. */
  finish(key: string, image: string | null): void {
    if (this.queue[0]?.key !== key) {
      return;
    }
    this.queue.shift();
    if (image !== null) {
      this.images.set(key, image);
    }
    this.notify();
  }

  /** The lists being scrolled and the animations must be smooth, the duration is in milliseconds. */
  pause(duration: number): void {
    this.endPause = Date.now() + duration;
  }
  getPause = (): number => Math.max(this.endPause - Date.now(), 0);

  private notify(): void {
    this.listeners.forEach(listener => listener());
  }
}

export const PORTRAITS = new PortraitImages();

/** Image of a portrait, `undefined` as long as it does not exist. */
export const usePortraitImage = (key: string) =>
  useSyncExternalStore(PORTRAITS.subscribe, () => PORTRAITS.get(key));

export const useNextPortrait = () => useSyncExternalStore(PORTRAITS.subscribe, PORTRAITS.getNext);
