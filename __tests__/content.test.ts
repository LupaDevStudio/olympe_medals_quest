/** Consistency of the texts, of the dialogs and of the images. */
import dialogsEnglish from '../resources/languages/dialogs_english.json';
import dialogsFrench from '../resources/languages/dialogs_french.json';
import english from '../resources/languages/english.json';
import french from '../resources/languages/french.json';
import { CHARACTERS, ICONS } from '../src/assets/images';
import { VOICES } from '../src/assets/sounds';
import { ACTIVITIES } from '../src/engine/activities';
import { DILEMMAS, EVENTS, SPORTS, SPORTS_IDS } from '../src/engine/data';
import { getDilemmaDialog } from '../src/engine/dilemmas';
import { EXPLANATIONS } from '../src/engine/guides';
import { getRank } from '../src/engine/skills';
import { getDialogCharacter } from '../src/engine/tasks';
import { DialogFrame, TEXT } from '../src/i18n/text';
import { getBackground } from '../src/components/Background';
import { getCharacterImage, splitThoughts } from '../src/screens/dialog/frames';

type Dialogs = Record<string, DialogFrame[]>;
const DIALOGS: Record<string, Dialogs> = {
  french: dialogsFrench as unknown as Dialogs, english: dialogsEnglish as unknown as Dialogs,
};
const ALL_FRAMES = Object.values(DIALOGS).flatMap(dialogs => Object.values(dialogs).flat());
const CODES = [
  '[THE_NEIGHBOUR_1]', '[THE_NEIGHBOUR_2]', '[THE_OFFICIAL_SPORT_CAPITALIZE]',
  '[THE_LAST_SPORT]', '[THE_NEW_SPORT]', '[THE_NEW_SPORT_CAPITALIZE]', '[A_NEW_SPORT]',
  '[SKILL_NEW_SPORT]', '[NAME_ATHLETE]', '[THE_SPORT_LEVEL_2]', '[THE_ORIGIN_1]', '[THE_ORIGIN_2]'];

function getAllKeys(content: object, prefix = ''): string[] {
  return Object.entries(content).flatMap(([key, value]) => [
    prefix + key,
    ...typeof value === 'object' && !Array.isArray(value) ? getAllKeys(value, `${prefix}${key}/`) : [],
  ]).sort();
}

test('the texts exist in all the languages', () => {
  // The names of the difficulties are the keys of this dictionary
  const getKeys = (texts: object) => getAllKeys({ ...texts, difficulty: {} });
  expect(getKeys(french)).toEqual(getKeys(english));
});

test('the dialogs are the same in all the languages', () => {
  expect(Object.keys(dialogsFrench).sort()).toEqual(Object.keys(dialogsEnglish).sort());
  const getStructure = (dialogs: Dialogs) => Object.entries(dialogs).sort().map(
    ([id, frames]) => [id, frames.map(({ character, enters }) => [character, enters])]);
  expect(getStructure(DIALOGS.french)).toEqual(getStructure(DIALOGS.english));
});

test('only the known codes are replaced in the dialogs', () => {
  const codes = ALL_FRAMES.flatMap(({ text = '' }) => text.match(/\[\w+\]/g) ?? []);
  expect(codes.filter(code => !CODES.includes(code))).toEqual([]);
});

test('the money is written with its symbol', () => {
  expect(ALL_FRAMES.filter(({ text = '' }) => /\belys\b/i.test(text))).toEqual([]);
});

test('only Phil is thinking', () => {
  for (const { text = '', character } of ALL_FRAMES.filter(frame => frame.text?.includes('('))) {
    expect(['phil', 'phil_coach']).toContain(character);
    expect(text.split('(').length).toBe(text.split(')').length);
  }
  expect(splitThoughts('Yes. (No.) Sure!')).toEqual([
    { text: 'Yes. ', isThought: false }, { text: '(No.)', isThought: true },
    { text: ' Sure!', isThought: false }]);
});

test('Phil is always already in the room', () => {
  const newCharacters = ALL_FRAMES.filter(frame => frame.enters).map(frame => frame.character);
  expect(newCharacters).not.toContain('phil');
  expect(newCharacters).not.toContain('phil_coach');
});

test('the events and the dilemmas have a dialog', () => {
  const ids = Object.values(EVENTS).flatMap(events => Object.keys(events));
  const dilemmasIds = Object.entries(DILEMMAS).flatMap(([id, { choices }]) =>
    [getDilemmaDialog(id), ...choices.map((_, index) => getDilemmaDialog(id, index))]);
  expect([...ids, ...dilemmasIds].filter(id => !(id in dialogsFrench))).toEqual([]);
});

test('the images and the voices of the dialogs exist', () => {
  for (const frame of ALL_FRAMES) {
    if (frame.background !== 'sports_complex') {
      expect(getBackground(frame.background)).toBeDefined();
    }
    if (frame.character !== undefined) {
      expect(getCharacterImage(frame).source).toBeDefined();
      expect(VOICES[TEXT.characters[frame.character].voice]).toBeDefined();
    }
  }
  for (const { character } of Object.values(EXPLANATIONS)) {
    expect(CHARACTERS[`${character}/neutral`]).toBeDefined();
  }
});

test('the guides have a message', () => {
  const ids = Object.values(EXPLANATIONS).flatMap(({ steps }) => steps.map(([id]) => id));
  expect(ids.filter(id => !(id in french.guides))).toEqual([]);
});

test('the sports and the activities have a name and an icon', () => {
  expect(SPORTS_IDS.slice().sort()).toEqual(Object.keys(french.sports).sort());
  expect(SPORTS_IDS.filter(id => ICONS[`sports/${id}`] === undefined)).toEqual([]);
  expect(Object.values(SPORTS).every(({ stats }) => stats.length > 0)).toBe(true);
  for (const { category } of Object.values(ACTIVITIES)) {
    expect(category in french.activity_categories).toBe(true);
    expect(ICONS[`categories/${category}`]).toBeDefined();
  }
});

test('the descriptions of the jobs give the rank which is really required', () => {
  const jobs = Object.values(ACTIVITIES).filter(
    ({ category, condition }) => category === 'job' && condition !== null);
  expect(jobs).toHaveLength(6);
  for (const { id, condition } of jobs) {
    const { rank } = getRank(condition!);
    expect(french.activities[id as keyof typeof french.activities].description)
      .toContain(`à partir du rang ${rank} en`);
    expect(english.activities[id as keyof typeof english.activities].description)
      .toContain(`from rank ${rank} in`);
  }
});

test('the seasonal competitions are the last category, so that the other ones do not move', () => {
  for (const { activity_categories: categories } of [french, english]) {
    expect(Object.keys(categories).at(-1)).toBe('competition');
    expect(Object.keys(categories)).toEqual(Object.keys(french.activity_categories));
  }
});

test('the characters waiting for the user take part in the dialogs, and are never Phil', () => {
  // The introduction begins without any notification
  const ids = Object.values(EVENTS).flatMap(events => Object.keys(events))
    .filter(id => id !== 'introduction');
  for (const id of ids) {
    expect(DIALOGS.french[id].map(({ character }) => character)).toContain(getDialogCharacter(id));
  }
  const characters = [
    ...ids.map(getDialogCharacter), ...Object.values(DILEMMAS).map(({ character }) => character)];
  expect(characters.filter(character => character.startsWith('phil'))).toEqual([]);
});
