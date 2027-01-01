/** Director of the job agency and of the academy, who shows how to entrust an athlete. */
import { act } from 'react-test-renderer';

import { startAutomation, stopAutomation } from '../src/engine/automation';
import { addImmediateNotifications, applyDialog } from '../src/engine/events';
import { Game } from '../src/engine/game';
import { getCurrentGuide } from '../src/engine/guides';
import { USER_DATA } from '../src/engine/userData';
import { GUIDES } from '../src/guides/steps';
import { LANGUAGES, Language, getContent, TEXT } from '../src/i18n/text';
import { closeApp, createGame, goTo, openApp, press } from './helpers/interface';

function createAgency() {
  const game = createGame({ year: 9, trimester: 1, money: 1e6 });
  game.sportsComplex.buyRoom('job_room');
  game.unlockedActivities.push('vacation', 'basic_job', 'sports_1_training_1');
  game.team.forEach(({ sports }) => { sports[game.firstSport] = { points: 5, learning_rate: 1 }; });
  // Nothing else has to be explained
  game.pendingTutorials = [];
  game.finishedGuides = ['talk', 'sport', 'sponsors', 'pin'];
  game.unlockedCharacters.push('simon');
  return game;
}

function getStep() {
  let step: ReturnType<typeof GUIDES.getStep> = null;
  act(() => { step = GUIDES.getStep(); });
  return step;
}

function expectExplanation(messageId: string, target: string) {
  expect(getStep()).toMatchObject({
    messageId, targets: [target], characterId: 'clio', isExplanation: true });
  GUIDES.closeExplanation(messageId);
}

test('Clio presents the agency, then she is given the academy', () => {
  const game = createAgency();
  while (game.team.length < 8) {
    game.team.push(createGame().team[0]);
  }
  expect(addImmediateNotifications(game)).toContain('clio_agency');
  game.sportsComplex.buyRoom('training_center');
  expect(addImmediateNotifications(game)).not.toContain('clio_academy');
  applyDialog(game, 'clio_agency');
  expect(game.unlockedCharacters).toContain('clio');
  expect(game.unlockedModes).toContain('agency');
  expect(game.pendingGuides).toContain('agency');
  expect(addImmediateNotifications(game)).toContain('clio_academy');
  applyDialog(game, 'clio_academy');
  expect(game.pendingGuides).toContain('center');
  const loaded = new Game(JSON.parse(JSON.stringify(game.export())));
  expect(loaded.pendingGuides).toEqual(game.pendingGuides);
});

test('the academy is explained by Hector only to the users who do not know Clio', () => {
  for (const [characters, expected] of [[[], true], [['clio'], false]] as const) {
    const game = createAgency();
    game.unlockedCharacters.push(...characters);
    game.buyRoom('training_center');
    expect(game.pendingTutorials.includes('center')).toBe(expected);
  }
});

test.each(['agency', 'center'] as const)('the whole guide of the %s is followed', async id => {
  const game = createAgency();
  game.sportsComplex.buyRoom('training_center');
  game.unlockedModes.push('agency');
  game.pendingGuides.push(id);
  const [athlete] = game.team;
  await openApp(game);
  USER_DATA.settings.tutorial = true;
  await goTo('game');
  expect(getStep()).toMatchObject({
    messageId: `${id}_begin`, targets: ['main_button'], characterId: 'clio' });
  await goTo('planification');
  expectExplanation(`${id}_card`, `planning_${athlete.id}`);
  // Any athlete can then be chosen
  expect(getStep()).toBeNull();
  await goTo('schedule', { athlete });
  expect(getStep()).toMatchObject({
    messageId: `${id}_button`, targets: [`automation_${id}`], isExplanation: false });
  await press(TEXT.data.automation.start[id]);
  if (id === 'center') {
    expect(getStep()).toBeNull();
    await press(TEXT.data.popup.validate);
  }
  expect(athlete.automation).toBe(id);
  expectExplanation(`${id}_planning`, 'planning');
  expectExplanation(`${id}_stop`, 'automation_stop');
  expect(getStep()).toBeNull();
  await goTo('planification');
  expectExplanation(`${id}_tab`, `tab_planning_${id}`);
  expect(getStep()).toBeNull();
  expect(game.finishedGuides).toContain(id);
  // The settings are explained during the next visit of the rooms
  await goTo('sports_complex');
  expectExplanation(`${id}_settings`, id === 'agency' ? 'room_job_room' : 'room_training_center');
  expect(getStep()).toBeNull();
  expect(game.pendingTutorials).toEqual([]);
  await closeApp();
});

test('the user is free if the athlete is immediately taken back', async () => {
  const game = createAgency();
  game.unlockedModes.push('agency');
  game.pendingGuides.push('agency');
  const [athlete] = game.team;
  await openApp(game);
  USER_DATA.settings.tutorial = true;
  startAutomation(game, athlete, 'agency');
  await goTo('schedule', { athlete });
  expectExplanation('agency_planning', 'planning');
  stopAutomation(game, athlete);
  expect(getStep()).toBeNull();
  expect(game.finishedGuides).toContain('agency');
  await closeApp();
});

test('the guide waits for the characters and for an athlete who can be entrusted', () => {
  const game = createAgency();
  game.unlockedModes.push('agency');
  game.pendingGuides.push('agency');
  expect(getCurrentGuide(game)).toBe('agency');
  game.notificationsList = ['hector_fire'];
  expect(getCurrentGuide(game)).toBeNull();
  game.notificationsList = [];
  game.team.forEach(athlete => { athlete.automation = 'center'; });
  expect(getCurrentGuide(game)).toBeNull();
});

test.each(Object.keys(LANGUAGES) as Language[])('Clio talks in her tutorials in %s', language => {
  const { guides } = getContent(language).data;
  for (const id of ['agency', 'center']) {
    for (const step of ['begin', 'card', 'button', 'planning', 'stop', 'tab', 'settings']) {
      expect(guides[`${id}_${step}`]).toBeTruthy();
    }
  }
});
