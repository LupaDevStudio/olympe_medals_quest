/** Consistency of the texts, of the dialogs and of the images. */
import credits from '../licenses/credits.json';
import { CHARACTERS, ICONS } from '../src/assets/images';
import { DIALOG_SOUNDS, VOICES } from '../src/assets/sounds';
import { ACTIVITIES } from '../src/engine/activities';
import {
  DILEMMAS, EVENTS, GameEvent, ROOMS, SPORTS, SPORTS_IDS,
} from '../src/engine/data';
import { getDilemmaDialog } from '../src/engine/dilemmas';
import { EXPLANATIONS } from '../src/engine/guides';
import { getRank } from '../src/engine/skills';
import { Game } from '../src/engine/game';
import {
  getDialogCharacter, getWaitingCharacter, getWaitingCharacterName, isCharacterKnown,
} from '../src/engine/tasks';
import { DialogFrame, getContent, Language, LANGUAGES, TEXT } from '../src/i18n/text';
import { getBackground } from '../src/components/Background';
import { getCharacterImage, splitThoughts } from '../src/screens/dialog/frames';

type Dialogs = Record<string, DialogFrame[]>;
const LANGUAGES_IDS = Object.keys(LANGUAGES) as Language[];
const TRANSLATIONS = LANGUAGES_IDS.filter(language => language !== 'french');
const { data: french, dialogs: dialogsFrench } = getContent('french');
const ALL_FRAMES = LANGUAGES_IDS.flatMap(
  language => Object.values(getContent(language).dialogs).flat());
/** Codes of a text, whatever their order, and without the difference of the capital letters. */
const getCodes = (text = '') =>
  [...new Set(text.match(/\[\w+\]|[@€]/g))].map(code => code.replace('_CAPITALIZE', '')).sort();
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

test.each(TRANSLATIONS)('the texts exist in %s', language => {
  // The names of the difficulties are the keys of this dictionary
  const getKeys = (texts: object) => getAllKeys({ ...texts, difficulty: {} });
  const { data, characters } = getContent(language);
  expect(getKeys(data)).toEqual(getKeys(french));
  expect(getKeys(characters)).toEqual(getKeys(getContent('french').characters));
});

test.each(TRANSLATIONS)('the texts have the same codes in %s', language => {
  const checkCodes = (texts: any, reference: any, path: string) => {
    if (typeof reference === 'string') {
      expect([path, getCodes(texts)]).toEqual([path, getCodes(reference)]);
    } else {
      expect(Object.keys(texts)).toHaveLength(Object.keys(reference).length);
      Object.keys(reference).forEach(key => checkCodes(texts[key], reference[key], `${path}/${key}`));
    }
  };
  // The first position is entirely written in some languages
  const removeExceptions = (texts: object) => ({ ...texts, difficulty: {}, competition_event: {} });
  checkCodes(removeExceptions(getContent(language).data), removeExceptions(french), '');
});

test.each(TRANSLATIONS)('the dialogs are the same in %s', language => {
  const getStructure = (dialogs: Dialogs) => Object.entries(dialogs).sort().map(
    ([id, frames]) => [id, frames.map(({ text, ...frame }) => [frame, getCodes(text)])]);
  expect(getStructure(getContent(language).dialogs)).toEqual(getStructure(dialogsFrench));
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

test('the sounds of the dialogs exist, are in all the languages and have an author', () => {
  const getSounds = (dialogs: Record<string, DialogFrame[]>) => Object.entries(dialogs).flatMap(
    ([id, frames]) => frames.flatMap(({ sound }, index) => sound === undefined ? [] : [{ id, index, sound }]));
  const sounds = getSounds(dialogsFrench);
  for (const language of TRANSLATIONS) {
    expect(getSounds(getContent(language).dialogs)).toEqual(sounds);
  }
  const used = new Set(sounds.map(({ sound }) => sound));
  expect([...used].filter(sound => !(sound in DIALOG_SOUNDS))).toEqual([]);
  expect(Object.keys(credits.sounds).filter(sound => !used.has(sound))).toEqual([]);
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
    for (const language of LANGUAGES_IDS) {
      expect(getContent(language).data.activities[id].description).toMatch(new RegExp(`\\b${rank}\\b`));
    }
    expect(french.activities[id].description).toContain(`à partir du rang ${rank} en`);
  }
});

test('the seasonal competitions are the last category, so that the other ones do not move', () => {
  for (const language of LANGUAGES_IDS) {
    const { activity_categories: categories } = getContent(language).data;
    expect(Object.keys(categories).at(-1)).toBe('competition');
    expect(Object.keys(categories)).toEqual(Object.keys(french.activity_categories));
  }
});

test('the character waiting for the user is the first one who talks to Phil', () => {
  // The introduction begins without any notification
  const ids = Object.values(EVENTS).flatMap(events => Object.keys(events))
    .filter(id => id !== 'introduction');
  const speakers = [
    ...ids.map(id => [id, getDialogCharacter(id)]),
    ...Object.entries(DILEMMAS).map(([id, { character }]) => [`dilemma_${id}`, character])];
  for (const [id, speaker] of speakers) {
    const first = dialogsFrench[id].find(
      ({ character }) => character !== undefined && !character.startsWith('phil'));
    expect([id, first?.character]).toEqual([id, speaker]);
  }
});

/** All the dialogs which can be played, with their conditions. */
const SCENES = [
  ...Object.values(EVENTS).flatMap(events => Object.entries(events).map(
    ([id, event]) => ({ id, ids: [id], ...event }))),
  ...Object.entries(DILEMMAS).map(([id, { conditions, choices }]): GameEvent & { id: string; ids: string[] } => ({
    id, conditions, ids: [getDilemmaDialog(id), ...choices.flatMap((_, index) =>
      [getDilemmaDialog(id, index), getDilemmaDialog(id, index, false)])] }))];
const getFrames = (ids: string[]) => ids.flatMap(id => dialogsFrench[id] ?? []);

test('a scene taking place in a room waits for this room', () => {
  const rooms = Object.keys(ROOMS);
  for (const { id, ids, conditions = {} } of SCENES) {
    const places = getFrames(ids).map(({ background = '' }) =>
      background.startsWith('canteen') ? 'canteen' : background).filter(place => rooms.includes(place));
    for (const place of places) {
      expect([id, conditions.min_room_level?.[0]]).toEqual([id, place]);
    }
  }
});

test('the characters of a scene have already been met', () => {
  // Nothing can prevent these ones from coming before the fifth year
  const ALWAYS = [
    'phil', 'phil_coach', 'olympe', 'hector', 'simon', 'narcisse', 'journalist', 'atlas', 'clerk',
    'inspector', 'icarus'];
  const getKnown = (id: string): string[] => {
    const { year = 5, trimester = 1, conditions = {}, effects = {} } = SCENES.find(scene => scene.id === id)!;
    const previous = conditions.seen_dialog ?? conditions.years_since_dialog?.[0];
    const known = [
      ...conditions.unlocked_characters ?? [], ...effects.unlocked_characters ?? [],
      ...previous === undefined ? [] : getKnown(previous)];
    // Ariane comes at the end of the fifth year, before Diana
    return 4 * year + trimester >= 23 || known.includes('diana') ? [...known, 'ariane'] : known;
  };
  for (const { id, ids } of SCENES) {
    const known = [...ALWAYS, ...getKnown(id)];
    // Some lines are only said by the characters already met
    const unknown = getFrames(ids).filter(frame => frame.requires_character === undefined)
      .map(({ character }) => character!)
      .filter(character => character !== undefined && !known.includes(character));
    expect([id, ...new Set(unknown)]).toEqual([id]);
  }
});

test('a scene with the name of an athlete waits for somebody in the team', () => {
  for (const { id, ids, year = 5, conditions = {} } of SCENES) {
    // The first athlete does not leave the team before the fifth year
    if (year < 5 || !getFrames(ids).some(({ text }) => text?.includes('[NAME_ATHLETE]'))) {
      continue;
    }
    const hasAthlete = ['min_number_athletes', 'min_age', 'performed_activities'].some(
      name => name in conditions);
    expect([id, hasAthlete]).toEqual([id, true]);
  }
});

test('a character is hidden until they have said their name', () => {
  const game = new Game();
  game.notificationsList = ['hector_inspector'];
  expect(getWaitingCharacter(game)).toBe('inspector');
  expect(getWaitingCharacterName(game)).toBe('???');
  game.seenDialogs = ['introduction', 'hector_inspector'];
  expect(isCharacterKnown(game, 'inspector')).toBe(true);
  // The president of the FIGHT has been seen at the beginning of the story
  expect(isCharacterKnown(game, 'atlas')).toBe(true);
  expect(isCharacterKnown(game, 'ariane')).toBe(false);
});
