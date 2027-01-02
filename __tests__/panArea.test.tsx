/** Area moved in all the directions. */
import React, { createRef } from 'react';
import { act, create, ReactTestRenderer } from 'react-test-renderer';

import { PanArea, PanAreaHandle } from '../src/components/PanArea';

type Touch = { x: number; y: number };

/** Event of a single finger, as given by React Native. */
function createEvent({ x, y }: Touch, previous: Touch, time: number) {
  const touch = {
    touchActive: true, startPageX: 0, startPageY: 0, startTimeStamp: 0,
    currentPageX: x, currentPageY: y, currentTimeStamp: time,
    previousPageX: previous.x, previousPageY: previous.y, previousTimeStamp: time - 16,
  };
  return {
    nativeEvent: { touches: [touch], timestamp: time }, persist() {},
    touchHistory: {
      touchBank: [touch], numberActiveTouches: 1, indexOfSingleActiveTouch: 0,
      mostRecentTimeStamp: time,
    },
  };
}

test('a single movement can be horizontal and vertical, without going beyond the content', async () => {
  const area = createRef<PanAreaHandle>();
  const onMove = jest.fn();
  let renderer: ReactTestRenderer;
  let numberDisplays = 0;
  const Content = () => {
    numberDisplays += 1;
    return null;
  };
  const content = <Content />;
  await act(async () => {
    renderer = create(
      <PanArea
        ref={area} width={100} height={100} contentWidth={1000} contentHeight={300}
        firstPosition={{ x: 500, y: 100 }} onMove={onMove}>
        {content}
      </PanArea>);
  });
  const { props } = renderer!.root.find(({ type, props: { onResponderMove } }) =>
    (type as unknown) === 'View' && onResponderMove !== undefined);
  const start = { x: 0, y: 0 };
  await act(async () => {
    props.onStartShouldSetResponderCapture(createEvent(start, start, 1));
    // The buttons can be pressed by a finger which hardly moves
    expect(props.onMoveShouldSetResponderCapture(createEvent({ x: 2, y: 2 }, start, 17))).toBe(false);
    expect(props.onMoveShouldSetResponderCapture(createEvent({ x: 12, y: 12 }, start, 33))).toBe(true);
    props.onResponderGrant(createEvent({ x: 12, y: 12 }, { x: 12, y: 12 }, 33));
    props.onResponderMove(createEvent({ x: 42, y: 32 }, { x: 12, y: 12 }, 49));
  });
  expect(onMove).toHaveBeenLastCalledWith({ x: 470, y: 80 });
  await act(async () => area.current!.moveTo({ x: 5000, y: -50 }));
  expect(onMove).toHaveBeenLastCalledWith({ x: 900, y: 0 });
  // Only the position changes
  expect(numberDisplays).toBe(1);
  await act(async () => renderer.unmount());
});
