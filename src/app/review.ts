/** Popup of the stores asking the user to rate the game. */
import InAppReview from 'react-native-in-app-review';

import { USER_DATA } from '../engine/userData';

/** The stores decide whether the popup is really displayed, so the user is only asked once. */
export function askReview(): void {
  if (USER_DATA.hasAskedReview || !InAppReview.isAvailable()) {
    return;
  }
  USER_DATA.hasAskedReview = true;
  USER_DATA.save();
  InAppReview.RequestInAppReview().catch(() => {});
}
