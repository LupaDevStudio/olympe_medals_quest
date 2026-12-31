/** Text displayed letter by letter, while the character is talking. */
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react';

import { getLetterTimes } from '../../audio/speech';
import { startTalking, stopTalking } from '../../audio/voices';
import { DialogFrame, TEXT } from '../../i18n/text';
import { getLetterDelay } from './frames';

/** Enough to read the letters one by one, even if the screen is faster. */
const UPDATES_PER_SECOND = 30;

/** Number of letters displayed, only known by the text so that nothing else is drawn again. */
export class Letters {
  private frame: DialogFrame | null = null;
  private number = 0;
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };

  /** The letters of the previous line are not counted during the first display of a new one. */
  getNumber = (frame: DialogFrame): number => this.frame === frame ? this.number : 0;

  show(frame: DialogFrame, number: number): void {
    if (this.frame !== frame || this.number < number) {
      this.frame = frame;
      this.number = number;
      this.listeners.forEach(listener => listener());
    }
  }
}

export const useNumberLetters = (letters: Letters, frame: DialogFrame): number =>
  useSyncExternalStore(letters.subscribe, () => letters.getNumber(frame));

type TalkingText = {
  letters: Letters;
  isFinished: boolean;
  /** Display all the letters at once. */
  displayAll: () => void;
};

export function useTalkingText(frame: DialogFrame): TalkingText {
  const text = frame.text ?? '';
  const [letters] = useState(() => new Letters());
  const isFinished = useSyncExternalStore(
    letters.subscribe, () => letters.getNumber(frame) >= text.length);
  useEffect(() => {
    if (text === '') {
      return undefined;
    }
    const delay = getLetterDelay(frame);
    const times = getLetterTimes(text, delay);
    const { voice } = TEXT.characters[frame.character ?? ''];
    startTalking(text, voice, frame.expression ?? 'neutral', delay);
    const start = Date.now();
    let current = 0;
    const timer = setInterval(() => {
      const time = (Date.now() - start) / 1000;
      while (current < times.length && times[current] <= time) {
        current += 1;
      }
      letters.show(frame, current);
      if (letters.getNumber(frame) >= times.length) {
        clearInterval(timer);
      }
    }, 1000 / UPDATES_PER_SECOND);
    return () => {
      clearInterval(timer);
      stopTalking();
    };
  }, [letters, frame, text]);
  const displayAll = useCallback(() => {
    stopTalking();
    letters.show(frame, text.length);
  }, [letters, frame, text]);
  return { letters, isFinished, displayAll };
}
