/** Formats, size of the texts and voices. */
import dialogs from '../resources/languages/dialogs_french.json';
import { createSpeech, getLetterTimes, SAMPLE_RATE } from '../src/audio/speech';
import { Language, protectPunctuation, TEXT } from '../src/i18n/text';
import { countLines, fitText, getTextWidth } from '../src/theme/text';

afterEach(() => TEXT.changeLanguage('english'));

test('the money is short', () => {
  TEXT.changeLanguage('french');
  expect([950, 1000, 12345, 100999, 1250000].map(money => TEXT.formatShortMoney(money)))
    .toEqual(['950', '1 k', '12,3 k', '100 k', '1,25 M']);
  TEXT.changeLanguage('english');
  expect(TEXT.formatShortMoney(12345)).toBe('12.3 k');
  expect(TEXT.formatNumber(1234567)).toBe('1,234,567');
});

test('the numbers and the dates are written in the way of each language', () => {
  const write = (language: Language) => {
    TEXT.changeLanguage(language);
    return [TEXT.formatNumber(3000), TEXT.formatNumber(12345), TEXT.formatDecimal(1.5),
      TEXT.percentUnit, TEXT.formatDate('12/31/2026 - 08:05')];
  };
  expect(write('french'))
    .toEqual(['3\u00A0000', '12\u00A0345', '1,5', '\u00A0%', '31/12/2026 - 08h05']);
  expect(write('english')).toEqual(['3,000', '12,345', '1.5', '%', '12/31/2026 - 08:05']);
  expect(write('german')).toEqual(['3.000', '12.345', '1,5', '\u00A0%', '31.12.2026 - 08:05']);
  expect(write('spanish')).toEqual(['3000', '12\u00A0345', '1,5', '\u00A0%', '31/12/2026 - 08:05']);
  expect(write('italian')).toEqual(['3.000', '12.345', '1,5', '%', '31/12/2026 - 08:05']);
  expect(write('portuguese')).toEqual(write('italian'));
  expect(TEXT.formatDate(null)).toBe('');
});

test('the words are written with their plural', () => {
  expect([0, 1, 2].map(number => TEXT.replaceNumber('@ (free place|free places), @ goal(s)', number)))
    .toEqual(['0 free places, 0 goals', '1 free place, 1 goal', '2 free places, 2 goals']);
  TEXT.changeLanguage('german');
  expect(TEXT.lower('Kraft')).toBe('Kraft');
  TEXT.changeLanguage('italian');
  expect(TEXT.lower('Forza')).toBe('forza');
});

test('the punctuation stays with the word', () => {
  expect(protectPunctuation('Quoi ? Rien !', 'french')).toBe('Quoi\u00A0? Rien\u00A0!');
  expect(protectPunctuation('« Voici 3 000 ¤ »', 'french'))
    .toBe('«\u00A0Voici 3\u00A0000\u00A0¤\u00A0»');
});

test('the texts are reduced to be entirely visible', () => {
  const text = 'Chorégraphie sur Tapis Roulant';
  const width = getTextWidth(text, 'title', 14) / 1.6;
  expect(countLines(text, 'title', 14, width)).toBe(2);
  // There is enough space for the two lines, then for a single one
  expect(fitText(text, { font: 'title', size: 14, width, height: 40 })).toEqual({ size: 14, lines: 2 });
  expect(fitText(text, { font: 'title', size: 14, width, height: 20 }).size).toBeLessThan(14);
});

test('the voices last as long as the texts', () => {
  const syllables = new Float32Array(SAMPLE_RATE * 6).fill(0.1);
  const frames = Object.values(dialogs).flat().filter((_, index) => index % 40 === 0) as
    { text?: string; expression?: string }[];
  for (const { text, expression = 'neutral' } of frames) {
    if (text !== undefined) {
      const speech = createSpeech({ text, voice: syllables, expression, delay: 0.03 });
      const times = getLetterTimes(text, 0.03);
      expect(times).toHaveLength(text.length);
      expect(speech.some(value => value !== 0)).toBe(/[\p{L}\p{N}]/u.test(text));
      expect(speech.length / SAMPLE_RATE).toBeLessThan(times[times.length - 1] + 0.4);
    }
  }
});
