/** Texts of the game, read from the same files as the Kivy version. */
import React, { createContext, useContext, useMemo, useState } from 'react';

import charactersEnglish from '../../resources/languages/characters_english.json';
import charactersFrench from '../../resources/languages/characters_french.json';
import dialogsEnglish from '../../resources/languages/dialogs_english.json';
import dialogsFrench from '../../resources/languages/dialogs_french.json';
import english from '../../resources/languages/english.json';
import french from '../../resources/languages/french.json';

export type Language = 'french' | 'english';

export type Frame = {
  character: string;
  text: string;
  background: string;
  expression?: string;
  mystery?: boolean[];
};

type NamedText = Record<string, { name: string }>;

/** Texts which only exist in this version, mostly read by the screen readers. */
const MOBILE_TEXTS = {
  french: {
    back: 'Retour',
    team: 'Équipe',
    skip: 'Passer le dialogue',
    continue: 'Touchez pour continuer',
    switchLanguage: 'Switch to English',
    fatigue: 'Fatigue : @ %',
    rank: '@ : rang €',
    level: 'niveau @ sur 10',
    flames: ['', 'talent', 'grand talent'],
    salary: 'Salaire : @ elys par trimestre',
    followers: '@ k followers',
    sortBy: 'Trier par @',
  },
  english: {
    back: 'Back',
    team: 'Team',
    skip: 'Skip the dialog',
    continue: 'Touch to continue',
    switchLanguage: 'Passer en français',
    fatigue: 'Fatigue: @%',
    rank: '@: rank €',
    level: 'level @ out of 10',
    flames: ['', 'talented', 'very talented'],
    salary: 'Salary: @ elys per quarter',
    followers: '@ k followers',
    sortBy: 'Sort by @',
  },
};

const TEXTS = {
  french: {
    code: 'fr-FR',
    game: french,
    mobile: MOBILE_TEXTS.french,
    characters: charactersFrench as Record<string, { name: string; title: string }>,
    dialogs: dialogsFrench as unknown as Record<string, Frame[]>,
  },
  english: {
    code: 'en-US',
    game: english as unknown as typeof french,
    mobile: MOBILE_TEXTS.english,
    characters: charactersEnglish as Record<string, { name: string; title: string }>,
    dialogs: dialogsEnglish as unknown as Record<string, Frame[]>,
  },
};

export type Texts = (typeof TEXTS)[Language];

export function getTexts(language: Language): Texts {
  return TEXTS[language];
}

/** Never put a line break before a double punctuation mark or a unit. */
export function protectPunctuation(text: string): string {
  return text.replace(/ (?=[!?:;»%¤])/g, '\u00a0').replace(/« /g, '«\u00a0');
}

export function getName(texts: unknown, id: string): string {
  return (texts as NamedText)[id]?.name ?? id;
}

/** Short amount, such as "9,4 k", always rounded down like in the Kivy version. */
export function formatShortMoney(money: number, language: Language): string {
  for (const [limit, unit, factor] of [[1e6, 'M', 100], [1e3, 'k', 10]] as const) {
    if (Math.abs(money) >= limit) {
      const value = Math.floor((factor * money) / limit) / factor;
      const text = Math.abs(value) >= 100 ? String(Math.floor(value)) : String(value);
      return `${language === 'french' ? text.replace('.', ',') : text}\u00a0${unit}`;
    }
  }
  return String(Math.floor(money));
}

type LanguageContext = {
  language: Language;
  texts: Texts;
  setLanguage: (language: Language) => void;
};

const Context = createContext<LanguageContext | null>(null);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguage] = useState<Language>('french');
  const value = useMemo(
    () => ({ language, texts: getTexts(language), setLanguage }),
    [language],
  );
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useLanguage(): LanguageContext {
  const context = useContext(Context);
  if (context === null) {
    throw new Error('The texts can only be used inside a LanguageProvider');
  }
  return context;
}
