/** Scene of the story, with the text written little by little. */
import React, { useCallback, useEffect, useState } from 'react';
import { AccessibilityInfo, Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import talkingSpeed from '../../../resources/talking_speed.json';
import { Background } from '../components/Background';
import { Button } from '../components/Buttons';
import { CHARACTERS } from '../generated/images';
import { Frame, protectPunctuation, useLanguage } from '../i18n';
import { COLORS, FONTS, MARGIN, RADIUS } from '../theme';

const UNKNOWN = '???';
/** Letters written each second by a character who talks at a normal speed. */
const LETTERS_PER_SECOND = 35;
/** Expression used when a character does not have the image of the first one. */
const CLOSEST_EXPRESSIONS: Record<string, string> = {
  embarrassed: 'thinking',
  proud: 'happy',
  malicious: 'happy',
  delighted: 'happy',
  worry: 'sad',
  happy_clay: 'happy',
  embarrassed_clay: 'embarrassed',
};
/** Characters drawn with the images of another one. */
const CHARACTERS_IMAGES: Record<string, string> = { journalist: 'ariane', phil_coach: 'phil' };
/** Sport chosen by the user in the game, always the same one in this prototype. */
const NEW_SPORT = 'iron-toe';

export function getPortrait(frame: Frame) {
  const character = CHARACTERS_IMAGES[frame.character] ?? frame.character;
  const expression = frame.expression ?? 'neutral';
  return (
    CHARACTERS[`${character}/${expression}`] ??
    CHARACTERS[`${character}/${CLOSEST_EXPRESSIONS[expression]}`] ??
    CHARACTERS[`${character}/neutral`]
  );
}

/** Number of letters displayed, which increases with the time. */
function useTypewriter(text: string, speed: number, isInstant: boolean) {
  const [state, setState] = useState({ text, count: 0 });
  // Begin again as soon as the text changes, before displaying anything
  const count = state.text === text ? state.count : 0;
  useEffect(() => {
    if (isInstant) {
      return;
    }
    const start = Date.now();
    const timer = setInterval(() => {
      const newCount = Math.floor(((Date.now() - start) / 1000) * speed);
      setState(previous =>
        previous.text === text && previous.count >= text.length
          ? previous
          : { text, count: Math.min(newCount, text.length) },
      );
      if (newCount >= text.length) {
        clearInterval(timer);
      }
    }, 33);
    return () => clearInterval(timer);
  }, [text, speed, isInstant]);
  const finish = useCallback(() => setState({ text, count: text.length }), [text]);
  return { count: isInstant ? text.length : count, finish };
}

type Props = { dialogId: string; onEnd: () => void };

export function DialogScreen({ dialogId, onEnd }: Props) {
  const { texts } = useLanguage();
  const insets = useSafeAreaInsets();
  const [index, setIndex] = useState(0);
  const [hasScreenReader, setHasScreenReader] = useState(false);

  useEffect(() => {
    AccessibilityInfo.isScreenReaderEnabled().then(setHasScreenReader);
    const subscription = AccessibilityInfo.addEventListener(
      'screenReaderChanged',
      setHasScreenReader,
    );
    return () => subscription.remove();
  }, []);

  const frames = texts.dialogs[dialogId];
  const frame = frames[index];
  const newSport = texts.game.sports[NEW_SPORT].the_name;
  const text = protectPunctuation(
    frame.text
      .replaceAll('[THE_NEW_SPORT]', newSport)
      .replaceAll('[THE_NEW_SPORT_CAPITALIZE]', newSport[0].toUpperCase() + newSport.slice(1)),
  );
  const [isNameHidden, isTitleHidden] = frame.mystery ?? [false, false];
  const name = isNameHidden ? UNKNOWN : texts.characters[frame.character].name;
  const title = isTitleHidden ? UNKNOWN : texts.characters[frame.character].title;
  const speeds = talkingSpeed as Record<string, Record<string, number>>;
  const speed =
    LETTERS_PER_SECOND *
    (speeds.characters[frame.character] ?? 1) *
    (speeds.emotions[frame.expression ?? 'neutral'] ?? 1);

  const { count, finish } = useTypewriter(text, speed, hasScreenReader);
  const isFinished = count >= text.length;
  const isLeft = (CHARACTERS_IMAGES[frame.character] ?? frame.character) === 'phil';

  const goOn = () => {
    if (!isFinished) {
      finish();
    } else if (index === frames.length - 1) {
      onEnd();
    } else {
      setIndex(index + 1);
    }
  };

  // The new line is read without having to look for it
  const description = `${name}, ${title}. ${text}`;
  useEffect(() => {
    if (hasScreenReader) {
      AccessibilityInfo.announceForAccessibility(description);
    }
  }, [hasScreenReader, description]);

  return (
    <Background name={frame.background}>
      <Pressable
        testID="dialog"
        accessibilityRole="button"
        accessibilityLabel={description}
        accessibilityHint={texts.mobile.continue}
        onPress={goOn}
        style={[styles.screen, { paddingBottom: insets.bottom + 24 }]}>
        <Image
          source={getPortrait(frame)}
          fadeDuration={0}
          style={[styles.portrait, isLeft ? styles.left : styles.right]}
        />
        <View style={styles.panel}>
          <View style={styles.header}>
            <Text style={[styles.name, !isLeft && styles.textRight]}>{name}</Text>
            <Text style={[styles.title, !isLeft && styles.textRight]}>{title}</Text>
          </View>
          <View style={styles.bubble}>
            {/* The end of the text is transparent, so that the words never change of line */}
            <Text style={styles.text}>
              {text.slice(0, count)}
              <Text style={styles.hidden}>{text.slice(count)}</Text>
            </Text>
            <Text style={[styles.arrow, !isFinished && styles.hidden]}>▼</Text>
          </View>
        </View>
      </Pressable>
      <Button
        label={texts.mobile.skip}
        icon="skip"
        onPress={onEnd}
        style={[styles.skip, { top: insets.top + MARGIN }]}
      />
    </Background>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, justifyContent: 'flex-end', paddingHorizontal: '3%' },
  portrait: { width: 235, height: 235, resizeMode: 'contain', marginBottom: -2 },
  left: { alignSelf: 'flex-start', marginLeft: 12 },
  right: { alignSelf: 'flex-end', marginRight: 12 },
  panel: {
    borderRadius: RADIUS,
    borderWidth: 1,
    borderColor: COLORS.border,
    overflow: 'hidden',
    backgroundColor: COLORS.dialog,
  },
  header: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderBottomWidth: 2,
    borderBottomColor: COLORS.gold,
    backgroundColor: COLORS.dialogHeader,
  },
  name: { color: COLORS.gold, fontFamily: FONTS.title, fontSize: 23 },
  title: { color: COLORS.grayText, fontFamily: FONTS.text, fontSize: 17 },
  textRight: { textAlign: 'right' },
  bubble: { paddingHorizontal: 12, paddingTop: 12, minHeight: 110 },
  text: { flexGrow: 1, color: COLORS.white, fontFamily: FONTS.text, fontSize: 18, lineHeight: 24 },
  hidden: { color: 'transparent' },
  arrow: { alignSelf: 'flex-end', color: COLORS.gold, fontSize: 12, paddingBottom: 4 },
  skip: { position: 'absolute', right: MARGIN },
});
