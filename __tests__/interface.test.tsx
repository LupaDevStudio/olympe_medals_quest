/** Display of the screens, and answers to the touches. */
import React from 'react';
import { BackHandler, StyleSheet, View } from 'react-native';
import { act, create, ReactTestRenderer } from 'react-test-renderer';

import { OVERLAYS } from '../src/app/overlays';
import { ROUTER, ScreenId } from '../src/app/router';
import { SESSION } from '../src/app/session';
import * as effects from '../src/audio/effects';
import { Button } from '../src/components/Button';
import { Icon } from '../src/components/Icon';
import { Money } from '../src/components/Money';
import type { Athlete } from '../src/engine/athlete';
import { SPONSORS } from '../src/engine/data';
import { startFight } from '../src/engine/fight';
import { generateAthlete } from '../src/engine/generation';
import { USER_DATA } from '../src/engine/userData';
import { getDarkBoxes, getMessageTop } from '../src/guides/geometry';
import { Language, LANGUAGES, TEXT } from '../src/i18n/text';
import { openMessage } from '../src/popups';
import { getPortraitKey, PORTRAITS } from '../src/portraits/images';
import {
  closeApp, createGame, find, findAll, findHosts, getTexts, goTo, openApp, press, wait,
} from './helpers/interface';

const playEffect = jest.spyOn(effects, 'playEffect').mockImplementation(() => {});
beforeEach(() => playEffect.mockClear());

describe('buttons', () => {
  let button: ReactTestRenderer;
  const onPress = jest.fn();
  const display = async (isDisabled: boolean) => {
    onPress.mockClear();
    await act(async () => {
      button = create(
        <Button label="Play" width={100} height={40} isDisabled={isDisabled} onPress={onPress} />);
    });
  };
  const getPressable = () => button.root.find(
    ({ props, type }) => typeof type !== 'string' && props.android_disableSound === true &&
      typeof props.children === 'function');
  /** Position of the face of the button. */
  const getFace = (pressed: boolean) => {
    const layers = getPressable().props.children({ pressed }).props.children;
    return layers[1].props.style[0].top;
  };

  test('it goes down when it is pressed', async () => {
    await display(false);
    expect(getFace(true)).toBeGreaterThan(getFace(false));
  });

  test('the action begins when the finger is released, with a sound', async () => {
    await display(false);
    const { props } = getPressable();
    props.onPressIn();
    expect(onPress).not.toHaveBeenCalled();
    expect(playEffect).not.toHaveBeenCalled();
    props.onPress();
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(playEffect).toHaveBeenCalledWith('click');
  });

  test('a disabled button does not move, and refuses with another sound', async () => {
    await display(true);
    const { props } = getPressable();
    expect(getFace(true)).toBe(getFace(false));
    props.onPressIn();
    props.onPress();
    expect(onPress).not.toHaveBeenCalled();
    expect(playEffect.mock.calls).toEqual([['refused']]);
    expect(props.accessibilityState).toEqual({ disabled: true });
  });
});

test('the coin always has the same size', async () => {
  let money: ReactTestRenderer;
  await act(async () => {
    money = create(<View>{[20, 33, 75].map(height => <Money key={height} amount={1200} height={height} />)}</View>);
  });
  const sizes = money!.root.findAllByType(Icon).map(({ props }) => props.size);
  expect(sizes).toHaveLength(3);
  expect(new Set(sizes).size).toBe(1);
});

describe('screens', () => {
  afterEach(closeApp);

  const SCREENS: ScreenId[] = [
    'home', 'settings', 'tutorial', 'achievements', 'custom_athletes', 'custom_editor', 'save',
    'game', 'team', 'recruit', 'distribution', 'planification', 'sports_complex', 'sports_menu',
    'medals', 'objectives', 'sponsors', 'competition_inscriptions', 'season_inscriptions'];

  test.each(Object.keys(LANGUAGES) as Language[])('all of them are displayed in %s', async language => {
    await openApp();
    await act(async () => TEXT.changeLanguage(language));
    for (const id of SCREENS) {
      await goTo(id);
      expect(ROUTER.current.id).toBe(id);
      expect(getTexts()).not.toMatch(/undefined|NaN|\[object/);
    }
    const [athlete] = SESSION.game.team;
    await goTo('athlete', { athlete });
    await goTo('schedule', { athlete });
    await goTo('credits', { mode: 'normal' });
    TEXT.changeLanguage('english');
  });

  test('the back button of the phone', async () => {
    const pressBack = () => act(async () => (BackHandler as any).mockPressBack());
    await openApp();
    await goTo('team');
    await pressBack();
    expect(ROUTER.current.id).toBe('game');
    // It closes the popups without confirming anything
    const { money } = SESSION.game;
    await goTo('recruit');
    await press(SESSION.game.recrutableAthletes[0].fullName);
    await act(async () => {
      OVERLAYS.open({ render: () => <View />, onBack: overlay => { overlay.close(); } });
    });
    await pressBack();
    expect(OVERLAYS.list).toHaveLength(0);
    expect(ROUTER.current.id).toBe('recruit');
    expect(SESSION.game.money).toBe(money);
  });

  test('the athletes of the team are filtered by state', async () => {
    const game = createGame();
    game.team.push(generateAthlete(game));
    const [hurt, tired, ...fit] = game.team;
    hurt.makeUnavailable('illness_flu', 2);
    tired.fatigue = 1;
    await openApp(game);
    await goTo('team');
    const isDisplayed = ({ fullName }: Athlete) =>
      findAll(new RegExp(`^${fullName}\\.`)).length > 0;
    expect(game.team.every(isDisplayed)).toBe(true);
    await press(new RegExp(`^${TEXT.data.plannings.groups.hurt}`));
    expect(game.team.filter(isDisplayed)).toEqual([hurt]);
    // The illness is displayed without opening the page of the athlete
    expect(getTexts()).toContain(TEXT.data.injuries.illness_flu);
    await press(new RegExp(`^${TEXT.data.plannings.groups.tired}`));
    expect(game.team.filter(isDisplayed)).toEqual([tired]);
    await press(new RegExp(`^${TEXT.data.plannings.groups.fit}`));
    expect(game.team.filter(isDisplayed)).toEqual(fit);

    // The shortcut to the absent athletes does not change the filters chosen by the user
    await goTo('game');
    await press(new RegExp(TEXT.data.game.todo_hurt_help));
    expect(game.team.filter(isDisplayed)).toEqual([hurt]);
    await press(new RegExp(`^${hurt.fullName}\\.`));
    expect(ROUTER.current.id).toBe('athlete');
    await act(async () => ROUTER.goBack());
    expect(game.team.filter(isDisplayed)).toEqual([hurt]);
    await goTo('team');
    expect(game.team.filter(isDisplayed)).toEqual(fit);
  });

  test('the portraits are converted before the menus are opened', async () => {
    const game = createGame();
    await openApp(game);
    // The portraits of the previous tests may be waiting too
    for (let index = 0; index < 60 && PORTRAITS.getNext() !== null; index++) {
      await wait(200);
    }
    expect(PORTRAITS.getNext()).toBeNull();
    for (const { id, age, mood } of [...game.team, ...game.recrutableAthletes]) {
      expect(PORTRAITS.get(getPortraitKey(id, age, mood))).toBe('data:image/png;base64,image');
    }
  });

  test('an activity is chosen for the three months', async () => {
    await openApp();
    const [athlete] = SESSION.game.team;
    SESSION.game.unlockedActivities.push('vacation');
    await goTo('schedule', { athlete });
    await press(TEXT.data.schedule.change);
    await press(TEXT.data.activity_categories.break.name);
    await press(TEXT.data.schedule.three_times);
    expect(athlete.currentPlanning).toEqual(['vacation', 'vacation', 'vacation']);
    expect(OVERLAYS.list).toHaveLength(0);
  });

  test('the reward of a contract already accomplished is received immediately', async () => {
    const game = createGame();
    game.sponsorOffers = [{
      type: 'team_size', target: game.team.length, sponsor: Object.keys(SPONSORS)[0], duration: 4,
      advance: 100, bonus: 1000, penalty: 50, baseline: 0, done: false,
    }];
    game.contracts = [];
    game.objectives = [];
    game.pendingRewards = [];
    await openApp(game);
    await goTo('sponsors');
    const { objectives: texts, popup } = TEXT.data;
    const { money } = game;
    await press(texts.sign);
    await press(popup.yes);
    await press(texts.complete);
    expect(game.money).toBe(money + 1100);
    expect(game.contracts).toHaveLength(0);
  });

  test('a decision cannot be taken twice', async () => {
    await openApp();
    await goTo('team');
    const onConfirm = jest.fn();
    const { openQuestion } = require('../src/popups');
    await act(async () => openQuestion({ title: 'Buy', text: '?', onConfirm }));
    const { onPress } = find(TEXT.data.popup.yes).props;
    await act(async () => { onPress(); onPress(); });
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  test('a round of the FIGHT', async () => {
    const game = createGame({ trimester: 3 });
    game.toggleSelection(game.team[0].id, game.firstSport);
    startFight(game);
    await openApp(game);
    await goTo('competition_event');
    const { competition_event: texts } = TEXT.data;
    await press(texts.tactics.careful);
    for (let round = 1; round <= 3; round++) {
      await press(texts.play);
      expect(game.fightState[game.firstSport].rounds).toHaveLength(round);
    }
    await press(texts.results);
    expect(ROUTER.current.id).toBe('competition_results');
    await press(TEXT.data.general.continue);
    expect(ROUTER.current.id).toBe('game');
    expect(game.trimester).toBe(4);
  });

  test('a touch finishes the text of a dialog, then displays the next one', async () => {
    await openApp();
    await goTo('dialog', { dialogId: 'hector_recruit', nextScreen: 'game' });
    const frames = TEXT.dialogs.hector_recruit;
    const [first, second] = frames.map(({ text }) => text!);
    await press(first);
    expect(findAll(new RegExp(first.slice(0, 12).replace(/[^\w ]/g, '.'))).length).toBeGreaterThan(0);
    await press(first);
    expect(find(second)).toBeDefined();
  });

  test('the data are saved', async () => {
    await openApp();
    await wait(100);
    SESSION.game.money = 1234;
    await act(async () => SESSION.save());
    await wait(100);
    const { files } = require('@dr.pogodin/react-native-fs');
    const data = JSON.parse(files.get('/documents/data.json'));
    expect(data.game_1.money).toBe(1234);
    USER_DATA.load(data);
    expect(USER_DATA.games[1]!.team).toHaveLength(3);
  });

  test('the menu is hidden between two competitions', async () => {
    const game = createGame();
    const [athlete] = game.team;
    game.competitionResults = [1, 3].map(position => ({
      activity_id: `competition_national_${game.firstSport}_1`, athlete_id: athlete.id,
      performance: 0.5, rivals: Array(9).fill(0.4), position, money: 1000,
    }));
    await openApp(game);
    // The animations are above the menu, and opaque without any transition
    const getOpacities = () => findHosts(({ props }) => {
      const style = StyleSheet.flatten(props.style) as { opacity?: number; bottom?: number };
      return style?.opacity !== undefined && style.bottom === 0 && props.collapsable === false;
    }).map(({ props }) => (StyleSheet.flatten(props.style) as { opacity: number }).opacity);
    expect(OVERLAYS.list).toHaveLength(1);
    expect(getOpacities()).toEqual([1]);
    const first = OVERLAYS.top;
    await act(async () => { first!.onBack!(first!); });
    await act(async () => { first!.onBack!(first!); });
    expect(OVERLAYS.list).toHaveLength(1);
    expect(OVERLAYS.top).not.toBe(first);
    expect(getOpacities()).toEqual([1]);
  });

  test('the popups do not capture the touches of their lists', async () => {
    await openApp();
    await act(async () => { openMessage({ title: 'Report', text: 'Long text' }); });
    // Android would prevent the list from scrolling if one of its parents was the responder
    let { parent } = find(TEXT.data.popup.close);
    expect(parent).not.toBeNull();
    while (parent !== null) {
      expect(parent.props.onStartShouldSetResponder?.()).not.toBe(true);
      parent = parent.parent;
    }
  });

  test('opening a popup does not move the native views of the screen', async () => {
    await openApp();
    // Android stops displaying anything if the view of the layer only exists for some values
    const getLayers = () => findHosts(({ props }) =>
      'accessibilityElementsHidden' in props && props.pointerEvents === undefined);
    expect(getLayers().map(({ props }) => props.collapsable)).toEqual([false]);
    await act(async () => { OVERLAYS.open({ render: () => <View /> }); });
    expect(getLayers().map(({ props }) => props.collapsable)).toEqual([false, false]);
  });
});

describe('guides', () => {
  test('everything is dark except the holes', () => {
    const holes: [number, number, number, number][] = [[10, 20, 40, 50], [60, 30, 90, 70]];
    const boxes = getDarkBoxes(holes, 100, 200);
    const isInside = (list: number[][], x: number, y: number) => list.filter(
      ([left, top, right, bottom]) => x > left && x < right && y > top && y < bottom).length;
    for (let x = 0.5; x < 100; x += 3) {
      for (let y = 0.5; y < 200; y += 3) {
        expect(isInside(boxes, x, y)).toBe(isInside(holes, x, y) > 0 ? 0 : 1);
      }
    }
  });

  test('the message does not hide the element', () => {
    expect(getMessageTop([[0, 10, 50, 40]], 60, 400, 10)).toBe(50);
    expect(getMessageTop([[0, 340, 50, 390]], 60, 400, 10)).toBe(270);
  });
});
