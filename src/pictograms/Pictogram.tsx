/** Animated pictogram of a sport. */
import React, { memo, useEffect, useState } from 'react';
import Svg, { Path } from 'react-native-svg';

import { COLORS, RADIUS, useUnit } from '../theme';
import type { Color, Point, Shape } from './drawing';
import { drawPictogram } from './index';

const FRAMES_PER_SECOND = 30;
const DISPLAYED_COLORS: Record<Color, string> = {
  white: COLORS.white,
  grey: 'rgb(140, 163, 186)',
  gold: COLORS.gold,
  blue: COLORS.lightBlue,
  background: COLORS.darkBlue,
};

const writePoint = ([x, y]: Point) => `${x.toFixed(2)} ${y.toFixed(2)}`;

function getPath(shape: Shape): string {
  if (shape.kind === 'disc') {
    const { center: [x, y], radius } = shape;
    const arc = `A${radius.toFixed(2)} ${radius.toFixed(2)} 0 1 1`;
    return `M${writePoint([x - radius, y])} ${arc} ${writePoint([x + radius, y])} ${arc} ` +
      `${writePoint([x - radius, y])}Z`;
  }
  return `M${shape.points.map(writePoint).join('L')}${shape.kind === 'polygon' ? 'Z' : ''}`;
}

type Group = { path: string; color: string; width: number };

/** Paths of the drawing, the successive shapes with the same style being grouped. */
function getGroups(shapes: Shape[]): Group[] {
  const groups: Group[] = [];
  for (const shape of shapes) {
    const color = DISPLAYED_COLORS[shape.color];
    const width = shape.kind === 'line' ? shape.width : 0;
    const last = groups[groups.length - 1];
    if (last !== undefined && last.color === color && last.width === width && width > 0) {
      last.path += getPath(shape);
    } else {
      groups.push({ path: getPath(shape), color, width });
    }
  }
  return groups;
}

type Props = {
  sportId: string;
  width: number;
  height?: number;
  isAnimated?: boolean;
};

export const Pictogram = memo(({ sportId, width, height = width, isAnimated = true }: Props) => {
  const unit = useUnit();
  const [time, setTime] = useState(0);
  useEffect(() => {
    setTime(0);
    if (!isAnimated) {
      return undefined;
    }
    const start = Date.now();
    const timer = setInterval(
      () => setTime((Date.now() - start) / 1000), 1000 / FRAMES_PER_SECOND);
    return () => clearInterval(timer);
  }, [sportId, isAnimated]);

  const { shapes } = drawPictogram(sportId, time);
  return (
    <Svg
      width={width} height={height} viewBox="0 0 100 100"
      style={{
        backgroundColor: COLORS.darkBlue, borderRadius: RADIUS.card * unit, overflow: 'hidden',
      }}>
      {getGroups(shapes).map(({ path, color, width: strokeWidth }, index) => (
        <Path
          key={index} d={path} fill={strokeWidth > 0 ? 'none' : color}
          stroke={strokeWidth > 0 ? color : 'none'} strokeWidth={strokeWidth}
          strokeLinecap="round" strokeLinejoin="round"
        />
      ))}
    </Svg>
  );
});
