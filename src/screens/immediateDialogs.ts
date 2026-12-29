/** Dialogs launched as soon as the user does something, and characters to listen to before. */
import { ROUTER } from '../app/router';
import { SESSION } from '../app/session';
import { addImmediateNotifications } from '../engine/events';
import type { Game } from '../engine/game';
import { getWaitingCharacter, getWaitingCharacterName } from '../engine/tasks';
import { TEXT } from '../i18n/text';
import { openMessage } from '../popups';

/** Someone may react to the last action of the user. */
export function launchImmediateDialog(game: Game): void {
  const [dialogId] = addImmediateNotifications(game);
  if (dialogId === undefined) {
    return;
  }
  SESSION.save();
  ROUTER.navigate('dialog', {
    dialogId, athleteName: game.notificationsData[dialogId]?.name_athlete,
    nextScreen: ROUTER.current.id,
  });
}

/** Returns whether someone has to be listened to before planning the activities. */
export function checkWaitingCharacter(game: Game): boolean {
  if (getWaitingCharacter(game) === null) {
    return false;
  }
  const { title, text } = TEXT.data.popup.waiting_character;
  openMessage({
    title, text: text.replace('@', getWaitingCharacterName(game)),
    onClose: () => ROUTER.navigate('game'),
  });
  return true;
}
