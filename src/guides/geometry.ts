/** Position of the elements of the guides, all the values being in pixels. */
import type { Box } from './targets';

/** Rectangles covering the window, except the holes. */
export function getDarkBoxes(holes: Box[], width: number, height: number): Box[] {
  const limits = [...new Set([0, height, ...holes.flatMap(([, top, , bottom]) => [top, bottom])])]
    .sort((first, second) => first - second);
  const boxes: Box[] = [];
  limits.slice(1).forEach((bottom, index) => {
    const top = limits[index];
    let x = 0;
    const rowHoles = holes.filter(hole => hole[1] <= top && hole[3] >= bottom)
      .sort((first, second) => first[0] - second[0]);
    for (const [left, , right] of rowHoles) {
      if (left > x) {
        boxes.push([x, top, left, bottom]);
      }
      x = Math.max(x, right);
    }
    if (x < width) {
      boxes.push([x, top, width, bottom]);
    }
  });
  return boxes;
}

/** Top of the message, near the holes, on the side with more space. */
export function getMessageTop(
  holes: Box[], messageHeight: number, height: number, gap: number,
): number {
  const top = Math.min(...holes.map(hole => hole[1]));
  const bottom = Math.max(...holes.map(hole => hole[3]));
  const position = top >= height - bottom ? top - gap - messageHeight : bottom + gap;
  return Math.max(gap, Math.min(position, height - messageHeight - gap));
}

/** Add a margin around an element, without leaving the window. */
export const enlarge = (
  [left, top, right, bottom]: Box, margin: number, width: number, height: number,
): Box => [
  Math.max(left - margin, 0), Math.max(top - margin, 0),
  Math.min(right + margin, width), Math.min(bottom + margin, height)];
