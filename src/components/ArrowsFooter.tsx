/** Main button at the bottom of a screen, between two arrows going from one page to another. */
import React, { ReactNode } from 'react';

import { TEXT } from '../i18n/text';
import { RATIOS, useLayout } from '../theme';
import { IconButton } from './Button';

/** Height of the arrows compared to the button between them. */
const ARROW_RATIO = 0.8;
/** Space between an arrow and the button, compared to the width of the screen. */
const GAP_RATIO = 0.03;

type Props = {
  /** The arrows are useless if there is only one page. */
  hasArrows: boolean;
  /** Called with -1 or 1. */
  onMove: (offset: number) => void;
  hasPrevious?: boolean;
  hasNext?: boolean;
  /** Main button of the screen. */
  children: (width: number, height: number) => ReactNode;
};

export function ArrowsFooter({
  hasArrows, onMove, hasPrevious = true, hasNext = true, children,
}: Props) {
  const layout = useLayout();
  const { previous, next } = TEXT.data.accessibility;
  const width = RATIOS.cardWidth * layout.width;
  const height = RATIOS.buttonBottomBar * layout.height;
  if (!hasArrows) {
    return children(width, height);
  }
  const size = ARROW_RATIO * height;
  return (
    <>
      <IconButton
        icon="left_arrow" label={previous} size={size} isDisabled={!hasPrevious}
        style={{ alignSelf: 'center' }} onPress={() => onMove(-1)}
      />
      {children(width - 2 * (size + GAP_RATIO * layout.width), height)}
      <IconButton
        icon="right_arrow" label={next} size={size} isDisabled={!hasNext}
        style={{ alignSelf: 'center' }} onPress={() => onMove(1)}
      />
    </>
  );
}
