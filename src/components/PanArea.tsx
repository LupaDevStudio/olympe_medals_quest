/**
 * Area which can be moved in all the directions with a single gesture.
 *
 * On Android, a `ScrollView` is either vertical or horizontal, even when one is inside another.
 */
import React, { forwardRef, ReactNode, useEffect, useImperativeHandle, useRef, useState } from 'react';
import { PanResponder, View } from 'react-native';

import { clamp } from '../engine/math';

export type Point = { x: number; y: number };
export type PanAreaHandle = { moveTo: (position: Point) => void };

/** Distance from which a touch is a movement, in pixels: a shorter one presses the buttons. */
const MIN_DISTANCE = 6;
/** Part of the speed kept after each millisecond, once the finger is released. */
const DECELERATION = 0.9975;
/** Speed under which the movement ends, in pixels per millisecond. */
const MIN_SPEED = 0.03;
/** Time without moving after which the finger does not throw the content, in milliseconds. */
const MAX_PAUSE = 60;
/** The content does not jump if a frame is very late, in milliseconds. */
const MAX_FRAME = 50;

type Props = {
  width: number;
  height: number;
  contentWidth: number;
  contentHeight: number;
  firstPosition: Point;
  /** Called with the new position of the top left corner of the visible part. */
  onMove?: (position: Point) => void;
  /** It should always be the same element, not to be displayed again after each movement. */
  children: ReactNode;
};

export const PanArea = forwardRef<PanAreaHandle, Props>(({
  width, height, contentWidth, contentHeight, firstPosition, onMove, children,
}, ref) => {
  const [position, setPosition] = useState(firstPosition);
  const settings = useRef({ maxX: 0, maxY: 0, onMove });
  useEffect(() => {
    settings.current = {
      maxX: Math.max(contentWidth - width, 0), maxY: Math.max(contentHeight - height, 0), onMove };
  });

  const [motion] = useState(() => {
    let current = firstPosition;
    let begin = firstPosition;
    let lastMove = 0;
    let request: number | null = null;

    const moveTo = ({ x, y }: Point) => {
      const { maxX, maxY, onMove: callback } = settings.current;
      current = { x: clamp(x, 0, maxX), y: clamp(y, 0, maxY) };
      setPosition(current);
      callback?.(current);
    };
    const stop = () => {
      if (request !== null) {
        cancelAnimationFrame(request);
        request = null;
      }
    };
    /** Go on moving with a decreasing speed. */
    const throwContent = (vx: number, vy: number) => {
      let previous = Date.now();
      let [speedX, speedY] = [vx, vy];
      const update = () => {
        const now = Date.now();
        const duration = Math.min(now - previous, MAX_FRAME);
        previous = now;
        moveTo({ x: current.x - speedX * duration, y: current.y - speedY * duration });
        const ratio = DECELERATION ** duration;
        [speedX, speedY] = [speedX * ratio, speedY * ratio];
        request = Math.hypot(speedX, speedY) < MIN_SPEED ? null : requestAnimationFrame(update);
      };
      request = requestAnimationFrame(update);
    };
    const finish = (vx: number, vy: number) => {
      if (Date.now() - lastMove < MAX_PAUSE) {
        throwContent(vx, vy);
      }
    };
    const { panHandlers } = PanResponder.create({
      // A touch stops the movement without pressing any button
      onStartShouldSetPanResponderCapture: () => request !== null,
      onMoveShouldSetPanResponderCapture: (_, { dx, dy }) => Math.hypot(dx, dy) > MIN_DISTANCE,
      onPanResponderGrant: () => {
        stop();
        begin = current;
        lastMove = 0;
      },
      onPanResponderMove: (_, { dx, dy }) => {
        lastMove = Date.now();
        moveTo({ x: begin.x - dx, y: begin.y - dy });
      },
      onPanResponderRelease: (_, { vx, vy }) => finish(vx, vy),
      onPanResponderTerminate: (_, { vx, vy }) => finish(vx, vy),
      onPanResponderTerminationRequest: () => false,
    });
    return {
      panHandlers, stop,
      moveTo: (point: Point) => {
        stop();
        moveTo(point);
      },
    };
  });
  useImperativeHandle(ref, () => ({ moveTo: motion.moveTo }));
  useEffect(() => motion.stop, [motion]);

  return (
    <View {...motion.panHandlers} style={{ width, height, overflow: 'hidden' }}>
      <View
        collapsable={false}
        style={{
          width: contentWidth, height: contentHeight,
          transform: [{ translateX: -position.x }, { translateY: -position.y }],
        }}>
        {children}
      </View>
    </View>
  );
});
