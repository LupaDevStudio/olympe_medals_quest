/** State of a game, and rules of the trimesters. */
import { ACTIVITIES } from './activities';
import { Athlete } from './athlete';
import { releaseTrainedAthletes, rememberBalances, updateAutomaticPlannings } from './automation';
import {
  AGE_BEGIN_GROW_OLD, AGE_RETIREMENT, CHARACTERS_HESPERIA, DEFAULT_MAX_FATIGUE, DIALOGS_UNLOCKING_ROOMS,
  DIALOGS_UNLOCKING_ROOM_LEVELS, DIALOG_OBJECTIVES, DIALOG_SPORTS_CATEGORY_2,
  HERITAGE_EXPERIENCE, HERITAGE_NETWORK, HERITAGE_SUBSIDIES, ILLNESSES, INJURIES, LEVEL_SPONSORS,
  MAX_ATHLETES_TO_SELECT, MAX_PRESTIGE, MAX_TITLES, MAX_XP, MIN_AGE_ATHLETE, MIN_LEVEL_ATHLETE,
  NUMBER_EDITIONS_PRESTIGE, OLD_ACTIVITIES, OLD_MAX_XP, OLD_REPORT_CODES, ORDER_MEDALS,
  POINTS_LOST_INJURY, POINTS_PER_RANK, PRESTIGE_MEDALS, PRICE_FIGHT_SELECTION,
  ROOM_CENTER, ROOM_SPONSORS, ROOM_SPORTS_CATEGORY_3, START_LOBBYING, SUBSIDY_PER_LEVEL, TIME_LOBBYING,
  TIME_TITLE_FORGOTTEN, TITLE_PER_VICTORY, TRIMESTER_COMPETITIONS, YEARS_BETWEEN_EDITIONS,
  YEAR_BEGIN_SUBSIDY, YEAR_BEGIN_UNPAID_DEPARTURES,
} from './constants';
import {
  EVENTS, HONEST_ACTIVITIES, ROOMS, SPORTS, SPORTS_COMPLEX_LEVELS, SPORTS_IDS, TRAITS,
} from './data';
import {
  addOnce, includesAll, maxBy, minBy, modulo, range, removeFrom, round, sum,
} from './math';
import { getDefaultPlanning, getNextPlanning, updateTreatment } from './plannings';
import { choose, chooseWeighted, random, randomInteger } from './random';
import { convertOldSkills } from './skills';
import { Room, SportsComplex } from './sportsComplex';
import type {
  AutomationBalance, AutomationId, CenterMode, Champion, Competition, CompetitionResult, Contract, CurrentDilemma, Data,
  Difficulty, Ending, FightEvent, Goal, HealthType, Heritage, MedalType, NotificationData,
  ReportEvent, Reward,
} from './types';

export type Medal = {
  type_medal: MedalType;
  edition: number;
  athlete_id: string;
  sport_id: string;
  type_edition: 'summer' | 'winter';
};

export type MainAction = 'plan' | 'begin_competition_summer';

/** Points of the first athlete before the last trimester, to show the progress. */
type PreviousSkills = { athlete_id?: string; points?: Record<string, number> };

/**
 * Fields which are saved without any conversion, with their value in a new game. Their names in
 * the saves are the same with underscores.
 */
const createSimpleFields = () => ({
  difficulty: 'medium' as Difficulty,
  /** In seconds. */
  totalTimePlayed: 0,
  lastTimePlayed: '',
  unlockedCharacters: [] as string[],
  notificationsList: [] as string[],
  unlockedModes: [] as string[],
  unlockedMenus: [] as string[],
  unlockedActivities: [] as string[],
  money: 0,
  year: 2,
  trimester: 4,
  /** Progress of the negotiation of each sport, which is accepted from 1. */
  sportsUnlockingProgress: {} as Record<string, number>,
  /** Athletes registered at the next FIGHT for each sport. */
  selectedAthletesSummer: {} as Record<string, string[]>,
  /** Never used, only kept for the saves. */
  selectedAthletesWinter: {} as Record<string, string[]>,
  seenDialogs: [] as string[],
  firstSport: '',
  firstAthleteId: '',
  previousSkills: {} as PreviousSkills,
  /** Ids of the athletes sorted by position for each sport of the current FIGHT. */
  fightResults: {} as Record<string, string[]>,
  /** Weakening of the rivals during the next FIGHT. */
  rivalsMalus: 0,
  /** Whether secret activities have been performed. */
  hasCheated: false,
  /** Whether the team has already been empty. */
  hasBeenBankrupt: false,
  /** First athlete who has performed each activity. */
  firstPerformers: {} as Record<string, string>,
  /** Favourite and victories of the user for each competition. */
  competitions: {} as Record<string, Competition>,
  /** Number of athletes of the user in the last FIGHT. */
  numberFightParticipants: 0,
  /** Temporary bonus of experience for the current trimester. */
  experienceBonus: 0,
  /** Events of the last trimester, waiting to be displayed. */
  trimesterReport: [] as ReportEvent[],
  /** Competitions of the last trimester whose results have not been displayed yet. */
  competitionResults: [] as CompetitionResult[],
  /** Tutorials waiting to be displayed. */
  pendingTutorials: [] as string[],
  finishedGuides: [] as string[],
  /** Guides which do not depend on the date of a dialog. */
  pendingGuides: [] as string[],
  /** Details of each notification, for example the athlete concerned. */
  notificationsData: {} as Record<string, NotificationData>,
  /** Number of the trimester when each dialog has been seen. */
  dialogsDates: {} as Record<string, number>,
  ending: '' as Ending,
  /** Edition of the FIGHT when the ending has been reached, 0 before. */
  endingEdition: 0,
  /** Bonus chosen at the beginning of the game after having finished another one. */
  heritage: '' as Heritage,
  /** Number of times each kind of event occured, used by the goals. */
  counters: {} as Record<string, number>,
  /** Missions given by Olympe until the next FIGHT. */
  objectives: [] as Goal[],
  objectivesEdition: 0,
  sponsorOffers: [] as Contract[],
  /** Rewards of the goals reached, waiting for the user to take them. */
  pendingRewards: [] as Reward[],
  contracts: [] as Contract[],
  dilemmasDates: {} as Record<string, number>,
  /** Name of the last athlete who has left the team because of the debts. */
  unpaidAthleteName: '',
  /** Best rivals of the previous editions for each sport. */
  champions: {} as Record<string, Champion[]>,
  /** Ids of the rivals taking part in the next FIGHT for each sport. */
  fightRivals: {} as Record<string, string[]>,
  /** Sports whose rivals have been studied before the FIGHT. */
  scoutedSports: [] as string[],
  /** Athletes created by the user who have already joined the team, or been refused. */
  metCustomAthletes: [] as string[],
  /** Fatigue above which the athletes of the job agency have to rest. */
  agencyMaxFatigue: DEFAULT_MAX_FATIGUE,
  /** Trainings of the training center, whose money spent each month can be limited. */
  centerMode: 'economy' as CenterMode,
  centerBudget: null as number | null,
  /** Balance of the last trimesters of each building choosing the plannings. */
  automationBalances: {} as Partial<Record<AutomationId, AutomationBalance[]>>,
  /** Progress of the events of the current FIGHT. */
  fightState: {} as Record<string, FightEvent>,
});

type SimpleFields = ReturnType<typeof createSimpleFields>;

const getSaveName = (field: string) =>
  field.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);

/** Dialog of the previous versions, which has been separated into two dialogs. */
const OLD_DIALOG_MEDAL_2 = 'olympe_medal_2_gold';

const loadAthletes = (list: Data[] | undefined) => (list ?? []).map(data => new Athlete(data));
const exportAthletes = (list: Athlete[]) => list.map(athlete => athlete.export());

function compareTexts(first: string, second: string): number {
  if (first === second) {
    return 0;
  }
  return first < second ? -1 : 1;
}

/** Date with the format of the saves, such as "12/31/2026 - 23:59". */
export function formatDate(date: Date): string {
  const [month, day, hours, minutes] = [
    date.getMonth() + 1, date.getDate(), date.getHours(), date.getMinutes(),
  ].map(value => String(value).padStart(2, '0'));
  return `${month}/${day}/${date.getFullYear()} - ${hours}:${minutes}`;
}

// The simple fields are declared by the interface, and the constructor gives them a value
export interface Game extends SimpleFields {}

export class Game {
  team: Athlete[];
  /** Fired athletes and retired athletes, still needed for the display of the medals. */
  firedTeam: Athlete[];
  retiredTeam: Athlete[];
  recrutableAthletes: Athlete[];
  /** Rivals of each country during the FIGHT. */
  countries: Record<string, { id: string; team: Athlete[] }>;
  sportsComplex: SportsComplex;
  medals: Medal[];
  /** Decision waiting for an answer. */
  dilemma: CurrentDilemma | null;

  constructor(save: Data = {}) {
    const isOldScale = (save.max_xp ?? OLD_MAX_XP) !== MAX_XP;
    const data: Data = isOldScale ? convertOldSkills(save) : save;

    const fields = createSimpleFields() as Data;
    for (const field of Object.keys(fields)) {
      fields[field] = data[getSaveName(field)] ?? fields[field];
    }
    Object.assign(this, fields);
    if (this.lastTimePlayed === '') {
      this.setLastTimePlayed();
    }

    this.team = loadAthletes(data.team);
    this.firedTeam = loadAthletes(data.fired_team);
    this.retiredTeam = loadAthletes(data.retired_team);
    this.recrutableAthletes = loadAthletes(data.recrutable_athletes);
    this.countries = Object.fromEntries(Object.entries(data.countries ?? {}).map(
      ([id, country]) => [id, { id, team: loadAthletes((country as Data).team) }]));
    this.sportsComplex = new SportsComplex(data.sports_complex ?? {});
    this.medals = (data.medals ?? []).map((medal: Data) => ({
      type_medal: 'gold', edition: 0, athlete_id: '', type_edition: 'summer', sport_id: '', ...medal,
    }));
    this.dilemma = data.dilemma?.id === undefined ? null : data.dilemma;
    this.adaptOldSave(isOldScale);

    if (this.firstSport === '') {
      this.firstSport = this.generateFirstSport();
    }
    this.updateActivitiesRooms();
    if (this.seenDialogs.includes('hector_recruit')) {
      // The first athlete of the old saves does not have any trait
      this.revealTraits();
    }
    this.updateAthletesBonus();
  }

  /** Complete the saves of the previous versions of the game. */
  private adaptOldSave(isOldScale: boolean): void {
    if (isOldScale) {
      this.previousSkills = {};
    }
    // There were some minors in the old saves
    for (const athlete of this.recrutableAthletes) {
      athlete.age = Math.max(athlete.age, MIN_AGE_ATHLETE);
    }
    if (this.firstAthleteId === '' && this.team.length > 0) {
      this.firstAthleteId = this.team[0].id;
    }
    // The achievements and the results of each competition were in the report
    this.trimesterReport = this.trimesterReport.filter(
      event => !OLD_REPORT_CODES.includes(event.code));
    if (this.ending !== '' && this.endingEdition === 0) {
      this.endingEdition = this.currentEdition;
    }
    // The official sports were introduced by the first medal in a sport of the second level
    if (this.seenDialogs.includes(OLD_DIALOG_MEDAL_2)) {
      addOnce(this.seenDialogs, ['olympe_medal_2', 'olympe_official_sports']);
    }
    this.notificationsList = this.notificationsList.map(
      id => id === OLD_DIALOG_MEDAL_2 ? 'olympe_medal_2' : id)
      // Some dialogs have been removed
      .filter(id => Object.values(EVENTS).some(events => id in events));
    // The team could be bigger: nobody leaves, but these goals would be impossible
    for (const goal of [...this.objectives, ...this.contracts, ...this.sponsorOffers]) {
      if (goal.type === 'team_size') {
        goal.target = Math.min(goal.target, this.maxAthletes);
      }
    }
    // The agency was presented by Simon, before the arrival of its director
    if (this.seenDialogs.includes('simon_agency')) {
      addOnce(this.unlockedCharacters, ['clio']);
    }
    // The missions have been given without any dialog
    if (this.objectives.length > 0) {
      addOnce(this.seenDialogs, [DIALOG_OBJECTIVES]);
    }
    // The sponsors came before the extension of their room. The contracts already signed are kept,
    // but the offers have to wait
    if (!this.canReceiveSponsors()) {
      this.sponsorOffers = [];
      delete this.counters.sponsors;
    }
  }

  export(): Data {
    const simpleFields = Object.fromEntries(Object.keys(createSimpleFields()).map(
      field => [getSaveName(field), (this as Data)[field]]));
    return {
      ...simpleFields,
      max_xp: MAX_XP,
      team: exportAthletes(this.team),
      fired_team: exportAthletes(this.firedTeam),
      retired_team: exportAthletes(this.retiredTeam),
      recrutable_athletes: exportAthletes(this.recrutableAthletes),
      countries: Object.fromEntries(Object.entries(this.countries).map(
        ([id, country]) => [id, { id, team: exportAthletes(country.team) }])),
      sports_complex: this.sportsComplex.export(),
      medals: this.medals,
      dilemma: this.dilemma ?? {},
    };
  }

  setLastTimePlayed(): void {
    this.lastTimePlayed = formatDate(new Date());
  }

  /* Dates */

  get currentEdition(): number {
    return Math.floor((this.year - 1) / YEARS_BETWEEN_EDITIONS) + 1;
  }

  /** Number of the trimester since the beginning. */
  get date(): number {
    return this.year * 4 + this.trimester;
  }

  get isFightYear(): boolean {
    return this.year % YEARS_BETWEEN_EDITIONS === 0;
  }

  getMainAction(): MainAction {
    return this.isFightYear && this.trimester === TRIMESTER_COMPETITIONS
      ? 'begin_competition_summer' : 'plan';
  }

  /** Number of trimesters before the next FIGHT, 0 if it takes place now. */
  getTrimestersBeforeFight(): number {
    const number = modulo(-this.year, YEARS_BETWEEN_EDITIONS) * 4 + 3 - this.trimester;
    return modulo(number, YEARS_BETWEEN_EDITIONS * 4);
  }

  areCompetitionsUnlocked(): boolean {
    return this.unlockedActivities.some(id => id.includes('competition_'));
  }

  /**
   * Whether the competitions or the FIGHT take place now, so that no random event or dilemma can
   * make an athlete unavailable at the last moment.
   */
  isProtectedTrimester(): boolean {
    return this.trimester === TRIMESTER_COMPETITIONS;
  }

  isCompetitionSeason(): boolean {
    return this.trimester === TRIMESTER_COMPETITIONS && !this.isFightYear;
  }

  /** Number of trimesters before the next competitions, 0 if they take place now. */
  getTrimestersBeforeCompetitions(): number {
    const number = modulo(TRIMESTER_COMPETITIONS - this.trimester, 4);
    const year = this.year + Number(this.trimester > TRIMESTER_COMPETITIONS);
    return year % YEARS_BETWEEN_EDITIONS === 0 ? number + 4 : number;
  }

  /** Number of seasons of competitions during the next trimesters, the current one included. */
  getNumberCompetitionSeasons(numberTrimesters: number): number {
    let number = 0;
    const lastDate = this.date + numberTrimesters;
    for (let date = this.date - this.trimester + TRIMESTER_COMPETITIONS; date < lastDate; date += 4) {
      if (date >= this.date && Math.floor(date / 4) % YEARS_BETWEEN_EDITIONS !== 0) {
        number += 1;
      }
    }
    return number;
  }

  /** Number of trimesters needed to finish several seasons of competitions. */
  getTrimestersForSeasons(numberSeasons: number): number {
    let numberTrimesters = 1;
    while (this.getNumberCompetitionSeasons(numberTrimesters) < numberSeasons) {
      numberTrimesters += 1;
    }
    return numberTrimesters;
  }

  /* Unlocked elements */

  get unlockedSports(): string[] {
    return Object.keys(this.sportsUnlockingProgress).filter(
      id => this.sportsUnlockingProgress[id] >= 1);
  }

  /** Friends of the user, contrary to the rivals met during the story. */
  get allies(): string[] {
    return this.unlockedCharacters.filter(id => !CHARACTERS_HESPERIA.includes(id));
  }

  /* Report and counters */

  addToReport(code: string, parameters: Data = {}): void {
    this.trimesterReport.push({ code, parameters });
  }

  increaseCounter(id: string): void {
    this.counters[id] = (this.counters[id] ?? 0) + 1;
  }

  keepBestCounter(id: string, value: number): void {
    this.counters[id] = Math.max(this.counters[id] ?? 0, value);
  }

  /* Team */

  get maxAthletes(): number {
    return this.sportsComplex.maxNumberAthletes;
  }

  get totalSalaries(): number {
    return sum(this.team.map(athlete => athlete.salary));
  }

  getAthlete(id: string): Athlete | null {
    const lists = [
      this.team, this.recrutableAthletes, this.retiredTeam, this.firedTeam,
      ...Object.values(this.countries).map(country => country.team)];
    for (const list of lists) {
      const athlete = list.find(element => element.id === id);
      if (athlete !== undefined) {
        return athlete;
      }
    }
    return null;
  }

  getFirstAthlete(): Athlete | null {
    return this.team.find(athlete => athlete.id === this.firstAthleteId) ?? this.team[0] ?? null;
  }

  /** Give a trait to the athletes who do not have any. */
  revealTraits(): Athlete[] {
    const athletes = this.team.filter(athlete => athlete.trait === '');
    const traits = Object.keys(TRAITS).filter(id => !('salary' in TRAITS[id]));
    for (const athlete of athletes) {
      athlete.trait = athlete.chooseTrait(traits);
    }
    this.updateAthletesBonus();
    return athletes;
  }

  /** Update the bonus of the athletes given by the rooms, the events and their traits. */
  updateAthletesBonus(): void {
    for (const athlete of this.team) {
      athlete.fatigueFactor =
        athlete.getTraitFactor('fatigue') * (1 - this.getRoomEffect('less_fatigue'));
      athlete.experienceFactor = athlete.getTraitFactor('experience') * (
        1 + this.getRoomEffect('more_experience') + this.experienceBonus +
        (this.heritage === 'experience' ? HERITAGE_EXPERIENCE : 0));
    }
  }

  getTrimesterTotalMoney(): number {
    return sum(this.team.map(athlete => athlete.getTrimesterMoney()));
  }

  /** Average level of the five best athletes. */
  computeAverageLevel(): number {
    if (this.team.length === 0) {
      return MIN_LEVEL_ATHLETE;
    }
    const scores = this.team.map(athlete => athlete.globalScore)
      .sort((first, second) => second - first).slice(0, 5);
    return Math.max(sum(scores) / scores.length, MIN_LEVEL_ATHLETE);
  }

  /** Athlete displayed on the save of the game. */
  getBestAthlete(): Athlete | null {
    // The last one if several athletes are equal
    return maxBy([...this.team].reverse(), athlete => athlete.scoreForSalary) ?? null;
  }

  updateRecrutableAthletes(newAthletes: Athlete[], isNewTrimester = true): void {
    if (isNewTrimester) {
      for (const athlete of this.recrutableAthletes) {
        athlete.timeForRecruit -= 1;
      }
      this.recrutableAthletes = this.recrutableAthletes.filter(
        athlete => athlete.timeForRecruit > 0);
    }
    this.recrutableAthletes.push(...newAthletes);
  }

  canRecruitAthlete(athlete: Athlete): boolean {
    return this.money >= athlete.recruitPrice && this.maxAthletes > this.team.length;
  }

  recruitAthlete(athlete: Athlete): void {
    this.money -= athlete.recruitPrice;
    this.team.push(athlete);
    this.meetCustomAthlete(athlete);
    removeFrom(this.recrutableAthletes, athlete);
    this.updateAthletesBonus();
    athlete.currentPlanning = getDefaultPlanning(this, athlete);
  }

  /** Remove an athlete from the ones who want to join the team. */
  refuseAthlete(athlete: Athlete): void {
    removeFrom(this.recrutableAthletes, athlete);
    this.meetCustomAthlete(athlete);
  }

  /** The athletes created by the user do not come back after an answer. */
  private meetCustomAthlete({ customId }: Athlete): void {
    if (customId !== '') {
      addOnce(this.metCustomAthletes, [customId]);
    }
  }

  fireAthlete(id: string): void {
    const athlete = this.team.find(element => element.id === id);
    if (athlete !== undefined) {
      this.removeFromTeam(athlete, this.firedTeam);
    }
  }

  removeFromTeam(athlete: Athlete, newTeam: Athlete[]): void {
    removeFrom(this.team, athlete);
    // A medal can also be won in the FIGHT in progress
    if (this.getMedalsFromAthlete(athlete.id).length > 0 || this.isFightStarted) {
      newTeam.push(athlete);
      // The portrait displayed with the medals is neither hurt nor tired
      athlete.heal();
      athlete.fatigue = 0;
    }
    // The decision about this athlete is not useful anymore
    if (this.dilemma?.athlete_id === athlete.id) {
      this.dilemma = null;
    }
    for (const list of Object.values(this.selectedAthletesSummer)) {
      removeFrom(list, athlete.id);
    }
  }

  /** Athlete who would leave at the end of a trimester with this money: the best paid one. */
  getUnpaidAthlete(money: number): Athlete | null {
    // The athletes tolerate a debt of one trimester of salaries
    if (this.year < YEAR_BEGIN_UNPAID_DEPARTURES || money >= -this.totalSalaries) {
      return null;
    }
    return maxBy(this.team, athlete => athlete.salary) ?? null;
  }

  private handleUnpaidAthletes(): void {
    const athlete = this.getUnpaidAthlete(this.money);
    if (athlete !== null) {
      this.unpaidAthleteName = athlete.fullName;
      this.removeFromTeam(athlete, this.firedTeam);
      this.addToReport('unpaid_departure', { NAME: athlete.fullName });
    }
  }

  /* Sports */

  private generateFirstSport(): string {
    // The charm is not useful enough at the beginning
    const sportId = choose(SPORTS_IDS.filter(
      id => SPORTS[id].category === 1 && !SPORTS[id].stats.includes('charm')));
    this.unlockSport(sportId);
    return sportId;
  }

  unlockSport(sportId: string): void {
    this.sportsUnlockingProgress[sportId] = 1;
    this.selectedAthletesSummer[sportId] = [];
  }

  /** Highest category among the sports of the team. */
  getCurrentSportsCategory(): number {
    return Math.max(1, ...this.team.flatMap(
      athlete => Object.keys(athlete.sports).map(id => SPORTS[id].category)));
  }

  getSportsUntilCurrentCategory(): string[] {
    const category = this.getCurrentSportsCategory();
    return SPORTS_IDS.filter(id => SPORTS[id].category <= category);
  }

  /** Sport which is being negotiated by Narcisse. */
  getResearchedSport(): string | null {
    return Object.keys(this.sportsUnlockingProgress).find(id => {
      const progress = this.sportsUnlockingProgress[id];
      return progress > 0 && progress < 1;
    }) ?? null;
  }

  isSportAvailable(sportId: string): boolean {
    const { category, requirements } = SPORTS[sportId];
    if (category === 2 && !this.seenDialogs.includes(DIALOG_SPORTS_CATEGORY_2)) {
      return false;
    }
    return includesAll(this.unlockedSports, requirements);
  }

  /** First official sport whose two origins have been unlocked. */
  getAvailableOfficialSport(): string | undefined {
    return SPORTS_IDS.find(id => SPORTS[id].category === 3 && this.isSportAvailable(id));
  }

  canUnlockOfficialSports(): boolean {
    return this.getRoomLevel(ROOM_SPORTS_CATEGORY_3) > 0;
  }

  /** Progress of the negotiation of a sport during each trimester. */
  getLobbyingProgress(sportId: string): number {
    // After the first medal, the committee immediately accepts a second sport
    const time = this.unlockedSports.length === 1
      ? 1 : TIME_LOBBYING[SPORTS[sportId].category] ?? 1;
    return (this.heritage === 'network' ? HERITAGE_NETWORK : 1) / time;
  }

  /** Number of trimesters before the end of the negotiation of a sport. */
  getLobbyingTime(sportId: string): number {
    const progress = this.sportsUnlockingProgress[sportId] ?? START_LOBBYING;
    // The progress is rounded in the same way at each trimester
    return Math.ceil((1 - progress) / round(this.getLobbyingProgress(sportId), 4));
  }

  progressInResearch(progress: number): void {
    const sportId = this.getResearchedSport();
    if (sportId === null || progress <= 0) {
      return;
    }
    const newProgress = round(this.sportsUnlockingProgress[sportId] + progress, 4);
    if (newProgress < 1) {
      this.sportsUnlockingProgress[sportId] = newProgress;
      return;
    }
    this.unlockSport(sportId);
    // The recruits have not been introduced yet for the first negotiation
    this.addToReport(
      this.unlockedMenus.includes('recruit') ? 'sport_unlocked' : 'first_sport_unlocked',
      { SPORT: sportId });
  }

  /* Sports complex */

  getRoomLevel(roomId: string): number {
    return this.sportsComplex.roomsBought[roomId]?.level ?? 0;
  }

  /** Whether the dialogs introducing a level of a room have been seen. */
  isRoomIntroduced(roomId: string, level = 1): boolean {
    if (this.getRoomLevel(roomId) >= level) {
      return true;
    }
    const dialogs = [DIALOGS_UNLOCKING_ROOMS[roomId]];
    const [firstLevel, dialogId] = DIALOGS_UNLOCKING_ROOM_LEVELS[roomId] ?? [1, undefined];
    if (level >= firstLevel) {
      dialogs.push(dialogId!);
    }
    return dialogs.every(id => id === undefined || this.seenDialogs.includes(id));
  }

  /** Rooms which can be bought now. */
  get availableRooms(): Room[] {
    return Object.values(this.sportsComplex.roomsUnlocked).filter(
      room => this.isRoomIntroduced(room.id, room.level));
  }

  canReceiveSponsors(): boolean {
    return this.getRoomLevel(ROOM_SPONSORS) >= LEVEL_SPONSORS;
  }

  getRoomEffect(effectId: string): number {
    return sum(Object.values(this.sportsComplex.roomsBought).flatMap(
      room => room.effects.filter(([id]) => id === effectId).map(([, value]) => value)));
  }

  /** Some activities have been added to the rooms after the old saves. */
  private updateActivitiesRooms(): void {
    // The levels of this treatment depend on the rooms
    removeFrom(this.unlockedActivities, 'reeducation');
    const rename = (ids: string[]) => ids.map(id => OLD_ACTIVITIES[id] ?? id);
    this.unlockedActivities = [...new Set(rename(this.unlockedActivities))];
    for (const room of Object.values(this.sportsComplex.roomsBought)) {
      addOnce(this.unlockedActivities, room.unlockedActivities);
    }
    for (const room of Object.values(this.sportsComplex.roomsBought)) {
      for (const level of range(room.level).map(index => index + 1)) {
        addOnce(this.unlockedActivities, ROOMS[room.id][level].unlocked_activities ?? []);
      }
    }
    if (this.areCompetitionsUnlocked()) {
      addOnce(this.unlockedActivities, ['competition_national_2']);
    }
    this.updateOfficialTrainings();
    this.replaceShadyActivities();
  }

  /** The levels of the Hall of Champions did not give access to the same trainings before. */
  private updateOfficialTrainings(): void {
    const roomLevel = this.getRoomLevel(ROOM_SPORTS_CATEGORY_3);
    const isLocked = (id: string) => /^sports_3_.*training_/.test(id) &&
      !this.unlockedActivities.includes(id.replace(/_.*_training/, '_3_training'));
    Object.entries(ROOMS[ROOM_SPORTS_CATEGORY_3])
      .filter(([level]) => Number(level) > roomLevel)
      .flatMap(([, { unlocked_activities: ids = [] }]) => ids)
      .forEach(id => removeFrom(this.unlockedActivities, id));
    // Give the best training which is still possible
    const replace = (ids: string[]) => ids.map(
      id => isLocked(id) ? id.replace(/\d+$/, String(roomLevel)) : id);
    for (const athlete of this.team) {
      athlete.replaceActivities(replace);
    }
  }

  /** Phil has found honest activities for the room of Narcisse, after the ending of Ariane. */
  hasHonestActivities(): boolean {
    return this.ending === 'ariane';
  }

  /** Activities unlocked by a level of a room, depending on the ending. */
  getRoomActivities(roomId: string, level: number): string[] {
    const { unlocked_activities: ids = [], honest_activities: honestIds } = ROOMS[roomId][level];
    return this.hasHonestActivities() && honestIds !== undefined ? honestIds : ids;
  }

  replaceShadyActivities(): void {
    if (!this.hasHonestActivities()) {
      return;
    }
    const replace = (ids: string[]) => ids.map(id => HONEST_ACTIVITIES[id] ?? id);
    this.unlockedActivities = [...new Set(replace(this.unlockedActivities))];
    for (const athlete of this.team) {
      athlete.replaceActivities(replace);
    }
  }

  /** Buy the next level of a room or of the sports complex. */
  buyRoom(roomId: string): void {
    if (roomId === 'sports_complex') {
      this.sportsComplex.level += 1;
      this.money -= SPORTS_COMPLEX_LEVELS[this.sportsComplex.level].price;
    } else {
      const room = this.sportsComplex.buyRoom(roomId);
      this.money -= room.price;
      addOnce(this.unlockedActivities, this.getRoomActivities(roomId, room.level));
      // Otherwise its director shows how it works
      if (roomId === ROOM_CENTER && room.level === 1 &&
          !this.seenDialogs.includes('clio_agency')) {
        this.pendingTutorials.push('center');
      }
    }
    this.updateAthletesBonus();
    // The new room may offer better activities
    updateAutomaticPlannings(this);
  }

  /* Medals */

  getMedalsFromEdition(edition: number): Medal[] {
    return this.medals.filter(medal => medal.edition === edition).sort((first, second) =>
      compareTexts(second.sport_id, first.sport_id) ||
      compareTexts(second.athlete_id, first.athlete_id));
  }

  getMedalsFromAthlete(athleteId: string): Medal[] {
    return this.medals.filter(medal => medal.athlete_id === athleteId).sort((first, second) =>
      compareTexts(second.sport_id, first.sport_id) || second.edition - first.edition);
  }

  /** Medals of a sport, beginning with the last edition and with the best ones of each edition. */
  getMedalsFromSport(sportId: string): Medal[] {
    return this.medals.filter(medal => medal.sport_id === sportId).sort((first, second) =>
      second.edition - first.edition ||
      ORDER_MEDALS.indexOf(first.type_medal) - ORDER_MEDALS.indexOf(second.type_medal) ||
      compareTexts(first.athlete_id, second.athlete_id));
  }

  getBestMedal(sportId: string, athleteId?: string): Medal | null {
    return minBy(
      this.getMedalsFromSport(sportId).filter(
        medal => athleteId === undefined || medal.athlete_id === athleteId),
      medal => ORDER_MEDALS.indexOf(medal.type_medal)) ?? null;
  }

  /** The recent medals of the user attract better rivals. */
  getPrestigeFactor(sportId: string): number {
    const firstEdition = this.currentEdition - NUMBER_EDITIONS_PRESTIGE;
    const bestMedals: Record<number, number> = {};
    for (const medal of this.getMedalsFromSport(sportId)) {
      if (medal.edition >= firstEdition) {
        bestMedals[medal.edition] = Math.max(
          bestMedals[medal.edition] ?? 0, PRESTIGE_MEDALS[medal.type_medal]);
      }
    }
    return 1 + Math.min(sum(Object.values(bestMedals)), MAX_PRESTIGE);
  }

  winMedal(sportId: string, athleteId: string, type: MedalType, edition: number): void {
    this.medals.push({
      type_medal: type,
      edition,
      athlete_id: athleteId,
      sport_id: sportId,
      type_edition: 'summer',
    });
  }

  /* Competitions */

  /** Number of victories in a competition that the rivals still remember. */
  getNumberTitles(activityId: string): number {
    const { titles = 0, date = 0 } = this.competitions[activityId] ?? {};
    const timeSinceVictory = this.date - date;
    // The old saves can contain more victories than the current limit
    return Math.max(
      Math.min(titles, MAX_TITLES) - Math.floor(timeSinceVictory / TIME_TITLE_FORGOTTEN), 0);
  }

  /** Multiplier of the level of the rivals, who want to beat the title holder. */
  getTitleFactor(activityId: string): number {
    return 1 + TITLE_PER_VICTORY * this.getNumberTitles(activityId);
  }

  getCompetition(activityId: string): Competition {
    this.competitions[activityId] ??= {};
    return this.competitions[activityId];
  }

  winCompetition(activityId: string): void {
    const competition = this.getCompetition(activityId);
    const oldTitles = competition.titles ?? 0;
    competition.titles = Math.min(this.getNumberTitles(activityId) + 1, MAX_TITLES);
    competition.date = this.date;
    // Contrary to the titles, the victories are never forgotten
    competition.victories = (competition.victories ?? oldTitles) + 1;
  }

  /** Whether another athlete represents Elysia in a competition. */
  isCompetitionTaken(activityId: string, athlete: Athlete): boolean {
    return ACTIVITIES[activityId].category === 'competition' && this.team.some(
      other => other.id !== athlete.id && other.currentPlanning[0] === activityId);
  }

  /** Check that an activity is not a competition out of season or with another athlete. */
  isActivityOpen(activityId: string, athlete: Athlete): boolean {
    return ACTIVITIES[activityId].category !== 'competition' ||
      (this.isCompetitionSeason() && !this.isCompetitionTaken(activityId, athlete));
  }

  /* Next trimester */

  /**
   * Apply the plannings and go to the next trimester.
   *
   * After the FIGHT, nobody follows any planning: the whole team was there, in the events or in the
   * stands.
   */
  goToNextTrimester(isFight = false): MainAction {
    this.trimesterReport = [];
    this.competitionResults = [];
    this.updateAthletesBonus();
    if (!isFight) {
      rememberBalances(this);
    }
    const activeAthletes = isFight ? [] : [...this.team];

    // Update the money due to salaries and activities, before the athletes progress
    this.money += isFight
      ? -this.totalSalaries : sum(activeAthletes.map(athlete => athlete.getTrimesterMoney()));

    this.rememberSkills();
    // The user is told who recovers during the trimester, with a treatment or not
    const healthIssues = new Map(this.team.filter(athlete => athlete.isHurt).map(
      athlete => [athlete.id, athlete.health.type_injury]));

    for (const athlete of activeAthletes) {
      for (const activity of athlete.getEffectivePlanning()) {
        activity.apply(athlete, this);
        this.firstPerformers[activity.id] ??= athlete.id;
      }
    }
    this.finishCompetitions();

    // Narcisse does his best to promote the sport in research
    const researchedSport = this.getResearchedSport();
    if (researchedSport !== null) {
      this.progressInResearch(this.getLobbyingProgress(researchedSport));
    }

    this.updateHurtAthletes(healthIssues);
    // The athletes who have just recovered can enjoy at least one trimester
    this.updateHealthAthletes([...healthIssues.keys()]);
    this.experienceBonus = 0;
    this.updateAthletesBonus();

    if (this.trimester === 4) {
      this.trimester = 1;
      this.year += 1;
      this.beginNewYear();
    } else {
      this.trimester += 1;
    }
    this.handleUnpaidAthletes();
    this.cleanPlannings();
    return this.getMainAction();
  }

  private rememberSkills(): void {
    // The sports where the athletes were beginners, to reward their progress
    for (const sport of this.team.flatMap(athlete => Object.values(athlete.sports))) {
      if (sport.points < POINTS_PER_RANK) {
        sport.is_beginner = true;
      }
    }
    const athlete = this.getFirstAthlete();
    this.previousSkills = athlete === null ? {} : {
      athlete_id: athlete.id,
      points: Object.fromEntries(athlete.getSkills().map(([id, skill]) => [id, skill.points])),
    };
  }

  private finishCompetitions(): void {
    this.keepBestCounter(
      'season_podiums', this.competitionResults.filter(result => result.money > 0).length);
    // The details are revealed with an animation
    const money = sum(this.competitionResults.map(result => result.money));
    if (money > 0) {
      this.addToReport('competitions_money', { MONEY: money });
    }
  }

  private updateHurtAthletes(healthIssues: Map<string, string>): void {
    for (const athlete of this.team) {
      athlete.finishTrimester();
      const healthIssue = healthIssues.get(athlete.id);
      if (healthIssue !== undefined && !athlete.isHurt) {
        this.addToReport(
          `${healthIssue.split('_')[0]}_healed`, { NAME: athlete.fullName, HEALTH: healthIssue });
      }
      if (athlete.isInjured) {
        athlete.losePointsInjury();
        this.addToReport(
          'injury_goes_on', { NAME: athlete.fullName, POINTS: POINTS_LOST_INJURY });
      }
    }
  }

  /** Choose randomly the athletes who become ill or injured during the trimester. */
  private updateHealthAthletes(protectedIds: string[]): void {
    for (const athlete of this.team) {
      if (athlete.isHurt || protectedIds.includes(athlete.id)) {
        continue;
      }
      if (this.unlockedModes.includes('injury') && random() < athlete.getProbabilityInjury()) {
        this.hurtAthlete(athlete, 'injury');
        // The athlete will have to rest
        athlete.injuryRisk = 0;
      } else if (this.unlockedModes.includes('illness') &&
          random() < athlete.getProbabilityIllness()) {
        this.hurtAthlete(athlete, 'illness');
      }
    }
  }

  /** Make an athlete unavailable, because of a random health issue. */
  hurtAthlete(athlete: Athlete, type: HealthType, timeAbsent?: number): void {
    const issues = type === 'injury' ? INJURIES : ILLNESSES;
    const names = Object.keys(issues);
    // The most serious issues are the rarest ones
    const name = chooseWeighted(names, names.map(id => 1 / issues[id][1]));
    const time = timeAbsent ?? randomInteger(...issues[name]);
    athlete.makeUnavailable(name, time);
    updateTreatment(this, athlete);
    // The injuries reduce the skills, contrary to the illnesses. The points of the next trimesters
    // are lost later, only if the athlete is not healed
    if (type === 'injury') {
      athlete.losePointsInjury();
    }
    this.addToReport(type, {
      NAME: athlete.fullName, HEALTH: name, TIME: time, POINTS: POINTS_LOST_INJURY,
    });
  }

  private beginNewYear(): void {
    for (const athlete of this.team) {
      athlete.age += 1;
      if (this.unlockedModes.includes('grow_old')) {
        athlete.growOld();
        if (athlete.age === AGE_BEGIN_GROW_OLD + 1) {
          this.addToReport('decline', { NAME: athlete.fullName, AGE: athlete.age });
        }
      }
    }
    // Olympe supports the sports complex every year
    if (this.year >= YEAR_BEGIN_SUBSIDY) {
      const factor = this.heritage === 'subsidies' ? HERITAGE_SUBSIDIES : 1;
      const subsidy = factor * SUBSIDY_PER_LEVEL[this.difficulty] * this.sportsComplex.level;
      this.money += subsidy;
      this.addToReport('subsidy', { MONEY: subsidy });
    }
    // The oldest athletes retire
    if (this.unlockedModes.includes('retirement')) {
      for (const athlete of [...this.team]) {
        if (athlete.age >= AGE_RETIREMENT) {
          this.removeFromTeam(athlete, this.retiredTeam);
          this.addToReport('retirement', { NAME: athlete.fullName, AGE: athlete.age });
        }
      }
    }
  }

  /**
   * Replace the activities that can not be performed, and the competitions that are already taken
   * or finished.
   */
  cleanPlannings(): void {
    const competitions = new Set<string>();
    for (const athlete of this.team) {
      if (!athlete.canFollowPlanning()) {
        athlete.currentPlanning = getNextPlanning(this, athlete);
      }
      const [activityId] = athlete.currentPlanning;
      if (ACTIVITIES[activityId].category !== 'competition') {
        continue;
      }
      if (competitions.has(activityId) || !this.isCompetitionSeason()) {
        athlete.currentPlanning = getNextPlanning(this, athlete);
      } else {
        competitions.add(activityId);
      }
    }
    // The money left depends on the plannings of the other athletes
    this.team.forEach(athlete => updateTreatment(this, athlete));
    releaseTrainedAthletes(this);
    updateAutomaticPlannings(this);
  }

  /** Points won by the first athlete in each skill during the last trimester. */
  getFirstAthleteProgress(): Record<string, number> {
    const athlete = this.getFirstAthlete();
    const { athlete_id: athleteId, points = {} } = this.previousSkills;
    if (athlete === null || athlete.id !== athleteId) {
      return {};
    }
    return Object.fromEntries(athlete.getSkills()
      .map(([id, skill]): [string, number] => [id, skill.points - (points[id] ?? 0)])
      .filter(([, gain]) => gain > 0));
  }

  /* Inscriptions to the FIGHT */

  get isFightStarted(): boolean {
    return Object.keys(this.fightState).length > 0;
  }

  get hasFightResults(): boolean {
    return Object.keys(this.fightResults).length > 0;
  }

  /** Total price of the inscriptions, or price for one sport. */
  computeSelectionPrice(sportId?: string): number {
    const sports = sportId === undefined ? Object.keys(this.selectedAthletesSummer) : [sportId];
    return sum(sports.map(id =>
      PRICE_FIGHT_SELECTION[SPORTS[id].category] * this.selectedAthletesSummer[id].length));
  }

  /** Money left after the FIGHT without any reward, once the salaries are paid. */
  getMoneyAfterFight(): number {
    return this.money - this.computeSelectionPrice() - this.totalSalaries;
  }

  isAthleteSelected(athlete: Athlete, sportId: string): boolean {
    return this.selectedAthletesSummer[sportId].includes(athlete.id);
  }

  /** Whether the inscription of an athlete can be changed. */
  canSelectAthlete(athlete: Athlete, sportId: string): boolean {
    if (athlete.isHurt) {
      return false;
    }
    if (this.isAthleteSelected(athlete, sportId)) {
      return true;
    }
    const price = PRICE_FIGHT_SELECTION[SPORTS[sportId].category];
    return this.selectedAthletesSummer[sportId].length < MAX_ATHLETES_TO_SELECT &&
      this.money - this.computeSelectionPrice() - price >= 0;
  }

  toggleSelection(athleteId: string, sportId: string): void {
    const list = this.selectedAthletesSummer[sportId];
    if (list.includes(athleteId)) {
      removeFrom(list, athleteId);
    } else {
      list.push(athleteId);
    }
  }
}

/** Year of an edition of the FIGHT. */
export const getMedalYear = ({ edition, type_edition: type }: Medal) =>
  (edition - (type === 'winter' ? 0.5 : 0)) * YEARS_BETWEEN_EDITIONS;
