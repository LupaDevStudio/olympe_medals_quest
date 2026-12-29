/** Sports complex of the user, and its rooms. */
import { ROOMS, SPORTS_COMPLEX_LEVELS } from './data';
import { range } from './math';
import type { Data } from './types';

export class Room {
  id: string;
  level: number;

  constructor(data: Data) {
    this.id = data.id ?? '';
    this.level = data.current_level ?? 1;
  }

  get unlockedActivities(): string[] {
    return ROOMS[this.id][this.level].unlocked_activities ?? [];
  }

  get effects(): [string, number][] {
    return ROOMS[this.id][this.level].effects ?? [];
  }

  get price(): number {
    return ROOMS[this.id][this.level].price;
  }

  export(): Data {
    return { id: this.id, current_level: this.level };
  }
}

export class SportsComplex {
  level: number;
  roomsBought: Record<string, Room>;

  constructor(data: Data) {
    this.level = data.current_level ?? 1;
    this.roomsBought = Object.fromEntries(Object.entries(data.rooms_bought ?? {}).map(
      ([id, room]) => [id, new Room(room as Data)]));
  }

  get maxNumberAthletes(): number {
    return SPORTS_COMPLEX_LEVELS[this.level].max_number_athletes;
  }

  /** Next level of each room which can be bought. */
  get roomsUnlocked(): Record<string, Room> {
    const rooms: Record<string, Room> = {};
    for (const level of range(this.level).map(index => index + 1)) {
      for (const [id, roomLevel] of SPORTS_COMPLEX_LEVELS[level].rooms_unlocked) {
        const boughtLevel = this.roomsBought[id]?.level ?? 0;
        // Add only the minimum level the user has not bought
        if (!(id in rooms) && boughtLevel < roomLevel) {
          rooms[id] = new Room({ id, current_level: roomLevel });
        }
      }
    }
    return rooms;
  }

  buyRoom(id: string): Room {
    if (id in this.roomsBought) {
      this.roomsBought[id].level += 1;
    } else {
      this.roomsBought[id] = new Room({ id });
    }
    return this.roomsBought[id];
  }

  export(): Data {
    return {
      current_level: this.level,
      rooms_bought: Object.fromEntries(
        Object.entries(this.roomsBought).map(([id, room]) => [id, room.export()])),
    };
  }
}
