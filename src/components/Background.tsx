/** Images behind the screens. */
import React from 'react';
import { Image, StyleSheet } from 'react-native';

import { BACKGROUNDS } from '../assets/images';
import { SPORTS } from '../engine/data';
import type { Game } from '../engine/game';

/** Building where the teams are welcomed, displayed in the menus during the FIGHT. */
export const FIGHT_BACKGROUND = 'fight_reception';
/** Images used while those of some places do not exist. */
const CLOSEST_BACKGROUNDS: Record<string, string> = {
  canteen_dark: 'canteen',
  canteen_birthday: 'canteen',
  canteen_candles: 'canteen',
  pottery_studio: 'job_room',
  ferry: 'boat',
  gala_dinner: 'conference_room',
  roundabout: 'office',
  elysia_island: 'office',
  olympe_ending: 'medals',
  training_center: 'sport_complex_3',
};

export const getBackground = (name: string) =>
  BACKGROUNDS[name] ?? BACKGROUNDS[CLOSEST_BACKGROUNDS[name]] ?? BACKGROUNDS.stadium;

/** Name of the image of the sports complex, which depends on its level. */
export const getComplexBackground = (game: Game) => `sport_complex_${game.sportsComplex.level}`;

/** Name of the image of the place where the events of a sport happen. */
export const getArena = (sportId: string) => `arena_${SPORTS[sportId].arena}`;

export const Background = ({ name, opacity = 1 }: { name: string; opacity?: number }) => (
  <Image
    source={getBackground(name)} resizeMode="cover" fadeDuration={0}
    style={[StyleSheet.absoluteFill, { width: '100%', height: '100%', opacity }]}
  />
);
