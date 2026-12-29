/** Prototype of the game with React Native: title, first scene of the story and team. */
import React, { useEffect, useState } from 'react';
import { BackHandler, StatusBar } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { LanguageProvider } from './i18n';
import { DialogScreen } from './screens/DialogScreen';
import { HomeScreen } from './screens/HomeScreen';
import { TeamScreen } from './screens/TeamScreen';

type Screen = 'home' | 'dialog' | 'team';

export default function App() {
  const [screen, setScreen] = useState<Screen>('home');
  const goHome = () => setScreen('home');

  // The back button of Android closes the application from the title only
  useEffect(() => {
    const subscription = BackHandler.addEventListener('hardwareBackPress', () => {
      if (screen === 'home') {
        return false;
      }
      setScreen('home');
      return true;
    });
    return () => subscription.remove();
  }, [screen]);

  return (
    <SafeAreaProvider>
      <StatusBar barStyle="light-content" />
      <LanguageProvider>
        {screen === 'home' && (
          <HomeScreen onPlay={() => setScreen('dialog')} onOpenTeam={() => setScreen('team')} />
        )}
        {screen === 'dialog' && (
          <DialogScreen dialogId="introduction" onEnd={() => setScreen('team')} />
        )}
        {screen === 'team' && <TeamScreen onBack={goHome} />}
      </LanguageProvider>
    </SafeAreaProvider>
  );
}
