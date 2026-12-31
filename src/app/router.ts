/** Navigation between the screens. Only the current one exists. */
import { useSyncExternalStore } from 'react';

import type { Athlete } from '../engine/athlete';
import type { Game } from '../engine/game';
import type { GroupId } from '../engine/plannings';
import type { MenuId } from '../engine/tasks';
import type { AutomationId } from '../engine/types';

export type TeamFilters = {
  /** Empty for all the sports. */
  sportId: string;
  group: GroupId | 'all';
  /** Way to choose the plannings. */
  mode?: AutomationId | 'manual' | 'all';
};

type NoParams = Record<string, never>;

/** Parameters of each screen. */
export type ScreensParams = {
  home: NoParams;
  settings: NoParams;
  credits: { mode: 'normal' | 'olympe' | 'ariane' };
  tutorial: NoParams;
  achievements: NoParams;
  custom_athletes: NoParams;
  /** Create a new athlete if the id is missing. */
  custom_editor: { customId?: string };
  save: NoParams;
  /** Temporary menu used to read all the dialogs. */
  dialogs_viewer: NoParams;
  /** Consequences of the last decision, displayed after its dialog. */
  game: { dilemmaEffects?: string };
  dialog: {
    dialogId: string;
    athleteName?: string;
    /** Whether the user has to take a decision at the end of the dialog. */
    isDilemma?: boolean;
    nextScreen: ScreenId;
    /** Imaginary game used to read the dialog again, without any consequence. */
    previewGame?: Game;
  };
  /** Filters chosen by a shortcut, which are not kept for the next visits. */
  team: { filters?: TeamFilters };
  /** Sport chosen by a shortcut. */
  recruit: { sportId?: string };
  distribution: NoParams;
  athlete: { athlete: Athlete };
  planification: NoParams;
  schedule: { athlete: Athlete };
  season_inscriptions: { sportId?: string };
  sports_complex: NoParams;
  sports_menu: NoParams;
  medals: NoParams;
  objectives: NoParams;
  sponsors: NoParams;
  competition_inscriptions: { sportId?: string };
  competition_event: NoParams;
  competition_results: NoParams;
};
export type ScreenId = keyof ScreensParams;
/** Screens displayed in tabs. */
export type TabId = Exclude<MenuId, 'game'> | 'recruit' | 'distribution' | 'medals' | 'sponsors';

/** Each visit of a screen has its own key, so that the screen begins with a new state. */
export type Visit<Id extends ScreenId = ScreenId> = {
  key: number;
  id: Id;
  params: ScreensParams[Id];
};

class Router {
  current: Visit = { key: 0, id: 'home', params: {} };
  private previous: Visit[] = [];
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };

  private setCurrent(visit: Visit): void {
    this.current = visit;
    this.listeners.forEach(listener => listener());
  }

  private show(id: ScreenId, params: ScreensParams[ScreenId]): void {
    this.setCurrent({ key: this.current.key + 1, id, params });
  }

  navigate<Id extends ScreenId>(id: Id, params?: ScreensParams[Id]): void {
    this.previous.push(this.current);
    this.show(id, params ?? {} as ScreensParams[Id]);
  }

  /** Change the parameters of the current screen, also used when the user comes back to it. */
  updateParams(params: ScreensParams[ScreenId]): void {
    this.setCurrent({ ...this.current, params });
  }

  goBack(): void {
    const visit = this.previous.pop();
    if (visit !== undefined) {
      this.show(visit.id, visit.params);
    }
  }

  reset(id: ScreenId = 'home'): void {
    this.previous = [];
    this.show(id, {});
  }
}

export const ROUTER = new Router();

export const useCurrentVisit = () =>
  useSyncExternalStore(ROUTER.subscribe, () => ROUTER.current);
