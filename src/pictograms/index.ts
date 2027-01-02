/** Animated pictograms of the sports. */
import { modulo } from '../engine/math';
import type { Drawing } from './drawing';
import * as island from './islandSports';
import * as official from './officialSports';
import * as regional from './regionalSports';

/** Drawing function and duration of the loop, in seconds. */
const PICTOGRAMS: Record<string, [(time: number) => Drawing, number]> = {
  'cheese-rolling': [island.drawCheeseRolling, 0.8],
  'buoy-racing': [island.drawBuoyRacing, 1],
  'treadmill-choregraphy': [island.drawTreadmill, 4],
  'iron-toe': [island.drawIronToe, 2.4],
  'donuts-throwing': [island.drawDonutsThrowing, 2],
  'chess-boxing': [island.drawChessBoxing, 1.9],
  'hopscotch': [island.drawHopscotch, 1.6],
  'acrobatic-cup-and-ball': [island.drawCupAndBall, 2.2],
  'zipline-bow': [island.drawZipline, 2.2],
  'ladder-race': [island.drawLadderRace, 0.9],
  'aqua-jogging': [regional.drawAquaJogging, 1.7],
  'mermaid-swimming': [regional.drawMermaid, 1.5],
  'musical-fencing': [regional.drawMusicalFencing, 2],
  'umbrella-fight': [regional.drawUmbrellaFight, 2.2],
  'tree-throwing': [regional.drawTreeThrowing, 2.4],
  'jump-boxing': [regional.drawJumpBoxing, 1.9],
  'slackline-gym': [regional.drawSlackline, 2.6],
  'acrobatic-bow': [regional.drawAcrobaticBow, 2.2],
  'arc-escalation': [regional.drawArcEscalation, 3],
  'parkour': [regional.drawParkour, 1.7],
  'swim-100m': [official.drawSwimming, 1.2],
  'dance': [official.drawDance, 2.6],
  'fencing': [official.drawFencing, 1.8],
  'javelin-throwing': [official.drawJavelin, 2.2],
  'boxing': [official.drawBoxing, 1.7],
  'high-jump': [official.drawHighJump, 2.2],
  'gymnastics': [official.drawGymnastics, 1.5],
  'archery': [official.drawArchery, 2.4],
  'escalation': [official.drawClimbing, 1.3],
  '100m': [official.drawSprint, 0.62],
};

/** Drawing of a sport, `time` being in seconds. */
export function drawPictogram(sportId: string, time: number): Drawing {
  const [draw, duration] = PICTOGRAMS[sportId];
  return draw(modulo(time / duration, 1));
}
