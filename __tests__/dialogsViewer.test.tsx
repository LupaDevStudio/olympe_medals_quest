/** Temporary menu used to read all the dialogs. */
import { act } from 'react-test-renderer';

import { OVERLAYS } from '../src/app/overlays';
import { ROUTER } from '../src/app/router';
import { DILEMMAS, EVENTS, EventType } from '../src/engine/data';
import { getDilemmaDialog } from '../src/engine/dilemmas';
import { USER_DATA } from '../src/engine/userData';
import { TEXT } from '../src/i18n/text';
import { getDialogFrames } from '../src/screens/dialog/frames';
import {
  getDilemmaConditions, getEventConditions, getTitle,
} from '../src/screens/viewer/conditions';
import { getGameOfYear } from '../src/screens/viewer/previewGame';
import { closeApp, getTexts, goTo, openApp, press, pressDialog, wait } from './helpers/interface';

const events = Object.keys(EVENTS).flatMap(
  type => Object.keys(EVENTS[type as EventType]).map((id): [EventType, string] => [type as EventType, id]));
const dilemmas = Object.entries(DILEMMAS).flatMap(([id, { choices }]) => [
  getDilemmaDialog(id), ...choices.flatMap((choice, index) => [
    getDilemmaDialog(id, index),
    ...choice.probability === undefined ? [] : [getDilemmaDialog(id, index, false)]])]);

test('all the dialogs can be read, without any missing word', () => {
  const ids = [...events.map(([, id]) => id), ...dilemmas];
  expect([...ids].sort()).toEqual(Object.keys(TEXT.dialogs).sort());
  const game = getGameOfYear(9);
  expect(game.sportsComplex.level).toBe(2);
  for (const id of ids) {
    const frames = getDialogFrames(game, id, 'Name');
    expect(frames).toHaveLength(TEXT.dialogs[id].length);
    expect(JSON.stringify(frames.map(({ text }) => text))).not.toMatch(/\[[A-Z]|undefined/);
  }
});

test('each dialog has a title and understandable conditions', () => {
  const cards = [
    ...events.map(([type, id]) => ({ title: getTitle(id), id, lines: getEventConditions(type, id) })),
    ...Object.keys(DILEMMAS).map(id => ({
      title: getTitle(getDilemmaDialog(id)), id, lines: getDilemmaConditions(id) }))];
  for (const { title, id, lines } of cards) {
    expect(title).not.toContain('_');
    expect(id && lines.length).toBeGreaterThan(0);
    expect(lines.join('\n')).not.toMatch(/_|undefined|NaN|\[|\{/);
  }
});

test('a dialog is read without any game, then the menu is displayed again', async () => {
  await openApp(null);
  const save = jest.spyOn(USER_DATA, 'save');
  await press('Relecture des dialogues');
  await press('Année 3 (5)');
  await press('Lire');
  expect(ROUTER.current).toMatchObject({
    id: 'dialog', params: { dialogId: 'olympe_new_funds' } });
  await press(TEXT.data.accessibility.skip);
  expect(ROUTER.current.id).toBe('dialogs_viewer');
  expect(getTexts()).toContain(getTitle('olympe_new_funds'));
  await press('Décisions');
  await press('Lire');
  expect(ROUTER.current).toMatchObject({
    params: { dialogId: getDilemmaDialog(Object.keys(DILEMMAS).at(-1)!) } });
  await act(async () => ROUTER.goBack());
  expect(save).not.toHaveBeenCalled();
  expect(USER_DATA.listGames).toHaveLength(0);
  expect(USER_DATA.seenDialogs).toHaveLength(0);
  await closeApp();
});

test('the scenes showing an athlete are read until the end', async () => {
  const ids = Object.keys(TEXT.dialogs).filter(
    id => TEXT.dialogs[id].some(({ mode }) => mode === 'card'));
  expect(ids.length).toBeGreaterThan(0);
  await openApp(null);
  // The language is asked at the first launch
  await act(async () => OVERLAYS.closeAll());
  for (const dialogId of ids) {
    await goTo('dialogs_viewer');
    await goTo('dialog', {
      dialogId, athleteName: 'Name', nextScreen: 'home', previewGame: getGameOfYear(3) });
    let hasCard = false;
    for (let step = 0; step < 200 && ROUTER.current.id === 'dialog'; step += 1) {
      const { top } = OVERLAYS;
      hasCard = hasCard || top !== undefined;
      if (top === undefined) {
        await pressDialog();
      } else {
        await press(TEXT.data.popup.close);
      }
      await wait(1000);
    }
    expect(hasCard).toBe(true);
    expect(ROUTER.current.id).toBe('dialogs_viewer');
  }
  await closeApp();
});
