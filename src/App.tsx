/** Loading of the data of the user, then display of the game. */
import React, { useEffect, useState } from 'react';
import { AppState, Image, StatusBar, StyleSheet, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { AchievementNotifier } from './app/AchievementNotifier';
import { useBackButton } from './app/back';
import { OverlayHost } from './app/OverlayHost';
import { ROUTER, ScreenId } from './app/router';
import { CurrentScreen } from './app/screens';
import { SESSION } from './app/session';
import { loadEffects } from './audio/effects';
import { MusicPlayer } from './audio/MusicPlayer';
import { USER_DATA } from './engine/userData';
import { GuideLayer } from './guides/GuideLayer';
import { setRootView } from './guides/targets';
import { TEXT } from './i18n/text';
import { PortraitsFactory } from './portraits/PortraitsFactory';
import { readSaves, writeSaves } from './storage/saves';
import { COLORS, LayoutProvider } from './theme';

const SCREENS_WITHOUT_GAME: ScreenId[] = [
  'home', 'settings', 'save', 'credits', 'achievements', 'tutorial', 'custom_athletes',
  'custom_editor', 'dialogs_viewer'];

async function loadUserData(): Promise<void> {
  const data = await readSaves();
  if (data !== null) {
    USER_DATA.load(data);
  }
  TEXT.changeLanguage(USER_DATA.settings.language);
  USER_DATA.setSaveFunction(writeSaves);
}

/** The application can be closed by the phone at any time once it is not displayed. */
function useSaveInBackground(): void {
  useEffect(() => {
    const subscription = AppState.addEventListener('change', state => {
      if (state !== 'background') {
        return;
      }
      const { id, params } = ROUTER.current;
      if (!SCREENS_WITHOUT_GAME.includes(id) && !('previewGame' in params)) {
        USER_DATA.games[SESSION.gameId]?.setLastTimePlayed();
      }
      USER_DATA.save();
    });
    return () => subscription.remove();
  }, []);
}

function MainApp() {
  useBackButton();
  useSaveInBackground();
  return (
    <LayoutProvider>
      <MusicPlayer />
      <PortraitsFactory />
      <OverlayHost><CurrentScreen /></OverlayHost>
      <GuideLayer />
      <AchievementNotifier />
    </LayoutProvider>
  );
}

export function App() {
  const [isLoaded, setLoaded] = useState(false);
  useEffect(() => {
    loadEffects();
    loadUserData().then(() => setLoaded(true));
  }, []);
  return (
    <SafeAreaProvider>
      <StatusBar barStyle="light-content" />
      <View ref={setRootView} collapsable={false} style={styles.container}>
        {isLoaded ? <MainApp /> : (
          <Image
            source={require('../resources/images/opening.jpg')} resizeMode="cover"
            fadeDuration={0} style={styles.opening}
          />
        )}
      </View>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.darkBlue },
  opening: { width: '100%', height: '100%' },
});

export default App;
