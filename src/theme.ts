/** Colors, fonts and sizes of the Kivy game. */

export const COLORS = {
  blue: 'rgb(36, 122, 145)',
  bluePressed: 'rgb(22, 74, 87)',
  gold: 'rgb(244, 190, 72)',
  goldPressed: 'rgb(166, 114, 26)',
  darkBlue: 'rgb(12, 28, 44)',
  green: 'rgb(142, 230, 160)',
  red: 'rgb(255, 160, 150)',
  white: 'rgb(255, 255, 255)',
  grayText: 'rgb(190, 207, 220)',
  card: 'rgba(8, 20, 33, 0.88)',
  cardInCard: 'rgba(150, 195, 225, 0.1)',
  dialog: 'rgba(8, 20, 33, 0.93)',
  dialogHeader: 'rgb(24, 52, 76)',
  navigation: 'rgba(8, 20, 33, 0.96)',
  border: 'rgba(255, 255, 255, 0.16)',
  pill: 'rgba(255, 255, 255, 0.1)',
  portrait: 'rgb(58, 104, 132)',
};

export const RANK_COLORS: Record<string, string> = {
  S: COLORS.gold,
  A: COLORS.white,
  B: COLORS.white,
  C: 'rgb(214, 226, 235)',
  D: 'rgb(214, 226, 235)',
  E: 'rgb(168, 189, 205)',
  F: 'rgb(168, 189, 205)',
  G: 'rgb(134, 157, 175)',
  H: 'rgb(96, 116, 134)',
};

/** Same names on Android (file) and on iOS (PostScript name). */
export const FONTS = {
  text: 'ElysiaSans-Bold',
  title: 'ElysiaSans-ExtraBold',
};

export const MARGIN = 10;
export const RADIUS = 14;
/** Smallest size of a button which is easy to touch. */
export const TOUCH_SIZE = 48;
