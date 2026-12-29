/** Description of the rooms displayed in the menu of the sports complex. */
import { TEXT } from '../i18n/text';
import { LEVEL_SPONSORS, ROOM_SPONSORS, ROOM_SPORTS_CATEGORY_3 } from './constants';
import { MAX_COMPLEX_LEVEL, ROOMS, SPORTS_COMPLEX_LEVELS } from './data';
import type { Game } from './game';
import { getGenericActivityText } from './labels';
import { range, round } from './math';
import { Room } from './sportsComplex';

/** The sports complex itself can also be bought, to be expanded. */
export const SPORTS_COMPLEX_ID = 'sports_complex';

export type RoomDetail = {
  text: string;
  /** The effects of a level are replaced by the ones of the next level. */
  isEffect?: boolean;
  /** Room or activity with more information. */
  roomId?: string;
  activityId?: string;
};

export type RoomCard = {
  id: string;
  title: string;
  /** Next level if it can be bought, otherwise current one. */
  level: number;
  price: number;
  isOwned: boolean;
  /** Name of the image. */
  image: string;
};

function getComplexDetails(game: Game, level: number): RoomDetail[] {
  const { sports_complex: texts, rooms } = TEXT.data;
  const { max_number_athletes: number, rooms_unlocked: unlocked } = SPORTS_COMPLEX_LEVELS[level];
  return [
    { text: texts.max_number_athletes.replace('[NB_ATHLETES]', String(number)) },
    ...unlocked.filter(([id, roomLevel]) => game.isRoomIntroduced(id, roomLevel))
      .map(([id, roomLevel]) => ({
        text: texts.room.replace('[ROOM]', rooms[id].name).replace('[LEVEL]', String(roomLevel)),
        roomId: id,
      }))];
}

function getLevelDetails(roomId: string, level: number): RoomDetail[] {
  const texts = TEXT.data.sports_complex;
  const room = new Room({ id: roomId, current_level: level });
  const effectsTexts = texts as Record<string, string>;
  return [
    ...roomId === ROOM_SPORTS_CATEGORY_3 && level === 1 ? [{ text: texts.official_sports }] : [],
    ...roomId === ROOM_SPONSORS && level === LEVEL_SPONSORS
      ? [{ text: texts.sponsor_contracts }] : [],
    ...room.unlockedActivities.map(id => ({ text: getGenericActivityText(id), activityId: id })),
    ...room.effects.map(([id, value]) => ({
      text: effectsTexts[id].replace('[VALUE]', String(round(100 * value))), isEffect: true,
    }))];
}

export const getRoomDetails = (game: Game, roomId: string, level: number): RoomDetail[] =>
  roomId === SPORTS_COMPLEX_ID ? getComplexDetails(game, level) : getLevelDetails(roomId, level);

/** Everything which has been unlocked by a room already bought. */
export function getOwnedRoomDetails(game: Game, roomId: string): RoomDetail[] {
  if (roomId === SPORTS_COMPLEX_ID) {
    // The rooms are already in the list
    return getComplexDetails(game, game.sportsComplex.level).slice(0, 1);
  }
  const currentLevel = game.getRoomLevel(roomId);
  return range(1, currentLevel + 1).flatMap(level =>
    getLevelDetails(roomId, level).filter(({ isEffect }) => level === currentLevel || !isEffect));
}

function getIdsForSale(game: Game): string[] {
  // The extension of the sports complex is introduced by the story
  const canExpand = game.sportsComplex.level < MAX_COMPLEX_LEVEL &&
    game.isRoomIntroduced(SPORTS_COMPLEX_ID);
  return [...canExpand ? [SPORTS_COMPLEX_ID] : [], ...game.availableRooms.map(({ id }) => id)];
}

/** Rooms which can be bought, then rooms already bought. */
export function getRoomsCards(game: Game): RoomCard[] {
  const { sports_complex: texts, rooms } = TEXT.data;
  const idsForSale = getIdsForSale(game);
  const ownedIds = [SPORTS_COMPLEX_ID, ...Object.keys(game.sportsComplex.roomsBought)]
    .filter(id => !idsForSale.includes(id));
  return [...idsForSale, ...ownedIds].map(id => {
    const isOwned = ownedIds.includes(id);
    if (id === SPORTS_COMPLEX_ID) {
      const level = game.sportsComplex.level + Number(!isOwned);
      return {
        id, level, isOwned, title: texts.sports_complex, image: `sport_complex_${level}`,
        price: SPORTS_COMPLEX_LEVELS[level].price,
      };
    }
    const level = isOwned
      ? game.getRoomLevel(id) : game.availableRooms.find(room => room.id === id)!.level;
    return {
      id, level, isOwned, title: rooms[id].name, image: id, price: ROOMS[id][level].price };
  });
}

export function getRoomLevelText({ id, level, isOwned }: RoomCard): string {
  const { sports_complex: texts, general } = TEXT.data;
  if (!isOwned) {
    return level === 1 ? texts.new_room : `${general.level} ${level - 1} -> ${level}`;
  }
  const maxLevel = id === SPORTS_COMPLEX_ID ? MAX_COMPLEX_LEVEL : Object.keys(ROOMS[id]).length;
  return `${general.level} ${level}${level === maxLevel ? ` (${texts.max_level})` : ''}`;
}
