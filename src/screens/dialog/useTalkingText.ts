/** Text displayed letter by letter, while the character is talking. */
import { useEffect, useState } from 'react';

import { getLetterTimes } from '../../audio/speech';
import { startTalking, stopTalking } from '../../audio/voices';
import { DialogFrame, TEXT } from '../../i18n/text';
import { getLetterDelay } from './frames';

/** Returns the number of letters displayed, and a function to display all of them. */
export function useTalkingText(frame: DialogFrame): [number, () => void] {
  const text = frame.text ?? '';
  // The letters of the previous line must not be counted during the first display of a new one
  const [progress, setProgress] = useState({ frame, number: 0 });
  const number = progress.frame === frame ? progress.number : 0;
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
    let request = requestAnimationFrame(function update() {
      const time = (Date.now() - start) / 1000;
      while (current < times.length && times[current] <= time) {
        current += 1;
      }
      setProgress(previous => (previous.frame === frame && previous.number >= current
        ? previous : { frame, number: current }));
      if (current < times.length) {
        request = requestAnimationFrame(update);
      }
    });
    return () => {
      cancelAnimationFrame(request);
      stopTalking();
    };
  }, [frame, text]);
  return [number, () => {
    stopTalking();
    setProgress({ frame, number: text.length });
  }];
}
