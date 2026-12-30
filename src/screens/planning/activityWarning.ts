/** Warning displayed on an activity of the planning. */
import { getActivityProblem, getBetterTraining } from '../../engine/activityProblems';
import type { Athlete } from '../../engine/athlete';
import { isPlanningAutomatic } from '../../engine/automation';
import type { Game } from '../../engine/game';
import { TEXT } from '../../i18n/text';
import { COLORS } from '../../theme';

type ActivityWarning = { text: string; color: string };

/** Red if the activity is almost useless, orange if a better training is available. */
export function getActivityWarning(
  game: Game, athlete: Athlete, position: number,
): ActivityWarning | null {
  // The buildings choose the activities instead of the user
  if (isPlanningAutomatic(athlete)) {
    return null;
  }
  const { schedule } = TEXT.data;
  const activityId = athlete.currentPlanning[position];
  const problem = getActivityProblem(game, athlete, activityId, position);
  if (problem !== null) {
    return { text: schedule[problem], color: COLORS.expense };
  }
  const training = getBetterTraining(game, athlete, activityId, position);
  return training && {
    text: schedule.better_training.replace('@', String(training.level)), color: COLORS.advice };
}
