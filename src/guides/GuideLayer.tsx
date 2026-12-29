/** Darken everything, except what the user has to use or to look at, with the message to read. */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Animated, Easing, Image, Pressable, StyleSheet, useWindowDimensions, View } from 'react-native';

import { useOverlays } from '../app/overlays';
import { useCurrentVisit } from '../app/router';
import { useUserData } from '../app/session';
import { CHARACTERS } from '../assets/images';
import { Label } from '../components/Label';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, RADIUS, useLayout } from '../theme';
import { enlarge, getDarkBoxes, getMessageTop } from './geometry';
import { GUIDES, GuideStep } from './steps';
import { Box, measureTarget } from './targets';

const UPDATE_DURATION = 50;
/** An explanation must not be closed by a double touch. */
const EXPLANATION_DURATION = 600;
const PULSE_DURATION = 1100;
const DARKNESS = 'rgba(5, 10, 18, 0.74)';
/** Space around the elements to use, and between them and the message. */
const HOLE_MARGIN = 4;
const MESSAGE_GAP = 16;
/** Space between the instructions and the help below. */
const HELP_GAP = 6;
const PADDING = 12;
const PORTRAIT_SIZE = 56;
const MESSAGE_WIDTH = 0.9;

type Display = { step: GuideStep; holes: Box[] };

/** The elements move when the screen is updated or scrolled, so they are measured regularly. */
function useDisplay(margin: number): Display | null {
  const { width, height } = useWindowDimensions();
  const [display, setDisplay] = useState<Display | null>(null);
  const content = useRef('');
  const update = useCallback(async () => {
    const step = GUIDES.getStep();
    const boxes = await Promise.all((step?.targets ?? []).map(measureTarget));
    const holes = boxes
      .filter(box => box !== null)
      .map(box => enlarge(box, margin, width, height))
      .filter(([left, top, right, bottom]) => right > left && bottom > top);
    const newDisplay = step === null || holes.length === 0 ? null : { step, holes };
    const newContent = JSON.stringify(newDisplay, (_, value) =>
      typeof value === 'number' ? Math.round(value) : value);
    if (newContent !== content.current) {
      content.current = newContent;
      setDisplay(newDisplay);
    }
  }, [margin, width, height]);

  // The state of the game or the screen has changed
  useUserData();
  const visit = useCurrentVisit();
  const overlays = useOverlays();
  useEffect(() => { update(); });
  useEffect(() => {
    const timer = setInterval(update, UPDATE_DURATION);
    return () => clearInterval(timer);
  }, [update, visit, overlays]);
  return display;
}

function HoleBorder({ hole }: { hole: Box }) {
  const { unit } = useLayout();
  const [opacity] = useState(() => new Animated.Value(1));
  useEffect(() => {
    const move = (toValue: number) => Animated.timing(opacity, {
      toValue, duration: PULSE_DURATION / 2, easing: Easing.inOut(Easing.sin),
      useNativeDriver: true });
    const animation = Animated.loop(Animated.sequence([move(0.2), move(1)]));
    animation.start();
    return () => animation.stop();
  }, [opacity]);
  const [left, top, right, bottom] = hole;
  return (
    <Animated.View
      pointerEvents="none"
      style={{
        position: 'absolute', left, top, width: right - left, height: bottom - top, opacity,
        borderRadius: RADIUS.button * unit, borderWidth: 3 * unit, borderColor: COLORS.gold,
      }}
    />
  );
}

function Message({ step, holes }: Display) {
  const { unit } = useLayout();
  const { width, height } = useWindowDimensions();
  const [messageHeight, setMessageHeight] = useState(0);
  const padding = PADDING * unit;
  const portraitSize = PORTRAIT_SIZE * unit;
  const text = TEXT.data.guides[step.messageId].replace('@', step.activityName);
  return (
    <View
      accessible accessibilityLiveRegion="assertive"
      accessibilityLabel={`${TEXT.characters[step.characterId].name}. ${text}`}
      onLayout={({ nativeEvent }) => setMessageHeight(nativeEvent.layout.height)}
      style={{
        position: 'absolute', left: (1 - MESSAGE_WIDTH) / 2 * width, width: MESSAGE_WIDTH * width,
        top: getMessageTop(holes, messageHeight, height, MESSAGE_GAP * unit), padding,
        flexDirection: 'row', alignItems: 'center', gap: padding, borderRadius: RADIUS.card * unit,
        backgroundColor: COLORS.popup, borderWidth: 1.5 * unit, borderColor: COLORS.gold,
        // The height is needed to choose the position
        opacity: messageHeight === 0 ? 0 : 1,
      }}>
      <Image
        source={CHARACTERS[`${step.characterId}/neutral`]} fadeDuration={0}
        style={{
          width: portraitSize, height: portraitSize, borderRadius: RADIUS.button * unit,
          backgroundColor: COLORS.portrait,
        }}
      />
      <View style={{ flex: 1, gap: HELP_GAP * unit }}>
        <Label>{text}</Label>
        {step.isExplanation && (
          <Label size={FONT_SIZES.small} color={COLORS.grayText}>
            {TEXT.data.general.touch_to_continue}
          </Label>
        )}
      </View>
    </View>
  );
}

export function GuideLayer() {
  const { unit } = useLayout();
  const { width, height } = useWindowDimensions();
  const display = useDisplay(HOLE_MARGIN * unit);
  const start = useRef(0);
  const messageId = display?.step.messageId;
  useEffect(() => { start.current = Date.now(); }, [messageId]);
  if (display === null) {
    return null;
  }

  const { step, holes } = display;
  const boxes = getDarkBoxes(holes, width, height).map(([left, top, right, bottom], index) => (
    <View
      // Nothing can be touched below the dark parts
      key={index} onStartShouldSetResponder={() => true}
      style={{
        position: 'absolute', left, top, width: right - left, height: bottom - top,
        backgroundColor: DARKNESS,
      }}
    />
  ));
  const content = (
    <>
      {boxes}
      {holes.map((hole, index) => <HoleBorder key={index} hole={hole} />)}
      <Message key={step.messageId} step={step} holes={holes} />
    </>
  );
  return step.isExplanation ? (
    <Pressable
      testID="explanation" style={StyleSheet.absoluteFill} android_disableSound
      onPress={() => {
        if (Date.now() - start.current >= EXPLANATION_DURATION) {
          GUIDES.closeExplanation(step.messageId);
        }
      }}>
      <View pointerEvents="none" style={StyleSheet.absoluteFill}>{content}</View>
    </Pressable>
  ) : <View pointerEvents="box-none" style={StyleSheet.absoluteFill}>{content}</View>;
}
