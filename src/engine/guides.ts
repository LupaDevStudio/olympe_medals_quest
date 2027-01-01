/** Guides showing to the user what to do, when something new is introduced by the story. */
import { ACTIVITIES } from './activities';
import type { Athlete } from './athlete';
import { AUTOMATIONS, getAutomaticAthletes, getAutomationRoom, isAutomationUnlocked } from './automation';
import { SPORTS } from './data';
import type { Game } from './game';
import { maxBy } from './math';
import { getCenterSports } from './trainingCenter';
import type { ActivityCategory, AutomationId } from './types';
import { MenuId, mustChooseSport } from './tasks';

type PlanningGuide = {
  dialog: string;
  /** Year and trimester. */
  date: [number, number];
  /** Category of the activity to choose, nothing to change if it is `null`. */
  category: ActivityCategory | null;
  /** Position in the planning, the three months being concerned if it is `null`. */
  position: number | null;
};

/** Plannings asked at the beginning of the story. */
export const PLANNING_GUIDES: Record<string, PlanningGuide> = {
  training: {
    dialog: 'hector_sports_activities', date: [3, 1], category: null, position: null },
  skills: {
    dialog: 'hector_skills_activities', date: [3, 2], category: 'stats', position: null },
  job: { dialog: 'hector_jobs_activities', date: [3, 3], category: 'job', position: 0 },
  vacation: { dialog: 'hector_fatigue', date: [4, 1], category: 'break', position: null },
};
/** Dialog of the first character who wants to talk to the user. */
const FIRST_MEETING = 'olympe_first_donation';

type MenuGuide = {
  /** Dialog launching the guide at a given date, otherwise it is launched by an effect. */
  dialog?: string;
  date?: [number, number];
  menu?: MenuId;
  tab?: string;
};
/** Menus to discover, once the dialog introducing them has been seen. */
export const MENU_GUIDES: Record<string, MenuGuide> = {
  recruit: { dialog: 'hector_recruit', date: [5, 1], menu: 'team', tab: 'recruit' },
  objectives: { dialog: 'olympe_missions', date: [5, 2], menu: 'objectives' },
  sports_complex: { dialog: 'ariane_interviews', date: [5, 3], menu: 'sports_complex' },
  distribution: { menu: 'team', tab: 'distribution' },
};

/** Place of the explanations displayed in the popup used to choose an activity. */
export const PLACE_ACTIVITY_POPUP = 'activity_popup';

export type Explanation = {
  /** Name of a screen, or of a popup. */
  place: string;
  character: string;
  /** Tutorials introducing it, the ones with the same id by default. */
  tutorials?: string[];
  /** Message of each step, and part of the screen that it shows. */
  steps: [string, string][];
};

/**
 * Explanations displayed the first time that the user opens a screen, once their tutorials have
 * been unlocked by the story.
 */
export const EXPLANATIONS: Record<string, Explanation> = {
  planning: {
    place: 'planification',
    character: 'hector',
    steps: [['planning_months', 'planning_card'], ['planning_budget', 'budget']],
  },
  // Only for the users who have bought the academy without knowing its director
  center: {
    place: 'schedule',
    character: 'hector',
    steps: [['center_hector', 'automation_center']],
  },
  agency_settings: {
    place: 'sports_complex',
    character: 'clio',
    steps: [['agency_settings', `room_${getAutomationRoom('agency')}`]],
  },
  center_settings: {
    place: 'sports_complex',
    character: 'clio',
    steps: [['center_settings', `room_${getAutomationRoom('center')}`]],
  },
  skills: {
    place: 'schedule',
    character: 'hector',
    steps: [['skills_flames', 'flames'], ['skills_performance', 'skills']],
  },
  fatigue: {
    place: 'schedule',
    character: 'hector',
    steps: [['fatigue_effects', 'fatigue'], ['fatigue_rest', 'fatigue']],
  },
  event: {
    place: 'competition_event',
    character: 'hector',
    steps: [
      ['event_rounds', 'tactic_card'], ['event_tactics', 'tactics'], ['event_advice', 'ranking']],
  },
  research: {
    place: 'sports_menu',
    character: 'narcisse',
    steps: [['research_duration', 'sports_tree'], ['research_single', 'sports_tree']],
  },
  learn_sport: {
    place: PLACE_ACTIVITY_POPUP,
    character: 'narcisse',
    steps: [['learn_sport_category', 'learn_sport'], ['learn_sport_level', 'learn_sport']],
  },
  recruit: {
    place: 'recruit',
    character: 'hector',
    tutorials: ['recruit', 'traits'],
    steps: [
      ['recruit_price', 'recruit_price'], ['recruit_sport', 'recruit_portrait'],
      ['recruit_trait', 'recruit_information'], ['recruit_places', 'recruit_card']],
  },
  transfer: {
    place: 'sports_menu',
    character: 'narcisse',
    steps: [['transfer_links', 'sport_level_2']],
  },
  transfer_steps: {
    place: PLACE_ACTIVITY_POPUP,
    character: 'hector',
    steps: [['transfer_category', 'transfer_sport']],
  },
  sports_complex: {
    place: 'sports_complex',
    character: 'ariane',
    steps: [
      ['sports_complex_room', 'room_conference_room'],
      ['sports_complex_extension', 'room_sports_complex']],
  },
  reputation: {
    place: 'schedule',
    character: 'ariane',
    steps: [['reputation_gain', 'reputation'], ['reputation_effects', 'reputation']],
  },
  salary: {
    place: 'athlete',
    character: 'hector',
    steps: [['salary_raise', 'salary'], ['salary_age', 'potential']],
  },
  competitions: {
    place: 'season_inscriptions',
    character: 'hector',
    steps: [
      ['competitions_category', 'season_rewards'], ['competitions_details', 'season_national'],
      ['competitions_unique', 'season_national']],
  },
  illness: {
    place: 'schedule',
    character: 'diana',
    steps: [['illness_risk', 'fatigue'], ['illness_cure', 'fatigue']],
  },
  distribution: {
    place: 'distribution',
    character: 'narcisse',
    steps: [
      ['distribution_covered', 'distribution_covered'], ['distribution_tile', 'distribution_tile']],
  },
  official_sports: {
    place: 'sports_menu',
    character: 'olympe',
    steps: [['official_sports_links', 'sport_level_3']],
  },
  injury: {
    place: 'schedule',
    character: 'diana',
    steps: [['injury_risk', 'injury_risk'], ['injury_care', 'injury_risk']],
  },
  scouting: {
    place: 'competition_inscriptions',
    character: 'narcisse',
    steps: [['scouting_button', 'scouting']],
  },
};
/** Only tutorial still displayed in a popup, at the end of the story. */
export const POPUP_TUTORIALS = ['endless'];
/** Guides finished when the state of the game changes, and not when a screen is displayed. */
export const STATE_GUIDES = ['talk', ...Object.keys(PLANNING_GUIDES), 'inscription', 'sport'];

/** Guides showing how to entrust a first athlete to each building, with the same ids. */
export const isAutomationGuide = (guideId: string): guideId is AutomationId =>
  (AUTOMATIONS as string[]).includes(guideId);

/** Whether an athlete can be entrusted to a building, without leaving another one before. */
export const canBeEntrusted = (game: Game, athlete: Athlete, id: AutomationId): boolean =>
  athlete.automation === null && isAutomationUnlocked(game, id) &&
  (id === 'agency' || getCenterSports(game, athlete).length > 0);

/** A building is discovered once an athlete has been entrusted: its settings can be explained. */
export function finishAutomationGuide(game: Game, id: AutomationId): void {
  const tutorialId = `${id}_settings`;
  if (!game.pendingTutorials.includes(tutorialId)) {
    game.pendingTutorials.push(tutorialId);
  }
}

/** Guide showing how to pin the sports on the portrait of an athlete. */
export const GUIDE_PIN = 'pin';

/** Best sport which is not on the portrait of an athlete, `null` if there is not any. */
export function getSportToPin(game: Game, athlete: Athlete): string | null {
  const displayed = athlete.getDisplayedSports(game.unlockedSports);
  const others = Object.keys(athlete.sports).filter(id => !displayed.includes(id));
  return maxBy(others, id => athlete.sports[id].points) ?? null;
}

/** Athlete whose planning is explained, only while there is nobody else in the team. */
export function getGuidedAthlete(game: Game): Athlete | null {
  return game.team.length !== 1 || game.team[0].isHurt ? null : game.team[0];
}

/** Activity advised by the dialog, if any of them is not possible. */
export function getGuidedActivity(guideId: string, athlete: Athlete): string | null {
  if (guideId !== 'skills') {
    return null;
  }
  // The dialog advises the first skill of the sport
  const [sportId] = Object.keys(athlete.sports);
  return `stats_${SPORTS[sportId].stats[0]}_1`;
}

export function isPlanningReady(guideId: string, athlete: Athlete): boolean {
  const { category, position } = PLANNING_GUIDES[guideId];
  if (category === null) {
    return true;
  }
  const guidedActivity = getGuidedActivity(guideId, athlete);
  const isMatching = (id: string) => ACTIVITIES[id].category === category &&
    (guidedActivity === null || guidedActivity === id);
  return position === null
    ? athlete.currentPlanning.every(isMatching) : athlete.currentPlanning.some(isMatching);
}

const getTutorials = (explanationId: string) =>
  EXPLANATIONS[explanationId].tutorials ?? [explanationId];

export function getPendingExplanations(game: Game, place: string): string[] {
  return Object.keys(EXPLANATIONS).filter(id => EXPLANATIONS[id].place === place &&
    getTutorials(id).some(tutorialId => game.pendingTutorials.includes(tutorialId)));
}

export function finishExplanation(game: Game, explanationId: string): void {
  const tutorials = getTutorials(explanationId);
  game.pendingTutorials = game.pendingTutorials.filter(id => !tutorials.includes(id));
}

/** Get the guide to follow now, `null` if the user knows what to do. */
export function getCurrentGuide(game: Game): string | null {
  const isNow = ([year, trimester]: [number, number]) =>
    game.year === year && game.trimester === trimester;
  const candidates: string[] = [];
  // Only the first character to meet: the user knows what to do for the next ones
  if (game.notificationsList.includes(FIRST_MEETING)) {
    candidates.push('talk');
  }

  // The characters and the decisions come before the planning
  const isFree = game.notificationsList.length === 0 && game.dilemma === null;
  const isFight = game.getMainAction() !== 'plan';
  if (isFree) {
    for (const [id, { date, dialog }] of Object.entries(PLANNING_GUIDES)) {
      if (isNow(date) && game.seenDialogs.includes(dialog) && getGuidedAthlete(game) !== null) {
        candidates.push(id);
      }
    }
    if (isFight && game.currentEdition === 1 && !game.isFightStarted && !game.hasFightResults) {
      candidates.push('inscription');
    }
    if (mustChooseSport(game)) {
      candidates.push('sport');
    }
  }

  if (!isFight) {
    // A new menu is shown just after its dialog, even if someone else is waiting
    for (const [id, { date, dialog, menu }] of Object.entries(MENU_GUIDES)) {
      if (date !== undefined && isNow(date) && game.seenDialogs.includes(dialog!) &&
          (isFree || menu !== undefined)) {
        candidates.push(id);
      }
    }
    // The planning can only be chosen once everybody has been listened to
    candidates.push(...game.pendingGuides.filter(id => !isAutomationGuide(id) || (isFree &&
      (getAutomaticAthletes(game, id).length > 0 ||
        game.team.some(athlete => canBeEntrusted(game, athlete, id))))));
  }
  return candidates.find(id => !game.finishedGuides.includes(id)) ?? null;
}
