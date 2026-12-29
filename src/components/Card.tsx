/** Cards containing most of the information of the game. */
import React, { createContext, ReactNode, useContext } from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import type { GuideTargetId } from '../guides/targets';
import {
  COLORS, FONT_SIZES, getTextWidth, LINES, RADIUS, SIZES, useUnit,
} from '../theme';
import { IconButton } from './Button';
import { Label } from './Label';
import { Touchable } from './Touchable';

/** Biggest reduction of the font for the long titles. */
const MIN_TITLE_RATIO = 0.8;
const SIDE_MARGIN = 10;
const GAP = 8;

const CardContext = createContext(false);

/** Element of the header, whose width is used to choose the size of the title. */
export type HeaderPart = { element: ReactNode; width: number };

type Props = {
  width: number;
  title?: string;
  titleSize?: number;
  /** Height of the header, in units. */
  headerHeight?: number;
  /** Elements on the left and on the right of the title. */
  left?: HeaderPart;
  right?: HeaderPart;
  /** Button on the right of the header, to fold or to unfold the card. */
  isFolded?: boolean;
  onFold?: () => void;
  hasLine?: boolean;
  lineColor?: string;
  backgroundColor?: string;
  onPress?: () => void;
  label?: string;
  style?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
  children?: ReactNode;
};

export function Card({
  width, title, titleSize = FONT_SIZES.subtitle, headerHeight = SIZES.header, left, right,
  isFolded = false, onFold, hasLine = !isFolded, lineColor = COLORS.border, backgroundColor,
  onPress, label, style, guideId, children,
}: Props) {
  const unit = useUnit();
  const isInsideCard = useContext(CardContext);
  const foldSize = 0.65 * Math.min(headerHeight, SIZES.header) * unit;
  const partsWidth = [left?.width, right?.width, onFold && foldSize]
    .reduce<number>((total, part) => total + (part === undefined ? 0 : part + GAP * unit), 0);
  const titleWidth = width - partsWidth - 2 * SIDE_MARGIN * unit;
  const textWidth = getTextWidth(title ?? '', 'title', titleSize * unit);
  const ratio = Math.min(1, Math.max(titleWidth / textWidth, MIN_TITLE_RATIO));
  return (
    <CardContext.Provider value>
      <Touchable
        onPress={onPress}
        label={label}
        guideId={guideId}
        style={[{
          width, borderRadius: RADIUS.card * unit, borderWidth: LINES.thin * unit,
          borderColor: COLORS.border,
          backgroundColor: backgroundColor ?? (isInsideCard ? COLORS.cardInCard : COLORS.card),
        }, style]}
        pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
        {title !== undefined && (
          <View
            style={{
              height: headerHeight * unit, flexDirection: 'row', alignItems: 'center',
              gap: GAP * unit, paddingHorizontal: (SIDE_MARGIN - LINES.thin) * unit,
            }}>
            {left?.element}
            <Label
              font="title" size={titleSize * ratio} isHeader style={{ flex: 1 }}
              lines={title.includes('\n') ? 2 : ratio === MIN_TITLE_RATIO ? 2 : 1}>
              {title}
            </Label>
            {right?.element}
            {onFold !== undefined && (
              <IconButton
                label={title.replace('\n', ' ')} icon={isFolded ? 'unfold' : 'fold'}
                size={foldSize} radius={RADIUS.small} onPress={onFold}
              />
            )}
            {hasLine && (
              <View
                style={{
                  position: 'absolute', bottom: 0, left: GAP * unit, right: GAP * unit,
                  height: LINES.large * unit, backgroundColor: lineColor,
                }}
              />
            )}
          </View>
        )}
        {children}
      </Touchable>
    </CardContext.Provider>
  );
}

type StackCardProps = {
  children: ReactNode;
  /** Color of the thin line on the left. */
  accentColor?: string;
  backgroundColor?: string;
  onPress?: () => void;
  label?: string;
  gap?: number;
  style?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
};

/** Card whose height depends on its content. */
export function StackCard({
  children, accentColor, backgroundColor = COLORS.card, onPress, label, gap = 8, style, guideId,
}: StackCardProps) {
  const unit = useUnit();
  return (
    <Touchable
      onPress={onPress}
      label={label}
      guideId={guideId}
      style={[{
        backgroundColor, borderRadius: RADIUS.card * unit, borderWidth: LINES.thin * unit,
        borderColor: COLORS.border, paddingHorizontal: (12 - LINES.thin) * unit,
        paddingVertical: (10 - LINES.thin) * unit, gap: gap * unit,
      }, style]}
      pressedStyle={{ backgroundColor: COLORS.bluePressed }}>
      {accentColor !== undefined && <AccentLine color={accentColor} />}
      {children}
    </Touchable>
  );
}

export function AccentLine({ color }: { color: string }) {
  const unit = useUnit();
  return (
    <View
      style={{
        position: 'absolute', left: 3 * unit, top: 11 * unit, bottom: 11 * unit,
        width: 3 * unit, borderRadius: 1.5 * unit, backgroundColor: color,
      }}
    />
  );
}
