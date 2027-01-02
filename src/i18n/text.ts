/** Texts of the game in the current language, and format of the numbers. */
import charactersEnglish from '../../resources/languages/characters_english.json';
import charactersFrench from '../../resources/languages/characters_french.json';
import dialogsEnglish from '../../resources/languages/dialogs_english.json';
import dialogsFrench from '../../resources/languages/dialogs_french.json';
import english from '../../resources/languages/english.json';
import french from '../../resources/languages/french.json';
import { round } from '../engine/math';

export type Language = 'french' | 'english';

export const LANGUAGES: Record<Language, string> = { french: 'Français', english: 'English' };

/** Symbol of the elys, drawn as a coin in the fonts of the game. */
export const CURRENCY = '¤';
/** Displayed instead of the information which is not unlocked yet. */
export const UNKNOWN_VALUE = '???';

const NO_BREAK_SPACE = '\u00a0';

/** One step of a dialog. */
export type DialogFrame = {
  background: string;
  character?: string;
  text?: string;
  expression?: string;
  /** Whether the name and the title of the character are hidden. */
  mystery?: [boolean, boolean];
  shake?: 'flash' | 'weak' | 'weak_no_sound' | 'medium' | 'strong';
  sound?: string;
  music?: string;
  /** Volume of the music, between 0 and 1. */
  volume?: number;
  enters?: boolean;
  mode?: 'card' | 'image';
  card_type?: 'first_athlete' | 'progress';
  requires_progress?: boolean;
};

export type Character = { name: string; title: string; voice: string };

/** Replace the keys whose texts depend on the content by simple dictionaries. */
type Dictionary = Record<string, string>;
export type GameTexts = Omit<
  typeof french,
  'sports' | 'countries' | 'stats' | 'rooms' | 'activities' | 'injuries' | 'report' |
  'achievements' | 'tutorial' | 'traits' | 'goals' | 'dilemmas' | 'guides' | 'activity_categories'
> & {
  sports: Record<string, { name: string; the_name: string; a_name: string; description: string }>;
  countries: Dictionary;
  stats: Dictionary;
  rooms: Record<string, { name: string; description: string }>;
  activities: Record<string, { name: string; description: string }>;
  activity_categories: Record<string, { name: string; description: string }>;
  injuries: Dictionary;
  report: Dictionary;
  achievements: Record<string, { name: string; description: string }>;
  tutorial: Record<string, { title: string; text: string }>;
  traits: Record<string, { name: string; description: Dictionary }>;
  goals: Record<string, any>;
  dilemmas: Record<string, any>;
  guides: Dictionary;
};

/** Never put a line break before a double punctuation mark, inside a number or before its unit. */
export function protectPunctuation<T>(content: T, language: Language): T {
  if (typeof content === 'string') {
    const pattern = language === 'french' ? /(«) | (?=[!?:;»%¤])|(?<=\d) (?=\d{3}(?!\d))/g : /() (?=¤)/g;
    return content.replace(pattern, (_, quote = '') => quote + NO_BREAK_SPACE) as T;
  }
  if (Array.isArray(content)) {
    return content.map(element => protectPunctuation(element, language)) as T;
  }
  if (typeof content === 'object' && content !== null) {
    return Object.fromEntries(
      Object.entries(content).map(([key, value]) => [key, protectPunctuation(value, language)]),
    ) as T;
  }
  return content;
}

type Content = {
  data: GameTexts;
  characters: Record<string, Character>;
  dialogs: Record<string, DialogFrame[]>;
};

const SOURCES: Record<Language, unknown[]> = {
  french: [french, charactersFrench, dialogsFrench],
  english: [english, charactersEnglish, dialogsEnglish],
};
const loadedContents: Partial<Record<Language, Content>> = {};

/** The texts of a language are only prepared the first time that they are needed. */
export function getContent(language: Language): Content {
  if (loadedContents[language] === undefined) {
    const [data, characters, dialogs] = SOURCES[language];
    loadedContents[language] = {
      data: protectPunctuation(data, language) as GameTexts,
      characters: characters as Content['characters'],
      dialogs: protectPunctuation(dialogs, language) as Content['dialogs'],
    };
  }
  return loadedContents[language]!;
}

class Text {
  language: Language = 'english';

  changeLanguage(language: Language): void {
    this.language = language;
  }

  /** Texts of the file of the language. */
  get data(): GameTexts {
    return getContent(this.language).data;
  }

  get characters(): Record<string, Character> {
    return getContent(this.language).characters;
  }

  get dialogs(): Record<string, DialogFrame[]> {
    return getContent(this.language).dialogs;
  }

  get isFrench(): boolean {
    return this.language === 'french';
  }

  get colon(): string {
    return this.isFrench ? `${NO_BREAK_SPACE}: ` : ': ';
  }

  get percentUnit(): string {
    return this.isFrench ? `${NO_BREAK_SPACE}%` : '%';
  }

  /** Names of the three months of a trimester. */
  getMonths(trimester: number, isShort = false): string[] {
    const { months, short_months } = this.data.general;
    return (isShort ? short_months : months).slice(3 * (trimester - 1), 3 * trimester);
  }

  /** Position in a ranking, such as "1st". */
  getPosition(position: number): string {
    const texts = this.data.competition_event.positions;
    return texts[Math.min(position, texts.length) - 1].replace('@', String(position));
  }

  formatNumber(value: number): string {
    // Non-breaking space, to keep the number on one line
    return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, this.isFrench ? NO_BREAK_SPACE : ',');
  }

  formatDecimal(value: number, decimals = 1): string {
    const text = String(Number(round(value, decimals).toPrecision(6)));
    return this.isFrench ? text.replace('.', ',') : text;
  }

  /** Short amount, such as "9.4 k", rounded down to never display more than the user has. */
  formatShortMoney(money: number): string {
    for (const [limit, unit, factor] of [[1e6, ' M', 100], [1e3, ' k', 10]] as const) {
      if (Math.abs(money) >= limit) {
        const value = Math.floor((factor * money) / limit) / factor;
        // The decimals are useless for the big numbers
        const text = String(Math.abs(value) >= 100 ? Math.floor(value) : value);
        return (this.isFrench ? text.replace('.', ',') : text) + unit;
      }
    }
    return String(Math.floor(money));
  }

  /** Text without the symbol of the money, which is unknown to the screen readers. */
  spellCurrency = (text: string) => text.replaceAll(CURRENCY, 'elys');

  addCurrency(amount: string): string {
    return `${amount}${NO_BREAK_SPACE}${CURRENCY}`;
  }

  /** Convert a reputation into a number of followers, one point being worth 1000 of them. */
  formatFollowers(reputation: number, decimals?: number): string {
    const value = Math.abs(reputation);
    const numberDecimals = decimals ?? Number(value < 9.95);
    let text: string;
    if (round(1000 * value) < 1000) {
      text = String(round(1000 * value));
    } else if (round(value, numberDecimals) >= 1000) {
      text = `${this.formatDecimal(value / 1000)}${NO_BREAK_SPACE}M`;
    } else {
      text = `${this.formatDecimal(value, numberDecimals)}${NO_BREAK_SPACE}k`;
    }
    return (reputation < 0 && text !== '0' ? '-' : '') + text;
  }

  /** Write a number in a text, with the plural of the words followed by "(s)". */
  replaceNumber(text: string, number: number): string {
    const isPlural = this.isFrench ? number > 1 : number !== 1;
    return text.replaceAll('@', String(number)).replaceAll('(s)', isPlural ? 's' : '');
  }
}

export const TEXT = new Text();
