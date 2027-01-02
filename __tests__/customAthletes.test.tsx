/** Athletes created by the user. */
import { act } from 'react-test-renderer';

import { ROUTER } from '../src/app/router';
import {
  chooseCustomAthlete, cleanName, CustomAthlete, customizeAthlete, MAX_CUSTOM_ATHLETES,
} from '../src/engine/customAthletes';
import { Game } from '../src/engine/game';
import { generateAthlete } from '../src/engine/generation';
import { range } from '../src/engine/math';
import { launchNewPhase } from '../src/engine/phases';
import { USER_DATA } from '../src/engine/userData';
import { TEXT } from '../src/i18n/text';
import { chooseFeatures, generateAppearance } from '../src/portraits/features';
import { closeApp, createGame, findAll, goTo, openApp, press } from './helpers/interface';

const createCustom = (id = 'a'): CustomAthlete => ({
  id, first_name: 'Ada', name: 'Lovelace', gender: 'female',
  appearance: { ...generateAppearance(id, 'female'), haircut: 'mohawk', beard: 'full' },
});

afterEach(() => { USER_DATA.customAthletes = []; });

test('the names only contain letters', () => {
  expect(cleanName("  Jean-René  d'É$[NAME]1")).toBe("Jean-René d'ÉN");
  expect(cleanName('🏅')).toBe('');
});

test('the face is the one chosen by the user, even after a save', () => {
  const custom = createCustom();
  const game = createGame();
  const [athlete] = game.recrutableAthletes;
  customizeAthlete(athlete, custom);
  custom.appearance.haircut = 'bald';
  const loaded = new Game(JSON.parse(JSON.stringify(game.export()))).recrutableAthletes[0];
  expect(loaded.fullName).toBe('Ada Lovelace');
  const features = chooseFeatures(loaded.id, loaded.gender, 25, loaded.appearance);
  expect(features).toMatchObject({ haircut: 'mohawk', beard: 'full', hasHeadband: false });
  // Nobody escapes the gray hair
  expect(chooseFeatures(loaded.id, loaded.gender, 45, loaded.appearance).hairColor)
    .not.toBe(features.hairColor);
});

describe('recruitment', () => {
  test('a custom athlete ends up coming, only once', () => {
    USER_DATA.customAthletes = [createCustom()];
    const game = createGame({ money: 1e8, sports_complex: { current_level: 5 } });
    const getCustom = () => game.recrutableAthletes.filter(({ customId }) => customId === 'a');
    for (let index = 0; index < 200 && getCustom().length === 0; index += 1) {
      launchNewPhase(game);
    }
    expect(getCustom()).toHaveLength(1);
    game.recruitAthlete(getCustom()[0]);
    range(60).forEach(() => {
      launchNewPhase(game);
      expect(getCustom()).toEqual([]);
    });
  });

  test('a refused athlete does not come back, but a forgotten one can', () => {
    const game = createGame();
    const isPossible = () => range(200).some(
      () => chooseCustomAthlete(game, [createCustom()]) !== undefined);
    const athlete = generateAthlete(game);
    customizeAthlete(athlete, createCustom());
    game.recrutableAthletes.push(athlete);
    expect(isPossible()).toBe(false);
    game.recrutableAthletes.pop();
    expect(isPossible()).toBe(true);
    game.refuseAthlete(athlete);
    expect(isPossible()).toBe(false);
  });
});

describe('screens', () => {
  afterEach(closeApp);
  const write = async (label: string, text: string) => {
    const [field] = findAll(label).filter(({ props }) => props.onChangeText !== undefined);
    await act(async () => field.props.onChangeText(text));
  };

  test('an athlete is created, changed, then deleted', async () => {
    await openApp(createGame());
    const { custom_athletes: texts, accessibility, popup } = TEXT.data;
    await goTo('home');
    await press(texts.title);
    await press(texts.create);
    // The names are missing
    await press(texts.save);
    expect(ROUTER.current.id).toBe('custom_editor');
    await write(texts.first_name, 'Ada');
    await write(texts.name, 'Lovelace ');
    await press(texts.tabs.hair);
    await press(`${texts.features.haircut}, ${accessibility.next}`);
    await press(texts.save);
    expect(ROUTER.current.id).toBe('custom_athletes');
    expect(USER_DATA.customAthletes).toMatchObject([{ first_name: 'Ada', name: 'Lovelace' }]);

    await press(texts.edit);
    await press(texts.genders[USER_DATA.customAthletes[0].gender === 'male' ? 'female' : 'male']);
    // The changes are not saved, thus the user has to confirm
    await press(accessibility.back);
    await press(popup.yes);
    expect(ROUTER.current.id).toBe('custom_athletes');
    await press(`${accessibility.delete}, Ada Lovelace`);
    await press(popup.yes);
    expect(USER_DATA.customAthletes).toEqual([]);
  });
});

test('the number of custom athletes is limited, and they are saved', () => {
  range(MAX_CUSTOM_ATHLETES + 2).forEach(
    index => USER_DATA.saveCustomAthlete(createCustom(String(index))));
  expect(USER_DATA.customAthletes).toHaveLength(MAX_CUSTOM_ATHLETES);
  expect(USER_DATA.export().custom_athletes).toHaveLength(MAX_CUSTOM_ATHLETES);
});
