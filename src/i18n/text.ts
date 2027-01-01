/** Texts of the game in the current language, and format of the numbers. */
import type french from '../../resources/languages/french.json';
import { round } from '../engine/math';

export type Language = 'french' | 'english' | 'german' | 'spanish' | 'italian' | 'portuguese';

export const LANGUAGES: Record<Language, string> = {
  french: 'Français', english: 'English', german: 'Deutsch', spanish: 'Español',
  italian: 'Italiano', portuguese: 'Português',
};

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
  /** Character who has to be met to see this frame. */
  requires_character?: string;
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

/** Way to write the numbers and the dates in each language. */
type Format = {
  thousands: string;
  /** Smallest number whose thousands are separated. */
  minThousands: number;
  decimal: string;
  colon: string;
  percent: string;
  date: string;
  /** Spaces where a line must never be broken. */
  fixedSpaces: RegExp;
};
const DEFAULT_FORMAT: Format = {
  thousands: '.', minThousands: 1000, decimal: ',', colon: ': ', percent: '%',
  date: 'DD/MM/YYYY - hh:mm', fixedSpaces: / (?=¤)/g,
};
const FORMATS: Record<Language, Format> = {
  french: {
    ...DEFAULT_FORMAT, thousands: NO_BREAK_SPACE, colon: `${NO_BREAK_SPACE}: `,
    percent: `${NO_BREAK_SPACE}%`, date: 'DD/MM/YYYY - hhhmm',
    fixedSpaces: /(?<=«) | (?=[!?:;»%¤])|(?<=\d) (?=\d{3}(?!\d))/g,
  },
  english: { ...DEFAULT_FORMAT, thousands: ',', decimal: '.', date: 'MM/DD/YYYY - hh:mm' },
  german: {
    ...DEFAULT_FORMAT, percent: `${NO_BREAK_SPACE}%`, date: 'DD.MM.YYYY - hh:mm',
    fixedSpaces: / (?=[%¤]|\.\.\.)/g,
  },
  spanish: {
    ...DEFAULT_FORMAT, thousands: NO_BREAK_SPACE, minThousands: 10000,
    percent: `${NO_BREAK_SPACE}%`, fixedSpaces: / (?=[%¤])|(?<=\d) (?=\d{3}(?!\d))/g,
  },
  italian: DEFAULT_FORMAT,
  portuguese: DEFAULT_FORMAT,
};

/** Never put a line break before a double punctuation mark, inside a number or before its unit. */
export function protectPunctuation<T>(content: T, language: Language): T {
  if (typeof content === 'string') {
    return content.replace(FORMATS[language].fixedSpaces, NO_BREAK_SPACE) as T;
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

/** Files of each language, which are only read if this language is chosen. */
const SOURCES: Record<Language, () => unknown[]> = {
  french: () => [
    require('../../resources/languages/french.json'),
    require('../../resources/languages/characters_french.json'),
    require('../../resources/languages/dialogs_french.json')],
  english: () => [
    require('../../resources/languages/english.json'),
    require('../../resources/languages/characters_english.json'),
    require('../../resources/languages/dialogs_english.json')],
  german: () => [
    require('../../resources/languages/german.json'),
    require('../../resources/languages/characters_german.json'),
    require('../../resources/languages/dialogs_german.json')],
  spanish: () => [
    require('../../resources/languages/spanish.json'),
    require('../../resources/languages/characters_spanish.json'),
    require('../../resources/languages/dialogs_spanish.json')],
  italian: () => [
    require('../../resources/languages/italian.json'),
    require('../../resources/languages/characters_italian.json'),
    require('../../resources/languages/dialogs_italian.json')],
  portuguese: () => [
    require('../../resources/languages/portuguese.json'),
    require('../../resources/languages/characters_portuguese.json'),
    require('../../resources/languages/dialogs_portuguese.json')],
};
const loadedContents: Partial<Record<Language, Content>> = {};

/** The texts of a language are only prepared the first time that they are needed. */
export function getContent(language: Language): Content {
  if (loadedContents[language] === undefined) {
    const [data, characters, dialogs] = SOURCES[language]();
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

  private get format(): Format {
    return FORMATS[this.language];
  }

  get colon(): string {
    return this.format.colon;
  }

  get percentUnit(): string {
    return this.format.percent;
  }

  /** Text inside a sentence, the nouns always having a capital letter in German. */
  lower(text: string): string {
    return this.language === 'german' ? text : text.toLowerCase();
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
    const { thousands, minThousands } = this.format;
    // The space is a non-breaking one, to keep the number on one line
    return Math.abs(value) < minThousands
      ? String(value) : String(value).replace(/\B(?=(\d{3})+(?!\d))/g, thousands);
  }

  formatDecimal(value: number, decimals = 1): string {
    return this.writeDecimal(Number(round(value, decimals).toPrecision(6)));
  }

  private writeDecimal(value: number): string {
    return String(value).replace('.', this.format.decimal);
  }

  /** Date written in the saves: month/day/year - hour:minutes. */
  formatDate(date: string | null): string {
    const parts = date?.match(/^(\d+)\/(\d+)\/(\d+) - (\d+):(\d+)$/);
    if (!parts) {
      return '';
    }
    const [, month, day, year, hour, minutes] = parts;
    return this.format.date.replace(/MM|DD|YYYY|hh|mm/g, code =>
      ({ MM: month, DD: day, YYYY: year, hh: hour, mm: minutes })[code]!);
  }

  /** Short amount, such as "9.4 k", rounded down to never display more than the user has. */
  formatShortMoney(money: number): string {
    for (const [limit, unit, factor] of [[1e6, ' M', 100], [1e3, ' k', 10]] as const) {
      if (Math.abs(money) >= limit) {
        const value = Math.floor((factor * money) / limit) / factor;
        // The decimals are useless for the big numbers
        return this.writeDecimal(Math.abs(value) >= 100 ? Math.floor(value) : value) + unit;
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

  /** Write a number in a text, with the plural of "word(s)" and of "(word|words)". */
  replaceNumber(text: string, number: number): string {
    const isPlural = this.language === 'french' ? number > 1 : number !== 1;
    return text.replaceAll('@', String(number)).replaceAll('(s)', isPlural ? 's' : '')
      .replace(/\(([^()|]*)\|([^()|]*)\)/g, isPlural ? '$2' : '$1');
  }
}

export const TEXT = new Text();
