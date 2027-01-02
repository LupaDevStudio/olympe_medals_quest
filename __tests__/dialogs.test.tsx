/** Display of the lines of a dialog, one after the other. */
import React from 'react';
import { Animated } from 'react-native';
import { act, create, ReactTestRenderer } from 'react-test-renderer';

import type { DialogFrame } from '../src/i18n/text';
import { LayoutProvider } from '../src/theme';
import { DialogPanel } from '../src/screens/dialog/DialogPanel';
import { Letters, useNumberLetters, useTalkingText } from '../src/screens/dialog/useTalkingText';

const FRAMES: DialogFrame[] = [
  { character: 'olympe', expression: 'happy', text: 'A first line, quite long.', background: 'office' },
  { character: 'simon', expression: 'neutral', text: 'Second line.', background: 'office', enters: true },
];
let renderer: ReactTestRenderer;
beforeEach(() => jest.useFakeTimers());
afterEach(async () => {
  await act(async () => renderer.unmount());
  jest.useRealTimers();
});

test('a new line begins without any letter, even just after a line displayed at once', async () => {
  /** Line and number of letters of each display. */
  const displays: [string, number][] = [];
  let displayAll = () => {};
  function Line({ frame }: { frame: DialogFrame }) {
    const { letters, displayAll: finish } = useTalkingText(frame);
    const number = useNumberLetters(letters, frame);
    displayAll = finish;
    displays.push([frame.text!, number]);
    return null;
  }
  await act(async () => { renderer = create(<Line frame={FRAMES[0]} />); });
  await act(async () => displayAll());
  expect(displays.at(-1)).toEqual([FRAMES[0].text, FRAMES[0].text!.length]);

  await act(async () => { renderer.update(<Line frame={FRAMES[1]} />); });
  expect(displays.find(([text]) => text === FRAMES[1].text)).toEqual([FRAMES[1].text, 0]);
  await act(async () => { jest.advanceTimersByTime(5000); });
  expect(displays.at(-1)).toEqual([FRAMES[1].text, FRAMES[1].text!.length]);
});

test('a character who enters is hidden from the first display', async () => {
  const opacities: number[] = [];
  const getPanel = (frame: DialogFrame) => (
    <LayoutProvider><DialogPanel frame={frame} letters={new Letters()} isFinished={false} hint="" /></LayoutProvider>
  );
  const animate = jest.spyOn(Animated, 'timing').mockImplementation(value => {
    // Value during the first display, before the beginning of the animation
    opacities.push((value as any).__getValue());
    return { start: () => {}, stop: () => {}, reset: () => {} } as any;
  });
  await act(async () => { renderer = create(getPanel(FRAMES[0])); });
  const setValue = jest.spyOn(Animated.Value.prototype, 'setValue');
  await act(async () => { renderer.update(getPanel(FRAMES[1])); });
  expect(opacities).toEqual([0]);
  expect(setValue).not.toHaveBeenCalled();
  [animate, setValue].forEach(mock => mock.mockRestore());
});

test('only the text is drawn again while a character is talking', async () => {
  let number = 0;
  function Line() {
    useTalkingText(FRAMES[0]);
    number += 1;
    return null;
  }
  await act(async () => { renderer = create(<Line />); });
  number = 0;
  await act(async () => { jest.advanceTimersByTime(300); });
  expect(number).toBe(0);
  // Once at the end, to display the arrow
  await act(async () => { jest.advanceTimersByTime(5000); });
  expect(number).toBe(1);
});
