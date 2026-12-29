/** Long lists whose elements are created one after the other, to display the screen faster. */
import React, { Fragment, memo, ReactNode, useEffect, useState } from 'react';
import { View } from 'react-native';

/** Elements created before the screen is displayed. */
const FIRST_ELEMENTS = 4;

type ElementProps<T> = {
  item: T;
  index: number;
  render: (item: T, index: number) => ReactNode;
};

/** The elements already displayed are not created again when a new one is added. */
const ListElement = memo(
  ({ item, index, render }: ElementProps<any>) => <>{render(item, index)}</>);

type Props<T> = {
  items: T[];
  getKey: (item: T) => string;
  /**
   * Whether each element is kept as an image by the graphics card, which is much faster to scroll
   * when it contains many shapes.
   */
  isCached?: boolean;
  children: (item: T, index: number) => ReactNode;
};

export function ProgressiveList<T>({ items, getKey, isCached = false, children }: Props<T>) {
  const [number, setNumber] = useState(FIRST_ELEMENTS);
  const isComplete = number >= items.length;
  useEffect(() => {
    if (isComplete) {
      return undefined;
    }
    const request = requestAnimationFrame(() => setNumber(number + 1));
    return () => cancelAnimationFrame(request);
  }, [number, isComplete]);
  return items.slice(0, number).map((item, index) => {
    const element = <ListElement item={item} index={index} render={children} />;
    return isCached ? (
      <View key={getKey(item)} renderToHardwareTextureAndroid collapsable={false}>
        {element}
      </View>
    ) : <Fragment key={getKey(item)}>{element}</Fragment>;
  });
}
