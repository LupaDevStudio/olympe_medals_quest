/** Small list being scrolled by the user, during which the rest of the screen has to wait. */
import { PAUSE_MOVING, PAUSE_STOPPED, PORTRAITS } from '../portraits/images';

let endMove = 0;

function hold(duration: number): void {
  endMove = Date.now() + duration;
  PORTRAITS.pause(duration);
}

/** Time to wait before creating other elements, in milliseconds. */
export const getMoveTime = (): number => Math.max(endMove - Date.now(), 0);

/** Properties of the list. The scroll goes on for a moment once the finger is released. */
export const MOVING_LIST_PROPS = {
  onScrollBeginDrag: () => hold(PAUSE_MOVING),
  onScrollEndDrag: () => hold(PAUSE_STOPPED),
  onMomentumScrollBegin: () => hold(PAUSE_MOVING),
  onMomentumScrollEnd: () => hold(PAUSE_STOPPED),
};
