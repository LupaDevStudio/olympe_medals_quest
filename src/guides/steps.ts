/** Next thing to show to the user: what to do now, or explanation of something new. */
import { ROUTER, ScreenId, ScreensParams } from '../app/router';
import { OVERLAYS } from '../app/overlays';
import { SESSION } from '../app/session';
import { SPORTS, SPORTS_IDS } from '../engine/data';
import { getAutomaticAthletes } from '../engine/automation';
import type { Game } from '../engine/game';
import type { AutomationId } from '../engine/types';
import {
  canBeEntrusted, EXPLANATIONS, finishAutomationGuide, finishExplanation, getCurrentGuide, getGuidedActivity, getGuidedAthlete,
  getPendingExplanations, getSportToPin, GUIDE_PIN, isAutomationGuide, isPlanningReady, MENU_GUIDES,
  PLACE_ACTIVITY_POPUP, PLANNING_GUIDES,
  STATE_GUIDES,
} from '../engine/guides';
import { TEXT } from '../i18n/text';
import { getAthletesForFight } from '../engine/sorting';
import { USER_DATA } from '../engine/userData';
import { ACTIVITY_POPUP_STATE } from './popupState';
import { showSportInTree } from './sportsTree';
import { GuideTargetId, hasTarget, scrollToTarget } from './targets';

const DEFAULT_CHARACTER = 'hector';
const GUIDE_CHARACTERS: Record<string, string> = {
  talk: 'olympe', sport: 'narcisse', sports_complex: 'ariane',
  objectives: 'olympe', sponsors: 'narcisse', agency: 'clio', center: 'clio',
  distribution: 'narcisse',
};
const SCREENS_WITH_GUIDES: ScreenId[] = [
  'game', 'planification', 'schedule', 'team', 'recruit', 'distribution', 'sports_menu', 'sports_complex',
  'competition_inscriptions', 'season_inscriptions', 'competition_event', 'objectives', 'sponsors', 'athlete'];

export type GuideStep = {
  /** Elements that the user can touch, or which are being explained. */
  targets: GuideTargetId[];
  messageId: string;
  characterId: string;
  /** Name of the activity to choose, empty if the user is free. */
  activityName: string;
  /** Closed by touching the screen anywhere, contrary to the other steps. */
  isExplanation: boolean;
};
type Step = Partial<GuideStep> & Pick<GuideStep, 'targets' | 'messageId'>;

/** Only the targets which are displayed can be shown. */
const show = (messageId: string, ...targets: GuideTargetId[]): Step | null => {
  const displayed = targets.filter(hasTarget);
  return displayed.length === 0 ? null : { targets: displayed, messageId };
};

class GuideManager {
  private game: Game | null = null;
  private guideId: string | null = null;
  private explainedMessages = new Set<string>();
  /** Only one explanation is displayed at each visit of a screen. */
  private explainedVisit = -1;
  private lastScrolledTarget = '';

  /** Get what to display now, `null` if the user knows what to do. */
  getStep(): GuideStep | null {
    const { top } = OVERLAYS;
    const { id: screenId, key: visitKey } = ROUTER.current;
    const game = USER_DATA.games[SESSION.gameId];
    if (game === null || !SCREENS_WITH_GUIDES.includes(screenId) || !USER_DATA.settings.tutorial) {
      return null;
    }
    this.updateGuide(game);
    if (top?.isMenu) {
      return null;
    }
    const isActivityPopup = top !== undefined && ACTIVITY_POPUP_STATE.current !== null &&
      OVERLAYS.list.length === 1;
    let step: Step | null = null;
    if (top === undefined || isActivityPopup) {
      step = this.getExplanation(
        game, isActivityPopup ? PLACE_ACTIVITY_POPUP : screenId, visitKey);
    }
    step ??= this.getGuideStep(game, screenId, isActivityPopup) ?? this.getPinStep(game, visitKey);
    return step && {
      characterId: GUIDE_CHARACTERS[this.guideId ?? ''] ?? DEFAULT_CHARACTER, activityName: '',
      isExplanation: false, ...step,
    };
  }

  /** The user has read an explanation. */
  closeExplanation(messageId: string): void {
    this.explainedMessages.add(messageId);
  }

  /* State */

  private updateGuide(game: Game): void {
    const previousGuideId = game === this.game ? this.guideId : null;
    if (game !== this.game) {
      this.explainedMessages.clear();
    }
    this.game = game;
    this.guideId = getCurrentGuide(game);
    if (previousGuideId !== null && previousGuideId !== this.guideId &&
        STATE_GUIDES.includes(previousGuideId)) {
      this.finishGuide(game, previousGuideId);
    }
  }

  private finishGuide(game: Game, guideId: string): null {
    if (!game.finishedGuides.includes(guideId)) {
      game.finishedGuides.push(guideId);
      SESSION.save();
    }
    this.guideId = null;
    return null;
  }

  private explain(messageId: string, ...targets: GuideTargetId[]): Step | null {
    const step = this.explainedMessages.has(messageId) ? null : show(messageId, ...targets);
    return step && { ...step, isExplanation: true };
  }

  private scrollTo(target: GuideTargetId): void {
    const key = `${ROUTER.current.key}_${target}`;
    if (key !== this.lastScrolledTarget && hasTarget(target)) {
      this.lastScrolledTarget = key;
      scrollToTarget(target);
    }
  }

  /* Explanations */

  private getExplanation(game: Game, place: string, visitKey: number): Step | null {
    if (this.explainedVisit === visitKey) {
      return null;
    }
    for (const id of getPendingExplanations(game, place)) {
      const { steps, character } = EXPLANATIONS[id];
      const next = steps.find(([messageId]) => !this.explainedMessages.has(messageId));
      if (next === undefined) {
        finishExplanation(game, id);
        this.explainedVisit = visitKey;
        SESSION.save();
        return null;
      }
      // The explanation waits as long as there is nothing to show
      const step = this.explain(next[0], ...this.findTargets(game, next[1]));
      if (step !== null) {
        return { ...step, characterId: character };
      }
    }
    return null;
  }

  private findTargets(game: Game, id: string): GuideTargetId[] {
    if (id.startsWith('room_')) {
      this.scrollTo(id);
      return [id];
    }
    if (id.startsWith('distribution_')) {
      // The same sport is shown twice if all of them have somebody, or none of them
      const target = hasTarget(id) ? id : 'distribution_tile';
      this.scrollTo(target);
      return [target];
    }
    if (id.startsWith('sport_level_')) {
      const sports = SPORTS_IDS.filter(
        sportId => SPORTS[sportId].category === Number(id[id.length - 1]));
      showSportInTree(sports.find(sportId => game.isSportAvailable(sportId)) ?? sports[0]);
      return ['sports_tree'];
    }
    if (id === 'recruit_price' && hasTarget(id)) {
      // The salary is written below the card, contrary to the price
      return [id, 'recruit_information'];
    }
    if (id.startsWith('recruit_')) {
      return [hasTarget(id) ? id : 'recruit_card'];
    }
    if (['tactic_card', 'tactics', 'ranking'].includes(id)) {
      this.scrollTo(id === 'ranking' ? 'ranking_card' : 'tactic_card');
      return hasTarget('tactic_card') ? [id] : [];
    }
    if (id === 'flames') {
      return [hasTarget(id) ? id : 'skills'];
    }
    return this.findActivityTargets(id);
  }

  /** Parts of the popup used to choose an activity. */
  private findActivityTargets(id: string): GuideTargetId[] {
    const popup = ACTIVITY_POPUP_STATE.current;
    const hasActivity = (prefix: string) =>
      popup?.activities.some(activityId => activityId.startsWith(prefix)) ?? false;
    switch (id) {
      case 'learn_sport':
        return hasActivity('start_new_sport_') ? ['category_others'] : [];
      case 'transfer_sport':
        return hasActivity('transfer_sport_') ? ['category_others'] : [];
      default:
        return [id];
    }
  }

  /* Guides */

  private getGuideStep(game: Game, screenId: ScreenId, isActivityPopup: boolean): Step | null {
    const { guideId } = this;
    if (guideId === null) {
      return null;
    }
    if (isActivityPopup) {
      return this.getPopupStep(guideId);
    }
    if (OVERLAYS.top !== undefined) {
      // The popups have to be read
      return null;
    }
    if (guideId === 'sponsors') {
      return this.getSponsorsStep(game, screenId);
    }
    if (isAutomationGuide(guideId)) {
      return this.getAutomationStep(game, guideId, screenId);
    }
    if (screenId === 'game') {
      const { menu } = MENU_GUIDES[guideId] ?? {};
      return menu === undefined
        ? show(`${guideId}_begin`, 'main_button') : show(`${guideId}_menu`, `menu_${menu}`);
    }
    if (guideId in PLANNING_GUIDES) {
      return this.getPlanningStep(game, guideId, screenId);
    }
    if (guideId in MENU_GUIDES) {
      return this.getMenuStep(game, guideId, screenId);
    }
    if (guideId === 'sport' && screenId === 'sports_menu') {
      return show('sport_choice', 'sports_tree');
    }
    return guideId === 'inscription' && screenId === 'competition_inscriptions'
      ? this.getInscriptionStep(game) : null;
  }

  private getSponsorsStep(game: Game, screenId: ScreenId): Step | null {
    if (screenId === 'objectives') {
      return show('sponsors_tab', 'tab_sponsors');
    }
    if (screenId !== 'sponsors') {
      return show('sponsors_menu', 'menu_objectives');
    }
    for (const [messageId, target] of [
      ['sponsors_offer', 'offer_0'], ['sponsors_number', 'offers']]) {
      const step = this.explain(messageId, target);
      if (step !== null) {
        this.scrollTo(target);
        return step;
      }
    }
    return this.finishGuide(game, 'sponsors');
  }

  /** From the choice of the first athlete entrusted to a building, to the balance of the building. */
  private getAutomationStep(game: Game, id: AutomationId, screenId: ScreenId): Step | null {
    const hasAthletes = getAutomaticAthletes(game, id).length > 0;
    if (!hasAthletes && this.explainedMessages.has(`${id}_planning`)) {
      // The athlete has already been taken back
      finishAutomationGuide(game, id);
      return this.finishGuide(game, id);
    }
    if (screenId === 'game') {
      return hasAthletes ? null : show(`${id}_begin`, 'main_button');
    }
    if (screenId === 'planification') {
      if (!hasAthletes) {
        // The user can then scroll to choose any athlete
        const athlete = game.team.find(
          member => canBeEntrusted(game, member, id) && hasTarget(`planning_${member.id}`));
        return this.explain(
          `${id}_card`, athlete === undefined ? 'planning_card' : `planning_${athlete.id}`);
      }
      const step = this.explain(`${id}_tab`, `tab_planning_${id}`);
      if (step === null && this.explainedMessages.has(`${id}_tab`)) {
        finishAutomationGuide(game, id);
        return this.finishGuide(game, id);
      }
      return step;
    }
    if (ROUTER.current.id !== 'schedule') {
      return null;
    }
    const { athlete } = ROUTER.current.params as ScreensParams['schedule'];
    if (athlete.automation === id) {
      return this.explain(`${id}_planning`, 'planning') ??
        this.explain(`${id}_stop`, 'automation_stop');
    }
    return !hasAthletes && canBeEntrusted(game, athlete, id)
      ? show(`${id}_button`, `automation_${id}`) : null;
  }

  private getMenuStep(game: Game, guideId: string, screenId: ScreenId): Step | null {
    const { menu, tab } = MENU_GUIDES[guideId];
    if (screenId === (tab ?? menu)) {
      const step = guideId !== 'objectives' ? null
        : this.explain('objectives_missions', 'missions') ??
          this.explain('objectives_rewards', 'menu_objectives');
      return step ?? this.finishGuide(game, guideId);
    }
    return screenId === menu ? show(`${guideId}_tab`, `tab_${tab}`) : null;
  }

  private getPlanningStep(game: Game, guideId: string, screenId: ScreenId): Step | null {
    const athlete = getGuidedAthlete(game)!;
    const isReady = isPlanningReady(guideId, athlete);
    if (screenId === 'planification') {
      if (!isReady) {
        // The button is hidden if the card is folded
        const button = `planning_${athlete.id}`;
        return show('schedule', hasTarget(button) ? button : 'planning_card');
      }
      // Show the money after the salary
      const budgetStep = guideId === 'job' ? this.explain('job_budget', 'budget') : null;
      return budgetStep ?? show(`${guideId}_end`, 'validate_button');
    }
    if (screenId === 'schedule') {
      return isReady ? show('schedule_validate', 'schedule_validate')
        : show(`${guideId}_month`, `activity_${PLANNING_GUIDES[guideId].position ?? 0}`);
    }
    return null;
  }

  private getPopupStep(guideId: string): Step | null {
    const { category, position } = PLANNING_GUIDES[guideId] ?? {};
    const popup = ACTIVITY_POPUP_STATE.current!;
    if (!category || !hasTarget(`category_${category}`)) {
      return null;
    }
    if (popup.category !== category) {
      return show(`${guideId}_category`, `category_${category}`);
    }
    const guidedActivity = getGuidedActivity(guideId, popup.athlete);
    const activityName = popup.groups.find(
      ({ options }) => options.some(({ id }) => id === guidedActivity))?.name ?? '';
    const selectedName = popup.group.name;
    let step = show(`${guideId}_confirm`, 'confirm_all_button');
    if (activityName !== '' && activityName !== selectedName) {
      step = show('skills_activity', `group_${activityName}`);
    } else if (position !== null) {
      step = show(`${guideId}_confirm`, `group_${selectedName}`, 'confirm_button');
    }
    return step && { ...step, activityName };
  }

  /** Pin a sport from the profile of the first athlete who practises several ones. */
  private getPinStep(game: Game, visitKey: number): Step | null {
    const { current } = ROUTER;
    if (current.id !== 'athlete' || OVERLAYS.top !== undefined || this.guideId !== null ||
        game.finishedGuides.includes(GUIDE_PIN) || this.explainedVisit === visitKey) {
      return null;
    }
    const { athlete } = current.params as ScreensParams['athlete'];
    if (!game.team.includes(athlete) || Object.keys(athlete.sports).length < 2) {
      return null;
    }
    const hasPinned = game.team.some(({ pinnedSports }) => pinnedSports !== null);
    if (!this.explainedMessages.has('pin_portrait')) {
      // The user may have found how to do it alone
      return hasPinned ? this.finishGuide(game, GUIDE_PIN)
        : this.explain('pin_portrait', 'portrait');
    }
    if (hasPinned) {
      this.scrollTo('portrait');
      return this.explain('pin_end', 'portrait') ?? this.finishGuide(game, GUIDE_PIN);
    }
    const sportId = getSportToPin(game, athlete);
    if (sportId === null) {
      return null;
    }
    const target = `pin_${sportId}`;
    this.scrollTo(target);
    const step = show('pin_sport', target);
    return step && { ...step, activityName: TEXT.data.sports[sportId].name };
  }

  private getInscriptionStep(game: Game): Step | null {
    const sportId = game.firstSport;
    if (game.selectedAthletesSummer[sportId].length > 0) {
      return show('inscription_validate', 'validate_button');
    }
    const athlete = getAthletesForFight(game.team, sportId).find(other =>
      game.canSelectAthlete(other, sportId) && hasTarget(`inscription_${other.id}`));
    if (athlete === undefined) {
      return null;
    }
    // The button can be below the visible part of the list
    this.scrollTo(`inscription_${athlete.id}`);
    return show('inscription_athlete', `inscription_${athlete.id}`);
  }
}

export const GUIDES = new GuideManager();
