/** Display the application, and touch it as the user does. */
import React from 'react';
import { act, create, ReactTestInstance, ReactTestRenderer } from 'react-test-renderer';

import { OVERLAYS } from '../../src/app/overlays';
import { ROUTER, ScreenId, ScreensParams } from '../../src/app/router';
import { SESSION } from '../../src/app/session';
import { App } from '../../src/App';
import { Game } from '../../src/engine/game';
import { addFirstAthlete, generateAthlete } from '../../src/engine/generation';
import { prepareRivals } from '../../src/engine/fight';
import { USER_DATA } from '../../src/engine/userData';
import type { Data } from '../../src/engine/types';

let renderer: ReactTestRenderer;

/** Game with everything unlocked, and several athletes. */
export function createGame(data: Data = {}): Game {
  const game = new Game({
    difficulty: 'medium', money: 99999, year: 8, trimester: 2,
    unlocked_menus: ['recruit', 'sports_complex', 'medals', 'team', 'sports_menu'],
    unlocked_modes: [
      'planification', 'fatigue', 'injury', 'illness', 'unlock_sports',
      'reputation', 'fire'],
    ...data,
  });
  addFirstAthlete(game, game.firstSport);
  game.team.push(generateAthlete(game), generateAthlete(game));
  game.recrutableAthletes = [generateAthlete(game), generateAthlete(game)];
  prepareRivals(game);
  return game;
}

export async function openApp(game: Game | null = createGame()): Promise<void> {
  jest.useFakeTimers();
  // The saves of the other tests would replace this game
  require('@dr.pogodin/react-native-fs').files.clear();
  USER_DATA.load({ settings: { tutorial: false } });
  USER_DATA.games[1] = game;
  SESSION.gameId = 1;
  ROUTER.reset(game === null ? 'home' : 'game');
  OVERLAYS.closeAll();
  await act(async () => { renderer = create(<App />); });
  await wait(100);
}

export async function closeApp(): Promise<void> {
  await act(async () => renderer.unmount());
  jest.useRealTimers();
}

export async function wait(duration: number): Promise<void> {
  await act(async () => { jest.advanceTimersByTime(duration); });
}

export async function goTo<Id extends ScreenId>(id: Id, params?: ScreensParams[Id]): Promise<void> {
  await act(async () => ROUTER.navigate(id, params));
  await wait(400);
}

/** Elements with a description, the last ones being above the other ones. */
export const findAll = (label: string | RegExp): ReactTestInstance[] => renderer.root.findAll(
  ({ props, type }) => typeof type === 'string' && props.accessibilityLabel !== undefined &&
    (typeof label === 'string' ? props.accessibilityLabel === label
      : label.test(props.accessibilityLabel)));

/** Pressable element corresponding to a description. */
export function find(label: string | RegExp): ReactTestInstance {
  const elements = renderer.root.findAll(({ props }) =>
    props.accessibilityLabel !== undefined && (props.onPress || props.onPressIn) &&
    (typeof label === 'string' ? props.accessibilityLabel === label
      : label.test(props.accessibilityLabel)));
  if (elements.length === 0) {
    throw new Error(`Nothing can be pressed with the description ${label}.`);
  }
  return elements[elements.length - 1];
}

export async function press(label: string | RegExp): Promise<void> {
  const { props } = find(label);
  await act(async () => {
    props.onPressIn?.();
    props.onPress?.();
  });
  await wait(50);
}

/** Native views, which are the ones without any component. */
export const findHosts = (predicate: (element: ReactTestInstance) => boolean) =>
  renderer.root.findAll(element => typeof element.type === 'string' && predicate(element));

/** All the texts displayed. */
export const getTexts = (): string => JSON.stringify(renderer.toJSON());

/** Touch the scene of a dialog, which is not a button. */
export async function pressDialog(): Promise<void> {
  const [scene] = renderer.root.findAll(({ props }) => props.testID === 'dialog' && props.onPress);
  await act(async () => scene.props.onPress());
}
