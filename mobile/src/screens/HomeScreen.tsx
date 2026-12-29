/** Title screen. */
import React from 'react';
import { Image, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Background } from '../components/Background';
import { Button } from '../components/Buttons';
import { TITLE } from '../generated/images';
import { useLanguage } from '../i18n';

type Props = { onPlay: () => void; onOpenTeam: () => void };

export function HomeScreen({ onPlay, onOpenTeam }: Props) {
  const { language, texts, setLanguage } = useLanguage();
  const insets = useSafeAreaInsets();
  return (
    <Background name="elysia_island">
      <View style={[styles.screen, { paddingTop: insets.top, paddingBottom: insets.bottom + 24 }]}>
        <Image source={TITLE.olympe} style={styles.olympe} />
        <Image
          source={TITLE.logo}
          style={styles.logo}
          accessible
          accessibilityRole="header"
          accessibilityLabel="Olympe's Medals Quest"
        />
        <View style={styles.buttons}>
          <Button label={texts.mobile.team} icon="team" onPress={onOpenTeam} style={styles.icon} />
          <Button label={texts.game.home.play} isMain onPress={onPlay} style={styles.play} />
          <Button
            label={texts.mobile.switchLanguage}
            text={language === 'french' ? 'EN' : 'FR'}
            onPress={() => setLanguage(language === 'french' ? 'english' : 'french')}
            style={styles.icon}
          />
        </View>
      </View>
    </Background>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, alignItems: 'center', justifyContent: 'space-between' },
  logo: { width: '95%', height: undefined, aspectRatio: 1392 / 577, resizeMode: 'contain' },
  olympe: { position: 'absolute', bottom: 0, height: '66%', width: '100%', resizeMode: 'contain' },
  buttons: {
    alignSelf: 'stretch',
    flexDirection: 'row',
   
    alignItems: 'center',
    gap: 16,
    paddingHorizontal: 16,
  },
  icon: { width: 56, height: 56 },
  play: { flex: 1, height: 70 },
});
