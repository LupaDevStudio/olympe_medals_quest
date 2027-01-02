/** Character, and panel with their name and their text. */
import React, { useEffect, useMemo, useState } from 'react';
import { Animated, Easing, Image, Text, View } from 'react-native';

import { Label } from '../../components/Label';
import { USER_DATA } from '../../engine/userData';
import { DialogFrame, TEXT, UNKNOWN_VALUE } from '../../i18n/text';
import {
  COLORS, DIALOG_RATIOS, fitText, FONT_SIZES, getLineHeight, getTextWidth, LINES, RADIUS, useLayout,
} from '../../theme';
import { getCharacterImage, splitThoughts } from './frames';
import { Letters, useNumberLetters } from './useTalkingText';

const PORTRAIT_SIZE = 235;
const HEADER_HEIGHT = 64;
const PADDING = 12;
/** Additional space below the text, for the arrow. */
const ARROW_SPACE = 7;
/** Smallest number of lines of the panel. */
const MIN_LINES = 3;
/** Space below the panel, for the instructions. */
const BOTTOM_SPACE = 30;
/** Distance covered by a new character. */
const SLIDE = 25;

/** Time between two movements of the arrow: the screen is not drawn meanwhile. */
const PAUSE = 1600;

/** Animation going back and forth from time to time, a permanent one would use the battery. */
function usePulse(isRunning: boolean, duration: number): Animated.Value {
  const [value] = useState(() => new Animated.Value(0));
  useEffect(() => {
    if (!isRunning) {
      return undefined;
    }
    value.setValue(0);
    const move = (toValue: number) => Animated.timing(value, {
      toValue, duration, easing: Easing.inOut(Easing.sin), useNativeDriver: true });
    const animation = Animated.sequence([move(1), move(0)]);
    const start = () => {
      animation.reset();
      animation.start();
    };
    start();
    const timer = setInterval(start, 2 * duration + PAUSE);
    return () => {
      clearInterval(timer);
      animation.stop();
    };
  }, [isRunning, duration, value]);
  return value;
}

type Props = {
  frame: DialogFrame;
  /** Letters displayed. */
  letters: Letters;
  isFinished: boolean;
  /** Instructions displayed when the text is finished. */
  hint: string;
};

/** Beginning of the text, the end being transparent so that the words do not move. */
function DialogText({ frame, letters }: Pick<Props, 'frame' | 'letters'>) {
  const number = useNumberLetters(letters, frame);
  let position = 0;
  return splitThoughts(frame.text ?? '').map((part, index) => {
    const visible = Math.max(0, number - position);
    position += part.text.length;
    return (
      <Text key={index} style={part.isThought && { color: COLORS.thought }}>
        {part.text.slice(0, visible)}
        <Text style={{ color: COLORS.transparent }}>{part.text.slice(visible)}</Text>
      </Text>
    );
  });
}

export function DialogPanel({ frame, letters, isFinished, hint }: Props) {
  const { width: windowWidth, unit, insets } = useLayout();
  const width = 0.94 * windowWidth;
  const ratio = DIALOG_RATIOS[USER_DATA.settings.dialog_size];
  const text = frame.text ?? '';
  const [isNameHidden, isTitleHidden] = frame.mystery ?? [false, false];
  const { name, title } = TEXT.characters[frame.character ?? ''];
  const { source, isLeft } = getCharacterImage(frame);

  // A new character enters the room, and is hidden from the first display
  const entrance = useMemo(() => new Animated.Value(frame.enters ? 0 : 1), [frame]);
  useEffect(() => {
    if (frame.enters) {
      Animated.timing(entrance, {
        toValue: 1, duration: 180, easing: Easing.out(Easing.quad), useNativeDriver: true,
      }).start();
    }
  }, [frame, entrance]);
  const arrow = usePulse(isFinished, 450);
  const hintOpacity = usePulse(isFinished && hint !== '', 600);

  const headerHeight = HEADER_HEIGHT * ratio * unit;
  const padding = PADDING * unit;
  const textSize = FONT_SIZES.dialog * ratio;
  const titleText = isTitleHidden ? UNKNOWN_VALUE : title;
  const titleWidth = width / unit - 2 * PADDING;
  const { size: titleSize } = fitText(titleText, {
    font: 'text', size: FONT_SIZES.dialogTitle * ratio, height: headerHeight, width: titleWidth,
    maxLines: 1,
  });
  const align = isLeft ? 'left' : 'right';
  return (
    <View
      style={{
        position: 'absolute', bottom: insets.bottom, left: insets.left + 0.03 * windowWidth, width,
      }}>
      <Animated.View
        style={{
          alignSelf: isLeft ? 'flex-start' : 'flex-end', marginHorizontal: padding,
          marginBottom: -2 * unit, opacity: entrance,
          transform: [{
            translateX: entrance.interpolate({
              inputRange: [0, 1], outputRange: [(isLeft ? -SLIDE : SLIDE) * unit, 0],
            }),
          }],
        }}>
        <Image
          source={source} resizeMode="contain" fadeDuration={0}
          style={{ width: PORTRAIT_SIZE * unit, height: PORTRAIT_SIZE * unit }}
        />
      </Animated.View>
      <View
        accessible accessibilityLiveRegion="polite"
        accessibilityLabel={
          `${isNameHidden ? UNKNOWN_VALUE : name}, ${titleText}. ${TEXT.spellCurrency(text)}`}
        style={{
          borderRadius: RADIUS.card * unit, overflow: 'hidden', backgroundColor: COLORS.dialog,
          borderWidth: LINES.thin * 0.7 * unit, borderColor: COLORS.border,
        }}>
        <View
          style={{
            height: headerHeight, justifyContent: 'center', paddingHorizontal: padding,
            backgroundColor: COLORS.dialogHeader, borderBottomWidth: 1.5 * unit,
            borderBottomColor: COLORS.gold,
          }}>
          <Label
            font="title" size={FONT_SIZES.dialogName * ratio} color={COLORS.gold} align={align}
            lines={1}>
            {isNameHidden ? UNKNOWN_VALUE : name}
          </Label>
          <Label
            color={COLORS.grayText} align={align} lines={1}
            size={Math.min(titleSize, titleWidth / getTextWidth(titleText, 'text', 1))}>
            {titleText}
          </Label>
        </View>
        <View style={{ padding, paddingBottom: padding + ARROW_SPACE * unit }}>
          <Label
            size={textSize}
            style={{ minHeight: MIN_LINES * getLineHeight('text', textSize * unit) }}>
            <DialogText frame={frame} letters={letters} />
          </Label>
        </View>
        {isFinished && (
          <Animated.View
            style={{
              position: 'absolute', right: padding, bottom: 7 * unit, width: 0, height: 0,
              borderLeftWidth: 6.5 * unit, borderRightWidth: 6.5 * unit, borderTopWidth: 7 * unit,
              borderLeftColor: COLORS.transparent, borderRightColor: COLORS.transparent,
              borderTopColor: COLORS.gold,
              transform: [{
                translateY: arrow.interpolate({ inputRange: [0, 1], outputRange: [0, -3 * unit] }),
              }],
            }}
          />
        )}
      </View>
      <View style={{ height: BOTTOM_SPACE * unit, justifyContent: 'center' }}>
        {isFinished && hint !== '' && (
          <Animated.View
            style={{
              opacity: hintOpacity.interpolate({ inputRange: [0, 1], outputRange: [1, 0.35] }),
            }}>
            <Label
              font="title" align="center"
              style={{ textShadowColor: COLORS.darkBlue, textShadowRadius: 4 * unit }}>
              {hint}
            </Label>
          </Animated.View>
        )}
      </View>
    </View>
  );
}
