/** Transitions between the places of the dialogs. */
import React from 'react';
import { act, create, ReactTestRenderer } from 'react-test-renderer';

import { getContent } from '../src/i18n/text';
import { LayoutProvider } from '../src/theme';
import { getNewPlace } from '../src/screens/dialog/places';
import { usePlaceTransition } from '../src/screens/dialog/usePlaceTransition';

/** Number of the lines after a transition, with the name which is displayed. */
function getTransitions(id: string) {
  const backgrounds = getContent('french').dialogs[id].map(({ background }) => background);
  return backgrounds.map((background, index) => [
    index, index === 0 ? undefined : getNewPlace(backgrounds.slice(0, index), background),
  ]).filter(([, place]) => place !== undefined);
}

test('the name of a place is displayed the first time only', () => {
  expect(getTransitions('olympe_first_donation')).toEqual([[3, 'Sports complex']]);
  expect(getTransitions('diana_first_massage')).toEqual([[9, 'Presidential corridor'], [11, null]]);
});

test('the close-ups and the changes of light are immediate', () => {
  expect(getTransitions('olympe_stygia')).toEqual([]);
  expect(getTransitions('theresa_blackout')).toEqual([]);
  expect(getTransitions('diana_birthday')).toEqual([[5, 'Canteen']]);
  expect(getTransitions('introduction'))
    .toEqual([[15, "Olympe's office"], [22, 'Presidential corridor'], [33, null]]);
});

describe('display of a new place', () => {
  let transition: ReturnType<typeof usePlaceTransition>;
  let renderer: ReactTestRenderer;
  const Screen = () => {
    transition = usePlaceTransition();
    return transition.screen;
  };
  beforeEach(async () => {
    jest.useFakeTimers();
    await act(async () => { renderer = create(<LayoutProvider><Screen /></LayoutProvider>); });
  });
  afterEach(async () => {
    await act(async () => renderer.unmount());
    jest.useRealTimers();
  });

  test('it waits for the black screen', async () => {
    const show = jest.fn();
    await act(async () => transition.start('Cantine', show));
    await act(async () => { jest.advanceTimersByTime(400); });
    expect(show).not.toHaveBeenCalled();
    await act(async () => { jest.advanceTimersByTime(1500); });
    expect(show).toHaveBeenCalledTimes(1);
    expect(transition.finish()).toBe(false);
  });

  test('the user can skip it', async () => {
    const show = jest.fn();
    await act(async () => transition.start('Cantine', show));
    await act(async () => { expect(transition.finish()).toBe(true); });
    await act(async () => { jest.advanceTimersByTime(3000); });
    expect(show).toHaveBeenCalledTimes(1);
  });
});
