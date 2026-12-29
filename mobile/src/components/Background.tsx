/** Image of the place behind each screen. */
import React from 'react';
import { ImageBackground, StyleSheet } from 'react-native';

import { BACKGROUNDS, CLOSEST_BACKGROUNDS } from '../generated/images';
import { COLORS } from '../theme';

type Props = { name: string; children: React.ReactNode };

export function Background({ name, children }: Props) {
  const source =
    BACKGROUNDS[name] ?? BACKGROUNDS[CLOSEST_BACKGROUNDS[name]] ?? BACKGROUNDS.stadium;
  return (
    <ImageBackground source={source} resizeMode="cover" fadeDuration={0} style={styles.background}>
      {children}
    </ImageBackground>
  );
}

const styles = StyleSheet.create({
  background: { flex: 1, backgroundColor: COLORS.darkBlue },
});
