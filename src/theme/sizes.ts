/**
 * Sizes of the interface, in units which depend on the screen (see `useLayout`), except the
 * ratios which are compared to the height or to the width of the screen.
 */

export const FONT_SIZES = {
  title: 17,
  subtitle: 15.5,
  label: 13.5,
  small: 11.5,
  bigButton: 15.5,
  button: 14,
  money: 13,
  dialog: 18,
  dialogName: 23,
  dialogTitle: 17,
};

/** Multiplier of the size of the texts in the dialogs, for each option of the settings. */
export const DIALOG_RATIOS = { small: 0.85, normal: 1, large: 1.15, very_large: 1.3 };

export const SIZES = {
  margin: 10,
  button: 40,
  bigButton: 65,
  header: 50,
  smallHeader: 35,
  bigHeader: 75,
  portrait: 100,
  skill: 30,
  /** Line with the trait or the fatigue, and complete description of the trait. */
  information: 20,
  trait: 50,
  stateRow: 24,
  medal: 45,
  room: 150,
  smallRoom: 65,
  subtitle: 25,
  label: 25,
};

export const RADIUS = { button: 11, small: 7, card: 14, portrait: 10 };
export const LINES = { thin: 1.5, large: 2.2 };

/** Heights compared to the one of the screen, and width of the cards compared to its width. */
export const RATIOS = {
  topBar: 0.09,
  bottomBar: 0.09,
  navigation: 0.085,
  tabs: 0.06,
  buttonBottomBar: 0.0765,
  iconButton: 0.08,
  margin: 0.025,
  cardWidth: 0.94,
  maxPopup: 0.85,
};
