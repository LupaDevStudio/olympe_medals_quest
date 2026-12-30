/** Play a whole game again, from the list of the actions of the user. */
import {
  estimateProbabilities, finishFight, playRound, prepareRivals, scoutSport, selectBestAthletes,
  startFight,
} from '../../src/engine/fight';
import { getCompetitionRanking, getCompetitionText } from '../../src/engine/competitions';
import { EVENTS } from '../../src/engine/data';
import { solveDilemma } from '../../src/engine/dilemmas';
import { addImmediateNotifications } from '../../src/engine/events';
import { Game } from '../../src/engine/game';
import { addFirstAthlete } from '../../src/engine/generation';
import { beginSponsors, claimRewards, signContract } from '../../src/engine/goals';
import { finishDialog, launchNewPhase, unlockOfficialSport } from '../../src/engine/phases';
import * as plannings from '../../src/engine/plannings';
import { createSeededSource, setRandomSource } from '../../src/engine/random';
import { startResearch } from '../../src/engine/sportsMenu';
import { USER_DATA } from '../../src/engine/userData';

const ACTIONS: Record<string, (game: Game, ...values: any[]) => Game | void> = {
  first: game => { addFirstAthlete(game, game.firstSport); },
  dialog: (game, id) => finishDialog(game, id),
  solve: (game, index) => { solveDilemma(game, index); },
  claim: game => { claimRewards(game); },
  sign: (game, index) => signContract(game, game.sponsorOffers[index]),
  buy: (game, id) => game.buyRoom(id),
  immediate: game => {
    addImmediateNotifications(game);
    beginSponsors(game);
  },
  recruit: (game, index) => game.recruitAthlete(game.recrutableAthletes[index]),
  fire: (game, index) => game.fireAthlete(game.team[index].id),
  research: (game, id) => startResearch(game, id),
  official: (game, id) => unlockOfficialSport(game, id),
  planning: (game, index, planning) => { game.team[index].currentPlanning = [...planning]; },
  activity: (game, index, position, id) => { game.team[index].changeActivity(position, id); },
  default: game => game.team.forEach(athlete => {
    athlete.currentPlanning = athlete.generateDefaultPlanning();
  }),
  clean: game => { game.cleanPlannings(); },
  next: game => { launchNewPhase(game); },
  ctext: (game, index) => {
    getCompetitionText(game, game.team[index].currentPlanning[0], game.team[index]);
  },
  ranking: (game, index) => { getCompetitionRanking(game, game.competitionResults[index]); },
  prepare: game => prepareRivals(game),
  select: game => { selectBestAthletes(game); },
  scout: (game, id) => scoutSport(game, id),
  proba: (game, index, id) => { estimateProbabilities(game, id, game.team[index]); },
  start: game => startFight(game),
  round: (game, id, tactics) => playRound(game, id, tactics),
  finish: game => finishFight(game),
  // The save must contain everything
  reload: game => new Game(JSON.parse(JSON.stringify(game.export()))),
};

export type Reference = {
  seed: number;
  difficulty: string;
  heritage: string;
  steps: { actions: [string, ...any[]][]; state: object }[];
};

/**
 * Scenes added after this game had been played: the user would have taken other decisions, which
 * can not be guessed.
 */
const NEW_SCENES = ['olympe_ferry'];

/** Get the state of the game after each step. */
export function replay({ seed, difficulty, heritage, steps }: Reference): object[] {
  NEW_SCENES.forEach(id => { delete EVENTS.story[id]; });
  // The treatments were chosen by the user when this game was played
  const updateTreatment = jest.spyOn(plannings, 'updateTreatment').mockImplementation(() => {});
  setRandomSource(createSeededSource(seed));
  USER_DATA.load({});
  let game = new Game({
    difficulty, heritage, money: heritage === 'money' ? 30000 : 0, last_time_played: 'x',
  });
  const states = steps.map(({ actions }) => {
    for (const [name, ...values] of actions) {
      game = ACTIONS[name](game, ...values) ?? game;
    }
    return JSON.parse(JSON.stringify(game.export()));
  });
  setRandomSource();
  updateTreatment.mockRestore();
  return states;
}
