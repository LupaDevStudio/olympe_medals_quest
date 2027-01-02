/** Preparation of the content of the dialogs. */
import talkingSpeed from '../../../resources/talking_speed.json';
import { CHARACTERS } from '../../assets/images';
import { EVENTS, SPORTS } from '../../engine/data';
import { getContinuation } from '../../engine/events';
import type { Game } from '../../engine/game';
import { DialogFrame, TEXT } from '../../i18n/text';

/** Number of letters displayed each second. */
const TALKING_SPEED = 35;
/** Only the main character is on the left. */
const LEFT_CHARACTER = 'phil';
/** Characters with the images of another one. */
const CHARACTERS_IMAGES: Record<string, string> = { journalist: 'ariane', phil_coach: 'phil' };
/** Expression used when a character does not have the image of the first one. */
const CLOSEST_EXPRESSIONS: Record<string, string> = {
  embarrassed: 'thinking', proud: 'happy', malicious: 'happy', delighted: 'happy', worry: 'sad',
  happy_clay: 'happy', embarrassed_clay: 'embarrassed', blushing: 'disinterested',
};

/** Replace the codes of a dialog, which depend on the game. */
function getReplacements(game: Game, athleteName: string): Record<string, string> {
  const { sports, stats } = TEXT.data;
  const firstSport = sports[game.firstSport];
  const theName = firstSport.the_name;
  const [firstStat] = SPORTS[game.firstSport].stats;
  const replacements: Record<string, string> = {
    '[THE_NEW_SPORT]': theName,
    '[THE_NEW_SPORT_CAPITALIZE]': theName[0].toUpperCase() + theName.slice(1),
    '[A_NEW_SPORT]': firstSport.a_name,
    '[SKILL_NEW_SPORT]': TEXT.lower(stats[firstStat]),
    '[THE_LAST_SPORT]': sports[game.unlockedSports[game.unlockedSports.length - 1]].the_name,
    '[NAME_ATHLETE]': athleteName,
  };
  // First sport of the second level, and the two sports it is made of
  const sportLevel2 = game.unlockedSports.find(id => SPORTS[id].category === 2);
  if (sportLevel2 !== undefined) {
    replacements['[THE_SPORT_LEVEL_2]'] = sports[sportLevel2].the_name;
    SPORTS[sportLevel2].requirements.forEach((id, index) => {
      replacements[`[THE_ORIGIN_${index + 1}]`] = sports[id].the_name;
    });
  }
  // First official sport which can be reached, and the two sports it is made of
  const officialSport = game.getAvailableOfficialSport();
  if (officialSport !== undefined) {
    const name = sports[officialSport].the_name;
    replacements['[THE_OFFICIAL_SPORT_CAPITALIZE]'] = name[0].toUpperCase() + name.slice(1);
    SPORTS[officialSport].requirements.forEach((id, index) => {
      replacements[`[THE_NEIGHBOUR_${index + 1}]`] = sports[id].the_name;
    });
  }
  return replacements;
}

/** Get the content of a dialog and of its continuation, which is always shown in the previews. */
export function getDialogFrames(
  game: Game, dialogId: string, athleteName: string, isPreview = false,
): DialogFrame[] {
  const replacements = getReplacements(game, athleteName);
  // Some frames comment the progress of the first athlete
  const hasProgress = Object.keys(game.getFirstAthleteProgress()).length > 0;
  const continuation = isPreview
    ? EVENTS.story[dialogId]?.continued_by : getContinuation(game, dialogId);
  return [dialogId, ...continuation === undefined ? [] : [continuation]]
    .flatMap(id => TEXT.dialogs[id])
    .filter(frame => hasProgress || !frame.requires_progress)
    .filter(({ requires_character: id }) => id === undefined || game.unlockedCharacters.includes(id))
    .map(frame => ({
      ...frame,
      text: Object.entries(replacements).reduce(
        (text, [code, value]) => text.split(code).join(value), frame.text ?? ''),
    }));
}

/** Image of a character, and its side on the screen. */
export function getCharacterImage(frame: DialogFrame) {
  const character = frame.character ?? '';
  const id = CHARACTERS_IMAGES[character] ?? character;
  const expression = frame.expression ?? 'neutral';
  return {
    source: CHARACTERS[`${id}/${expression}`] ??
      CHARACTERS[`${id}/${CLOSEST_EXPRESSIONS[expression]}`] ?? CHARACTERS[`${id}/neutral`],
    isLeft: id === LEFT_CHARACTER,
  };
}

/** Duration of a letter in seconds, which depends on the character and on the expression. */
export function getLetterDelay({ character = '', expression = 'neutral' }: DialogFrame): number {
  const characters = talkingSpeed.characters as Record<string, number>;
  const emotions = talkingSpeed.emotions as Record<string, number>;
  return 1 / TALKING_SPEED / (characters[character] ?? 1) / (emotions[expression] ?? 1);
}

export type TextPart = { text: string; isThought: boolean };

/** Separate the text between parentheses, which contains thoughts. */
export const splitThoughts = (text: string): TextPart[] =>
  text.split(/(\([^)]*\)?)/).filter(part => part !== '')
    .map(part => ({ text: part, isThought: part.startsWith('(') }));
