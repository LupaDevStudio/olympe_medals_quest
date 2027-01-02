/** Content of the popup used to choose an activity, needed by the guides. */
import type { Athlete } from '../engine/athlete';
import type { ActivityGroup } from '../engine/labels';
import type { ActivityCategory } from '../engine/types';

type ActivityPopupState = {
  athlete: Athlete;
  groups: ActivityGroup[];
  group: ActivityGroup;
  category: ActivityCategory;
  /** Activities that the athlete can perform. */
  activities: string[];
};

export const ACTIVITY_POPUP_STATE = {
  current: null as ActivityPopupState | null,
  set(state: ActivityPopupState | null): void {
    this.current = state;
  },
};
