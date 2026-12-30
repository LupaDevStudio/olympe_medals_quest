/** Animation of the results of a competition. */
import React from 'react';
import { act, create, ReactTestRenderer } from 'react-test-renderer';

import {
  CompetitionAnimation, getHeight, getTrajectory, MEDAL_EASING,
} from '../src/animations/CompetitionAnimation';
import type { Overlay } from '../src/app/overlays';
import * as effects from '../src/audio/effects';
import { SPORTS_IDS } from '../src/engine/data';
import { generateAthlete } from '../src/engine/generation';
import { LayoutProvider } from '../src/theme';
import { createGame } from './helpers/interface';

test.each([0.35, 0.6, 1])('a bar goes up until %f without going down', finalHeight => {
  for (let index = 0; index < 6; index++) {
    const trajectory = getTrajectory(finalHeight, index);
    trajectory.slice(1).forEach((height, part) =>
      expect(height).toBeGreaterThanOrEqual(trajectory[part]));
    expect(getHeight(trajectory, -1)).toBe(0);
    expect(getHeight(trajectory, 0.004)).toBeGreaterThan(0);
    expect(getHeight(trajectory, 1)).toBe(finalHeight);
  }
});

describe('animation', () => {
  const POINTS = [531, 518, 842, 525, 490, 589];
  const POSITIONS = [3, 5, 1, 4, 6, 2];
  let renderer: ReactTestRenderer;
  const onFinish = jest.fn();
  const playEffect = jest.spyOn(effects, 'playEffect').mockImplementation(() => {});
  const getTexts = () => JSON.stringify(renderer.toJSON());
  const wait = async (seconds: number) => {
    for (let time = 0; time < seconds; time += 0.1) {
      await act(async () => { jest.advanceTimersByTime(100); });
    }
  };

  beforeEach(async () => {
    jest.useFakeTimers();
    [playEffect, onFinish].forEach(mock => mock.mockClear());
    const game = createGame();
    const competitors = POINTS.map((points, index) => ({
      athlete: generateAthlete(game), points, position: POSITIONS[index] }));
    await act(async () => {
      renderer = create(
        <LayoutProvider>
            <CompetitionAnimation
              overlay={{} as Overlay} title="World" subtitle="Sport" sportId={SPORTS_IDS[0]}
              competitors={competitors} athleteId={competitors[2].athlete.id} hasFlags
              resultText="Victory" isPodium canSkip={false} onFinish={onFinish}
            />
        </LayoutProvider>);
    });
  });
  afterEach(async () => {
    await act(async () => renderer.unmount());
    jest.useRealTimers();
  });

  const press = () => act(async () => {
    renderer.root.findAll(({ props }) => props.onPress !== undefined)[0].props.onPress();
  });

  test('the points, the medals and the result come one after the other', async () => {
    await wait(3);
    expect(getTexts()).not.toContain('"842"');
    await wait(4);
    POINTS.forEach(points => expect(getTexts()).toContain(`"${points}"`));
    expect(playEffect).toHaveBeenLastCalledWith('score');
    await wait(3);
    const sounds = playEffect.mock.calls.map(([id]) => id).filter(id => id !== 'click');
    expect(sounds).toEqual(['score', 'medal_bronze', 'medal_silver', 'medal_gold', 'victory']);
    expect(getTexts()).toContain('Victory');
    await press();
    expect(onFinish).toHaveBeenCalledWith(false);
  });

  test('the first touch displays the final state', async () => {
    await wait(2);
    await press();
    POINTS.forEach(points => expect(getTexts()).toContain(`"${points}"`));
    expect(getTexts()).toContain('Victory');
    expect(playEffect).toHaveBeenLastCalledWith('victory');
    expect(onFinish).not.toHaveBeenCalled();
  });
});

test('a medal falls directly on its bar, then rebounds', () => {
  const heights = Array.from({ length: 101 }, (_, index) => 1 - MEDAL_EASING(index / 100));
  const impact = heights.findIndex(height => height < 0.02);
  expect(impact).toBeGreaterThan(0);
  expect(impact).toBeLessThan(50);
  // It never goes up before the impact, and it stays near the bar after it
  heights.slice(1, impact + 1).forEach(
    (height, index) => expect(height).toBeLessThan(heights[index]));
  const rebounds = heights.slice(impact);
  expect(Math.max(...rebounds)).toBeGreaterThan(0.1);
  expect(Math.max(...rebounds)).toBeLessThan(0.3);
  expect(heights[100]).toBeCloseTo(0);
});
