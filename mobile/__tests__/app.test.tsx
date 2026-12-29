import React from 'react';
import { AccessibilityInfo } from 'react-native';
import ReactTestRenderer, { ReactTestInstance, act } from 'react-test-renderer';

import { AthleteCard, describeAthlete } from '../src/components/AthleteCard';
import { SortKey, getRank, sortAthletes } from '../src/game/skills';
import team from '../src/generated/team.json';
import { ICONS } from '../src/generated/images';
import {
  LanguageProvider,
  formatShortMoney,
  getTexts,
  protectPunctuation,
} from '../src/i18n';
import { DialogScreen, getPortrait } from '../src/screens/DialogScreen';
import App from '../src/App';

jest.mock('react-native-safe-area-context', () => ({
  SafeAreaProvider: ({ children }: { children: React.ReactNode }) => children,
  useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }),
}));

let renderer: ReactTestRenderer.ReactTestRenderer;

async function render(element: React.ReactElement) {
  await act(async () => {
    renderer = ReactTestRenderer.create(element);
  });
}

function getButtons(): ReactTestInstance[] {
  return renderer.root.findAll(({ props }) => props.onPress !== undefined && 'style' in props);
}

function getButton(label: string): ReactTestInstance {
  return getButtons().find(button => button.props.accessibilityLabel === label)!;
}

async function press(button: ReactTestInstance) {
  await act(async () => button.props.onPress());
}

beforeEach(() => {
  jest.useFakeTimers();
  jest.spyOn(AccessibilityInfo, 'isScreenReaderEnabled').mockResolvedValue(false);
});

afterEach(async () => {
  await act(async () => renderer?.unmount());
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe('rules shared with the Kivy version', () => {
  test('ranks', () => {
    expect(getRank(0)).toEqual({ rank: 'H', level: 0 });
    expect(getRank(47)).toEqual({ rank: 'D', level: 7 });
    expect(getRank(500)).toEqual({ rank: 'S', level: 10 });
  });

  test('amounts are rounded down', () => {
    expect(formatShortMoney(9499, 'french')).toBe('9,4\u00a0k');
    expect(formatShortMoney(9499, 'english')).toBe('9.4\u00a0k');
    expect(formatShortMoney(123456, 'french')).toBe('123\u00a0k');
    expect(formatShortMoney(500, 'french')).toBe('500');
    expect(protectPunctuation('Quoi ? 5 %')).toBe('Quoi\u00a0? 5\u00a0%');
  });

  test('sort does not modify the team', () => {
    const copy = [...team];
    for (const key of ['level', 'fatigue', 'salary', 'reputation'] as SortKey[]) {
      expect(sortAthletes(team, key)).toHaveLength(team.length);
    }
    const values = sortAthletes(team, 'salary').map(athlete => athlete.salary);
    expect(values).toEqual([...values].sort((a, b) => b - a));
    expect(team).toEqual(copy);
  });
});

test.each(['french', 'english'] as const)('every line of the story has a portrait: %s', language => {
  const { dialogs, characters } = getTexts(language);
  for (const frames of Object.values(dialogs)) {
    for (const frame of frames.filter(({ character }) => character !== undefined)) {
      expect(getPortrait(frame)).toBeDefined();
      expect(characters[frame.character]).toBeDefined();
    }
  }
});

describe('screen readers', () => {
  test('an athlete is described by one sentence, without any missing text', async () => {
    const texts = getTexts('french');
    for (const athlete of team) {
      const description = describeAthlete(athlete, texts);
      expect(description).toContain(athlete.name);
      expect(description).toMatch(/rang [A-S], niveau \d+ sur 10/);
      expect(description).not.toMatch(/undefined|[@€]/);
      expect(ICONS[`sports/${athlete.mainSport}`]).toBeDefined();
    }
    await render(
      <LanguageProvider>
        <AthleteCard athlete={team[0]} />
      </LanguageProvider>,
    );
    expect(renderer.root.findAllByProps({ accessible: true }).length).toBeGreaterThan(0);
  });

  test('every button has a name', async () => {
    await render(<App />);
    const open = [() => press(getButton('Équipe')), () => press(getButton('Retour'))];
    for (const goOn of [...open, () => press(getButton('Jouer'))]) {
      expect(getButtons().length).toBeGreaterThan(0);
      for (const button of getButtons().filter(({ props }) => !('label' in props))) {
        expect(button.props.accessibilityLabel).toBeTruthy();
        expect(button.props.accessibilityRole).toBeTruthy();
      }
      await goOn();
    }
  });

  test('the whole line is displayed and announced at once', async () => {
    jest.spyOn(AccessibilityInfo, 'isScreenReaderEnabled').mockResolvedValue(true);
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockReturnValue();
    const onEnd = jest.fn();
    await render(
      <LanguageProvider>
        <DialogScreen dialogId="hector_fatigue" onEnd={onEnd} />
      </LanguageProvider>,
    );
    const { dialogs } = getTexts('french');
    // One touch by line is enough
    for (let index = 0; index < dialogs.hector_fatigue.length; index++) {
      expect(onEnd).not.toHaveBeenCalled();
      await press(renderer.root.findAllByProps({ testID: 'dialog' })[0]);
    }
    expect(onEnd).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledTimes(dialogs.hector_fatigue.length);
  });
});

test('the first touch displays the end of the text, and the second one the next line', async () => {
  await render(
    <LanguageProvider>
      <DialogScreen dialogId="introduction" onEnd={jest.fn()} />
    </LanguageProvider>,
  );
  const getDialog = () => renderer.root.findAllByProps({ testID: 'dialog' })[0];
  const first = getDialog().props.accessibilityLabel;
  await press(getDialog());
  expect(getDialog().props.accessibilityLabel).toBe(first);
  await press(getDialog());
  expect(getDialog().props.accessibilityLabel).not.toBe(first);
});
