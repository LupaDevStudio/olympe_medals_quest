/** Scroll of the small lists, during which the long ones wait. */
import React from 'react';
import { Text } from 'react-native';
import { act, create } from 'react-test-renderer';

import { MOVING_LIST_PROPS } from '../src/components/movingList';
import { ProgressiveList } from '../src/components/ProgressiveList';
import { PORTRAITS } from '../src/portraits/images';

beforeEach(() => jest.useFakeTimers());
afterEach(() => jest.useRealTimers());

test('a long list is only completed once the small one does not move anymore', async () => {
  const items = Array.from({ length: 12 }, (_, index) => String(index));
  let renderer: any;
  const wait = async (duration: number) => {
    for (let time = 0; time < duration; time += 20) {
      await act(async () => { jest.advanceTimersByTime(20); });
    }
  };
  const count = () => renderer.root.findAllByType(Text).length;
  await act(async () => {
    renderer = create(
      <ProgressiveList items={items} getKey={item => item}>
        {item => <Text>{item}</Text>}
      </ProgressiveList>);
  });
  await wait(40);
  MOVING_LIST_PROPS.onScrollBeginDrag();
  await wait(20);
  const number = count();
  expect(number).toBeLessThan(items.length);
  await wait(1000);
  expect(count()).toBe(number);
  expect(PORTRAITS.getPause()).toBeGreaterThan(0);

  MOVING_LIST_PROPS.onScrollEndDrag();
  await wait(1000);
  expect(count()).toBe(items.length);
  expect(PORTRAITS.getPause()).toBe(0);
  await act(async () => renderer.unmount());
});
