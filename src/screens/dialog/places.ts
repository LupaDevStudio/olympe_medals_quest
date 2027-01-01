/** Places where the dialogs happen, whose name is displayed when the characters go there. */
import { TEXT } from '../../i18n/text';

/**
 * Place of a background, `null` for the close-ups such as a phone or a letter, which do not mean
 * that the characters have moved.
 */
function getPlace(background: string): string | null {
  // The lights of the canteen can change without leaving it
  const place = background.startsWith('canteen') ? 'canteen' : background;
  return place in TEXT.data.places ? place : null;
}

/**
 * Name to display before a new line, `null` if the characters go back to a place which has already
 * been displayed, and `undefined` if they have not moved.
 */
export function getNewPlace(previousBackgrounds: string[], background: string) {
  const previous = previousBackgrounds.map(getPlace).filter(place => place !== null);
  const place = getPlace(background);
  if (place === null || place === previous.at(-1)) {
    return undefined;
  }
  return previous.includes(place) ? null : (TEXT.data.places as Record<string, string>)[place];
}
