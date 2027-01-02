/** Choices of the user which are kept when they leave a screen and come back. */
import { useState } from 'react';

const memory = new Map<string, unknown>();

/** Same as `useState`, but the value is still known during the next visits of the screen. */
export function useRememberedState<T>(key: string, defaultValue: T): [T, (value: T) => void] {
  const [value, setValue] = useState<T>(
    () => memory.has(key) ? memory.get(key) as T : defaultValue);
  return [value, newValue => {
    memory.set(key, newValue);
    setValue(newValue);
  }];
}

/** Ids of the cards which have been folded or unfolded by the user. */
export function useToggledIds(key: string): [(id: string) => boolean, (id: string) => void] {
  const [ids, setIds] = useRememberedState<string[]>(key, []);
  return [
    id => ids.includes(id),
    id => setIds(ids.includes(id) ? ids.filter(other => other !== id) : [...ids, id]),
  ];
}
