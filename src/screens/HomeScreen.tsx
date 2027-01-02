/** Title screen. */
import React, { useEffect, useState } from 'react';
import { Animated, Easing, Image, StyleSheet, View } from 'react-native';

import { ROUTER } from '../app/router';
import { SESSION, useUserData } from '../app/session';
import { CHARACTERS, TITLE } from '../assets/images';
import { MUSIC } from '../audio/music';
import { Background } from '../components/Background';
import { Button, IconButton } from '../components/Button';
import type { Option } from '../components/Options';
import { USER_DATA } from '../engine/userData';
import { Language, LANGUAGES, TEXT } from '../i18n/text';
import { openChoice } from '../popups';
import { COLORS, FONT_SIZES, useLayout } from '../theme';

const LOGO_RATIO = 1392 / 574;
const OLYMPE_RATIO = 333 / 500;

export const LANGUAGES_OPTIONS = Object.entries(LANGUAGES)
  .map(([id, name]) => ({ id, name })) as Option<Language>[];

export function changeLanguage(language: Language): void {
  TEXT.changeLanguage(language);
  USER_DATA.settings.language = language;
  SESSION.save();
}

/** The language is chosen the first time that the application is opened. */
function chooseLanguage(): void {
  openChoice({
    ...TEXT.data.popup.choose_language,
    options: LANGUAGES_OPTIONS,
    defaultId: TEXT.language,
    onConfirm: language => {
      changeLanguage(language);
      ROUTER.navigate('save');
    },
  });
}

export function HomeScreen() {
  useUserData();
  const { width, height, insets } = useLayout();
  const { home, accessibility, custom_athletes: custom } = TEXT.data;
  // The logo appears with a small bounce
  const [logoScale] = useState(() => new Animated.Value(0.6));
  useEffect(() => {
    Animated.timing(logoScale, {
      toValue: 1, duration: 700, easing: Easing.out(Easing.back(1.7)), useNativeDriver: true,
    }).start();
    MUSIC.play('game_title');
    if (USER_DATA.listGames.length === 0) {
      chooseLanguage();
    }
  }, [logoScale]);

  const logoWidth = Math.min(0.95 * width, 0.5 * height);
  const olympeHeight = 0.66 * height;
  const playHeight = 0.085 * height;
  const iconSize = Math.min(0.07 * height, 0.145 * width);
  // Just above the achievements and the settings
  const secondRowBottom =
    insets.bottom + 0.06 * height + (playHeight + iconSize) / 2 + 0.02 * height;
  return (
    <View style={{ flex: 1, backgroundColor: COLORS.darkBlue, alignItems: 'center' }}>
      {TITLE.illustration ? (
        <Image
          source={TITLE.illustration} resizeMode="cover" fadeDuration={0}
          style={[StyleSheet.absoluteFill, { width: '100%', height: '100%' }]}
        />
      ) : (
        <>
          <Background name="elysia_island" />
          <Image
            source={CHARACTERS.full_olympe} resizeMode="cover" fadeDuration={0}
            style={{
              position: 'absolute', bottom: 0, height: olympeHeight,
              width: OLYMPE_RATIO * olympeHeight,
            }}
          />
        </>
      )}
      <Animated.Image
        source={TITLE.logo} resizeMode="contain" fadeDuration={0}
        accessible accessibilityLabel="Olympe's Medal Quest" accessibilityRole="header"
        style={{
          marginTop: insets.top + 0.015 * height, width: logoWidth,
          height: logoWidth / LOGO_RATIO, transform: [{ scale: logoScale }],
        }}
      />
      <View style={{ position: 'absolute', left: 0.04 * width, bottom: secondRowBottom }}>
        <IconButton
          icon="recruit" label={custom.title} size={iconSize} iconRatio={0.6}
          onPress={() => ROUTER.navigate('custom_athletes')}
        />
      </View>
      {/* Temporary menu used to read all the dialogs */}
      <View style={{ position: 'absolute', right: 0.04 * width, bottom: secondRowBottom }}>
        <IconButton
          icon="tutorial" label="Relecture des dialogues" size={iconSize} iconRatio={0.6}
          onPress={() => ROUTER.navigate('dialogs_viewer')}
        />
      </View>
      <View
        style={{
          position: 'absolute', bottom: insets.bottom + 0.06 * height, left: 0, right: 0,
          height: playHeight, flexDirection: 'row', alignItems: 'center',
          justifyContent: 'space-between', paddingHorizontal: 0.04 * width,
        }}>
        <IconButton
          icon="achievements" label={accessibility.achievements} size={iconSize} iconRatio={0.6}
          onPress={() => ROUTER.navigate('achievements')}
        />
        <Button
          label={home.play} color="gold" size={1.25 * FONT_SIZES.title} height={playHeight}
          width={Math.min(0.55 * width, 0.36 * height)} onPress={() => ROUTER.navigate('save')}
        />
        <IconButton
          icon="settings" label={accessibility.settings} size={iconSize} iconRatio={0.6}
          onPress={() => ROUTER.navigate('settings')}
        />
      </View>
    </View>
  );
}
