/** Colors of the game. */
import type { StatId } from '../engine/types';

const GOLD = 'rgb(244, 190, 72)';
const WHITE = 'rgb(255, 255, 255)';
const BLUE = 'rgb(36, 122, 145)';

export const COLORS = {
  blue: BLUE,
  lightBlue: 'rgb(63, 158, 183)',
  bluePressed: 'rgb(22, 74, 87)',
  disabled: 'rgb(82, 97, 112)',
  disabledPressed: 'rgb(56, 68, 80)',
  red: 'rgb(214, 64, 69)',
  redPressed: 'rgb(128, 32, 40)',
  /** Main action of each screen. */
  gold: GOLD,
  goldPressed: 'rgb(166, 114, 26)',
  darkBlue: 'rgb(12, 28, 44)',
  gain: 'rgb(142, 230, 160)',
  expense: 'rgb(255, 160, 150)',
  /** Something which could be better, without being a problem. */
  advice: 'rgb(255, 165, 60)',
  white: WHITE,
  black: 'rgb(0, 0, 0)',
  transparent: 'transparent',
  /** Backgrounds of the bars, of the cards and of the cards inside other cards. */
  bar: 'rgba(8, 20, 33, 0.88)',
  card: 'rgba(12, 28, 44, 0.8)',
  cardInCard: 'rgba(150, 195, 225, 0.1)',
  popup: 'rgba(14, 32, 50, 0.98)',
  popupOpaque: 'rgb(14, 32, 50)',
  dialog: 'rgba(8, 20, 33, 0.93)',
  dialogHeader: 'rgb(24, 52, 76)',
  /** Options to choose: background, and current choice everywhere in the game. */
  segments: 'rgba(6, 16, 27, 0.85)',
  selected: BLUE,
  select: 'rgb(28, 58, 82)',
  selectPressed: 'rgb(20, 44, 64)',
  selectBorder: 'rgba(255, 255, 255, 0.35)',
  overlay: 'rgba(4, 10, 18, 0.72)',
  calendarOverlay: 'rgba(4, 10, 18, 0.92)',
  navigation: 'rgba(8, 20, 33, 0.96)',
  grayText: 'rgb(190, 207, 220)',
  /** Text between parentheses in the dialogs. */
  thought: '#b4c3d1',
  border: 'rgba(255, 255, 255, 0.16)',
  pill: 'rgba(255, 255, 255, 0.1)',
  track: 'rgba(255, 255, 255, 0.16)',
  portrait: 'rgb(58, 104, 132)',
};

export const RANK_COLORS: Record<string, string> = {
  S: GOLD,
  A: WHITE,
  B: WHITE,
  C: 'rgb(214, 226, 235)',
  D: 'rgb(214, 226, 235)',
  E: 'rgb(168, 189, 205)',
  F: 'rgb(168, 189, 205)',
  G: 'rgb(134, 157, 175)',
  H: 'rgb(96, 116, 134)',
};

export const STATS_COLORS: Record<StatId, string> = {
  strength: 'rgb(235, 85, 92)',
  speed: 'rgb(50, 211, 241)',
  technique: 'rgb(32, 210, 101)',
  precision: 'rgb(253, 187, 45)',
  charm: 'rgb(212, 106, 255)',
};
