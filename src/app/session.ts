/** Game being played, whose changes are displayed by the screens. */
import { useSyncExternalStore } from 'react';

import type { Game } from '../engine/game';
import { GameId, USER_DATA } from '../engine/userData';

class Session {
  gameId: GameId = 1;
  private version = 0;
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };
  getVersion = () => this.version;

  get game(): Game {
    const game = USER_DATA.games[this.gameId];
    if (game === null) {
      throw new Error('There is not any game being played.');
    }
    return game;
  }

  /** Display the changes again. */
  refresh(): void {
    this.version += 1;
    this.listeners.forEach(listener => listener());
  }

  /** Save the data of the user, and display the changes. */
  save(): void {
    USER_DATA.save();
    this.refresh();
  }
}

export const SESSION = new Session();

/** Data of the user, the component being updated after each change. */
export function useUserData() {
  useSyncExternalStore(SESSION.subscribe, SESSION.getVersion);
  return USER_DATA;
}

/** Game selected by the user, even if it is not being played. */
export const useOptionalGame = (): Game | null => useUserData().games[SESSION.gameId];

/** Game being played, the component being updated after each change. */
export function useGame(): Game {
  useSyncExternalStore(SESSION.subscribe, SESSION.getVersion);
  return SESSION.game;
}
