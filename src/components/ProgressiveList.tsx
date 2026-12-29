/** Long lists whose elements are created one after the other, to display the screen faster. */
import React, { Fragment, ReactNode, useEffect, useState } from 'react';

/** Elements created before the screen is displayed. */
const FIRST_ELEMENTS = 4;

type Props<T> = {
  items: T[];
  getKey: (item: T) => string;
  children: (item: T, index: number) => ReactNode;
};

export function ProgressiveList<T>({ items, getKey, children }: Props<T>) {
  const [number, setNumber] = useState(FIRST_ELEMENTS);
  const isComplete = number >= items.length;
  useEffect(() => {
    if (isComplete) {
      return undefined;
    }
    const request = requestAnimationFrame(() => setNumber(number + 1));
    return () => cancelAnimationFrame(request);
  }, [number, isComplete]);
  return items.slice(0, number).map(
    (item, index) => <Fragment key={getKey(item)}>{children(item, index)}</Fragment>);
}
