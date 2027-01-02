/** Fonts, and choice of the size of the texts so that they are entirely visible. */
import fontMetrics from '../assets/fontMetrics.json';

export type FontId = 'text' | 'title';

/** Same names on Android (file) and on iOS (PostScript name). */
export const FONTS: Record<FontId, string> = {
  text: 'ElysiaSans-Bold',
  title: 'ElysiaSans-ExtraBold',
};

/** Sizes tried one after the other to display a whole text. */
const FONT_RATIOS = [1, 0.92, 0.85, 0.78, 0.72];
const DEFAULT_WIDTH = 0.55;
/** Space between two lines needed to choose the size, higher than the one displayed. */
const FIT_LINE_HEIGHT = 1.2;
/** Security for the rounding of the positions of the letters. */
const WIDTH_MARGIN = 1.01;

export function getTextWidth(text: string, font: FontId, size: number): number {
  const widths = fontMetrics[font].widths as Record<string, number>;
  const lineWidths = text.split('\n').map(line =>
    [...line].reduce((width, letter) => width + (widths[letter] ?? DEFAULT_WIDTH), 0));
  return Math.max(...lineWidths) * size * WIDTH_MARGIN;
}

/** Distance by which a text must go down so that its capital letters and its digits are centered. */
export const getCenteringOffset = (font: FontId, size: number) =>
  -fontMetrics[font].capitalsOffset * size;

export const getLineHeight = (font: FontId, size: number) => fontMetrics[font].lineHeight * size;

/** Number of lines of a text, whose words are never cut. */
export function countLines(text: string, font: FontId, size: number, width: number): number {
  const space = getTextWidth(' ', font, size);
  return text.split('\n').reduce((total, paragraph) => {
    let lines = 1;
    let lineWidth = 0;
    for (const word of paragraph.split(' ')) {
      const wordWidth = getTextWidth(word, font, size);
      if (lineWidth > 0 && lineWidth + space + wordWidth > width) {
        lines += 1;
        lineWidth = wordWidth;
      } else {
        lineWidth += wordWidth + (lineWidth > 0 ? space : 0);
      }
    }
    return total + lines;
  }, 0);
}

type FitOptions = { font: FontId; size: number; width: number; height: number; maxLines?: number };

/** Biggest size of the font with which the whole text is visible, and its number of lines. */
export function fitText(
  text: string, { font, size, width, height, maxLines = 99 }: FitOptions,
): { size: number; lines: number } {
  const words = text.split(/[ \n]/);
  const getMaxLines = (ratio: number) => Math.max(
    1, Math.min(maxLines, Math.floor(height / (FIT_LINE_HEIGHT * size * ratio))));
  for (const ratio of FONT_RATIOS) {
    const isWordCut = words.some(word => getTextWidth(word, font, size * ratio) > width);
    if (!isWordCut && countLines(text, font, size * ratio, width) <= getMaxLines(ratio)) {
      return { size: size * ratio, lines: getMaxLines(ratio) };
    }
  }
  const ratio = FONT_RATIOS[FONT_RATIOS.length - 1];
  return { size: size * ratio, lines: getMaxLines(ratio) };
}
