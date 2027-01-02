/** Long lists whose elements are created one after the other, to display the screen faster. */
import React, { Fragment, memo, ReactNode, useEffect, useState } from 'react';
import { View, ViewStyle } from 'react-native';

import { getMoveTime } from './movingList';

/** Elements created before the screen is displayed. */
const FIRST_ELEMENTS = 4;
/** Time between two checks while another list is moving, in milliseconds. */
const MAX_WAIT = 100;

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
  /** Style of the cached elements, for instance to stick some of them together. */
  getStyle?: (item: T) => ViewStyle | undefined;
  children: (item: T, index: number) => ReactNode;
};

export function ProgressiveList<T>({
  items, getKey, isCached = false, getStyle, children,
}: Props<T>) {
  const [number, setNumber] = useState(FIRST_ELEMENTS);
  const isComplete = number >= items.length;
  useEffect(() => {
    if (isComplete) {
      return undefined;
    }
    let request: number;
    let timer: ReturnType<typeof setTimeout>;
    const add = () => {
      const time = getMoveTime();
      if (time === 0) {
        setNumber(number + 1);
      } else {
        // The user may stop before
        timer = setTimeout(add, Math.min(time, MAX_WAIT));
      }
    };
    request = requestAnimationFrame(add);
    return () => {
      cancelAnimationFrame(request);
      clearTimeout(timer);
    };
  }, [number, isComplete]);
  return items.slice(0, number).map((item, index) => {
    const element = <ListElement item={item} index={index} render={children} />;
    return isCached ? (
      <View
        key={getKey(item)} renderToHardwareTextureAndroid collapsable={false}
        style={getStyle?.(item)}>
        {element}
      </View>
    ) : <Fragment key={getKey(item)}>{element}</Fragment>;
  });
}
