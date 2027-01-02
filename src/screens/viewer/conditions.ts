/** Conditions of the dialogs written in French, from the rules used by the game. */
import { DILEMMAS, EVENTS, EventType, GameEvent } from '../../engine/data';
import { HARMFUL_EFFECTS } from '../../engine/events';
import { getActivityText } from '../../engine/labels';
import { round } from '../../engine/math';
import type { Data } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import titles from './titles.json';

const MENUS: Record<string, string> = { recruit: 'recrutement ouvert' };
const MODES: Record<string, string> = {
  illness: 'maladies activées', grow_old: 'vieillissement activé',
};
const MEDALS: Record<string, string> = { gold: 'or', silver: 'argent', bronze: 'bronze' };
const ENDINGS: Record<string, string> = { ariane: 'd\'Ariane', olympe: 'd\'Olympe' };

export const getTitle = (dialogId: string): string =>
  (titles as Record<string, string>)[dialogId] ?? dialogId;
const quote = (dialogId: string) => `« ${getTitle(dialogId)} »`;
const plural = (number: number, word: string) => `${number} ${word}${number > 1 ? 's' : ''}`;
const getRoom = (id: string) => `« ${TEXT.data.rooms[id].name} »`;
export const getPercentage = (ratio: number) =>
  `${String(round(100 * ratio, 1)).replace('.', ',')} %`;
const getSportsLevel = (category: number) => category === 3 ? 'officiel' : `de niveau ${category}`;
const joinWords = (words: string[]) => words.length < 2
  ? words.join('') : `${words.slice(0, -1).join(', ')} ou ${words.at(-1)}`;

const WRITERS: Record<string, (value: any) => string> = {
  min_year: value => `À partir de l'année ${value}`,
  max_year: value => `Au plus tard l'année ${value}`,
  number_athletes: value => value === 0 ? 'Équipe vide' : `Exactement ${plural(value, 'athlète')}`,
  min_number_athletes: value => `Au moins ${plural(value, 'athlète')} dans l'équipe`,
  unlocked_characters: value =>
    `Déjà arrivés : ${value.map((id: string) => TEXT.characters[id].name).join(', ')}`,
  unlocked_menus: value => `Déjà débloqué : ${value.map((id: string) => MENUS[id]).join(', ')}`,
  unlocked_modes: value => `Déjà débloqué : ${value.map((id: string) => MODES[id]).join(', ')}`,
  min_room_level: ([id, level]) => `Local ${getRoom(id)} au moins au niveau ${level}`,
  max_room_level: ([id, level]) =>
    `Local ${getRoom(id)} ${level === 0 ? 'pas encore construit' : `au plus au niveau ${level}`}`,
  min_sports_complex_level: value => `Complexe sportif au moins au niveau ${value}`,
  seen_dialog: value => `Après ${quote(value)}`,
  not_seen_dialog: value => `Seulement si ${quote(value)} n'a pas été vu`,
  years_since_dialog: ([id, years]) => `Au moins ${plural(years, 'an')} après ${quote(id)}`,
  max_trimesters_before_fight: value => value === 0
    ? 'Pendant le trimestre du FIGHT' : `Au plus ${plural(value, 'trimestre')} avant le FIGHT`,
  min_trimesters_before_fight: value => value === 1
    ? 'En dehors du trimestre du FIGHT' : `Au moins ${plural(value, 'trimestre')} avant le FIGHT`,
  place_in_team: value => value ? 'Une place libre dans l\'équipe' : 'Équipe complète',
  min_medals: value => `Au moins ${plural(value, 'médaille')} au FIGHT`,
  researching_sport: value => value ? 'Un sport en négociation' : 'Aucun sport en négociation',
  min_number_sports: value => `Sports débloqués : au moins ${value}`,
  min_age: value => `Un athlète de ${value} ans ou plus`,
  lack_of_money: value => value ? 'Argent négatif' : 'Argent positif',
  unpaid_departure: () => 'Un athlète est parti à cause des dettes',
  first_fight_medals: value =>
    `Médaille au premier FIGHT : ${joinWords(value.map((id: string) => MEDALS[id]))}`,
  medals: ([category, types]) =>
    `Médaille (${joinWords(types.map((id: string) => MEDALS[id]))}) dans un sport ${getSportsLevel(category)}`,
  gold_all_sports: () => 'Une médaille d\'or dans chaque sport du jeu',
  min_number_sports_category: ([category, number]) =>
    `Sports débloqués ${getSportsLevel(category)} : au moins ${number}`,
  official_sport_available: () =>
    'Les deux sports de niveau 2 qui composent un sport officiel sont débloqués',
  without_cheating: () => 'Le joueur n\'a jamais triché',
  without_bankruptcy: value => value
    ? 'L\'équipe n\'a encore jamais été vide' : 'L\'équipe a déjà été vide une fois',
  before_ending: value => value ? 'Avant la fin de l\'histoire' : 'Après la fin de l\'histoire',
  ending: value => `Après la fin ${ENDINGS[value]}`,
  not_ending: value => `Jamais après la fin ${ENDINGS[value]}`,
  performed_activities: value =>
    `Déjà faite : ${joinWords(value.map((id: string) => getActivityText(id)))}`,
  fight_without_medal: () => 'Juste après un FIGHT terminé sans médaille',
};

const writeConditions = (conditions: Data): string[] => Object.entries(conditions).map(
  ([name, value]) => WRITERS[name]?.(value) ?? `${name} : ${JSON.stringify(value)}`);

function getDate({ year, trimester = 1, conditions = {} }: GameEvent): string {
  return conditions.max_year === year
    ? `Année ${year}, à partir du trimestre ${trimester}`
    : `À partir de l'année ${year}, trimestre ${trimester}`;
}

/** Name displayed in the menu before a dialog. */
export const getSpeaker = (characterId: string): string =>
  `Annoncé par ${TEXT.characters[characterId].name}`;

/** Everything which is needed to see a dialog of the story or an event. */
export function getEventConditions(type: EventType, dialogId: string): string[] {
  const event = EVENTS[type][dialogId];
  const { year, conditions = {}, probability, probability_per_level: perLevel } = event;
  const others = { ...conditions };
  if (others.max_year === year) {
    delete others.max_year;
  }
  const lines = writeConditions(others);
  if (type === 'story') {
    return year === undefined ? ['Au lancement d\'une nouvelle partie'] : [
      getDate(event), ...lines,
      ...HARMFUL_EFFECTS.some(effect => effect in (event.effects ?? {}))
        ? ['Jamais pendant le trimestre des compétitions ou du FIGHT'] : [],
      ...event.immediate ? ['Arrive aussitôt, sans attendre le trimestre suivant'] : []];
  }
  if (type === 'endings') {
    return [
      'Première médaille d\'or dans un sport officiel',
      ...dialogId === 'olympe_ending' ? ['Les conditions de la fin d\'Ariane ne sont pas remplies'] : lines];
  }
  if (type === 'random_events') {
    const bonus = perLevel === undefined ? ''
      : `, + ${getPercentage(perLevel[1])} par niveau de ${getRoom(perLevel[0])}`;
    return [
      `Au hasard : ${getPercentage(probability!)} de chances par trimestre${bonus}`, ...lines,
      ...event.only_once ? ['Une seule fois par partie'] : []];
  }
  // The first time that the team is empty has its own dialogs
  return [...lines, ...conditions.without_bankruptcy ? [] : ['Peut revenir plusieurs fois']];
}

const ATHLETES: Record<string, string> = {
  best: 'Concerne le meilleur athlète', random: 'Concerne un athlète au hasard',
};

export function getDilemmaConditions(dilemmaId: string): string[] {
  const { athlete, athlete_gender: gender, conditions } = DILEMMAS[dilemmaId];
  return [
    ...writeConditions(conditions),
    ...athlete === undefined ? []
      : [`${ATHLETES[athlete]}${gender === 'male' ? ' parmi les hommes' : ''}`]];
}
