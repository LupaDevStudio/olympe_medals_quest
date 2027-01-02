/** Credits scrolling on the screen, also displayed at the end of the story. */
import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, Image, View } from 'react-native';

import credits from '../../licenses/credits.json';
import { useScreenBack } from '../app/back';
import { ROUTER, ScreensParams } from '../app/router';
import { CHARACTERS } from '../assets/images';
import { MUSIC } from '../audio/music';
import { Background } from '../components/Background';
import { IconButton } from '../components/Button';
import { Label } from '../components/Label';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, RATIOS, useLayout } from '../theme';

/** In milliseconds. */
const DURATION = 81000;
const CONCLUSION_DURATION = 5000;
const BACKGROUNDS = { normal: 'office', olympe: 'olympe_ending', ariane: 'ariane_ending' };

/** Position of the bottom of the images of the characters along the text, from its end. */
const CHARACTERS_POSITIONS = {
  olympe: 0.93, phil: 0.78, hector: 0.715, ariane: 0.63, narcisse: 0.52, diana: 0.475,
  simon: 0.41, theresa: 0.35, atlas: 0.3, clio: 0.28, clerk: 0.215, icarus: 0.15, midas: 0.11,
  daphne: 0.02,
};

/** The portraits which are not drawn yet are not displayed. */
const CHARACTERS_IN_CREDITS = Object.entries(CHARACTERS_POSITIONS).filter(
  ([id]) => `frame_${id}` in CHARACTERS);

type Line = { text: string; size: number };

function getLines(): Line[] {
  const { credits: texts, rooms } = TEXT.data;
  const section = (title: string, content: string): Line[] => [
    { text: `${title}\n`, size: FONT_SIZES.subtitle },
    { text: `${content}\n\n\n\n`, size: FONT_SIZES.small }];
  const images = Object.entries(credits.images).flatMap(([id, { author }]): Line[] => [
    {
      text: rooms[id]?.name ?? (texts as Record<string, string>)[id],
      size: FONT_SIZES.label,
    },
    { text: `${author}\n`, size: FONT_SIZES.small }]);
  const musics = Object.values(credits.musics).flatMap(music => [
    { text: music.title_in_game, size: FONT_SIZES.label },
    { text: `${music.title}\n${music.author}\n`, size: FONT_SIZES.small }]);
  return [
    { text: `${texts.title}\n\n\n\n\n\n`, size: FONT_SIZES.title },
    ...section(texts.lupa, texts.lupa_text),
    ...section(texts.licenses, texts.licenses_text),
    { text: `${texts.images}\n`, size: FONT_SIZES.subtitle }, ...images,
    { text: '\n\n', size: FONT_SIZES.small },
    { text: `${texts.musics}\n`, size: FONT_SIZES.subtitle }, ...musics,
    { text: '\n\n', size: FONT_SIZES.small },
    ...section(texts.sound_effects, texts.sound_effects_text),
    ...section(texts.voices, texts.voices_text),
    { text: `${texts.testing}\n`, size: FONT_SIZES.subtitle },
    { text: texts.testing_text, size: FONT_SIZES.small },
  ];
}

export function CreditsScreen({ mode }: ScreensParams['credits']) {
  const { width, height, insets } = useLayout();
  const [textHeight, setTextHeight] = useState(0);
  const [isFinished, setFinished] = useState(false);
  const [progress] = useState(() => new Animated.Value(0));
  const hasStarted = useRef(false);
  // The game can continue after the end of the story
  const leave = () => ROUTER.navigate(mode === 'normal' ? 'home' : 'game', {});

  useScreenBack(leave);
  useEffect(() => { MUSIC.play('generic', false); }, []);
  useEffect(() => {
    if (textHeight > 0 && !hasStarted.current) {
      hasStarted.current = true;
      Animated.timing(progress, {
        toValue: 1, duration: DURATION, easing: Easing.linear, useNativeDriver: true,
      }).start(({ finished }) => finished && setFinished(true));
    }
  }, [textHeight, progress]);
  useEffect(() => {
    if (!isFinished) {
      return undefined;
    }
    const timer = setTimeout(leave, CONCLUSION_DURATION);
    return () => clearTimeout(timer);
  });

  const windowHeight = height + insets.top + insets.bottom;
  const imageSize = 0.25 * width;
  const buttonSize = RATIOS.iconButton * height;
  return (
    <View style={{ flex: 1, backgroundColor: COLORS.darkBlue, overflow: 'hidden' }}>
      <Background name={BACKGROUNDS[mode]} />
      <View style={{ position: 'absolute', width: '100%', height: '100%', backgroundColor: COLORS.card }} />
      {isFinished ? (
        <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
          <Label size={FONT_SIZES.subtitle}>{TEXT.data.credits.conclusion}</Label>
        </View>
      ) : (
        <Animated.View
          onLayout={event => setTextHeight(event.nativeEvent.layout.height)}
          style={{
            position: 'absolute', left: 0, right: 0, paddingHorizontal: 0.1 * width,
            opacity: textHeight > 0 ? 1 : 0,
            transform: [{
              translateY: progress.interpolate({
                inputRange: [0, 1], outputRange: [windowHeight, -textHeight],
              }),
            }],
          }}>
          {getLines().map(({ text, size }, index) => (
            // An empty line at the end is only displayed if it contains something
            <Label key={index} size={size} align="center">{text.replace(/\n$/, '\n ')}</Label>
          ))}
          {CHARACTERS_IN_CREDITS.map(([id, ratio], index) => (
            <Image
              key={id} source={CHARACTERS[`frame_${id}`]}
              style={{
                position: 'absolute', width: imageSize, height: imageSize,
                top: textHeight * (1 - ratio) - imageSize,
                ...index % 2 === 0 ? { left: 0.05 * width } : { right: 0.05 * width },
              }}
            />
          ))}
        </Animated.View>
      )}
      <IconButton
        icon="skip" label={TEXT.data.accessibility.skip} size={buttonSize} onPress={leave}
        style={{
          position: 'absolute', right: 0.05 * width, top: insets.top + RATIOS.margin * height,
        }}
      />
    </View>
  );
}
