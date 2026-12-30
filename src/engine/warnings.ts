/** Problems displayed before the validation of the plannings. */
import { TEXT } from '../i18n/text';
import type { Athlete } from './athlete';
import { MIN_FATIGUE_TIRED } from './constants';
import type { Game } from './game';
import { getContractsWarnings } from './goals';
import { formatPercentage, getActivityText } from './labels';
import { getTrainingProblem } from './trainings';

/** Useless trainings of an athlete, each of them being mentioned once. */
function getTrainingsWarnings(athlete: Athlete): string[] {
  const warnings = athlete.currentPlanning.flatMap((activityId, position) => {
    const training = getTrainingProblem(athlete, activityId, position);
    return training === null ? [] : [
      TEXT.data.planification[`warning_${training.problem}`].replace('[NAME]', athlete.fullName)
        .replace('[TRAINING]', getActivityText(activityId))
        .replace('[RANK]', training.limitRank)];
  });
  return [...new Set(warnings)];
}

/** What the user has to know before the FIGHT, during which the salaries are still paid. */
export function getFightWarnings(game: Game): string[] {
  const { competition_inscriptions: texts, planification } = TEXT.data;
  const finalMoney = game.getMoneyAfterFight();
  const warnings = [texts.salaries.replace('@', TEXT.formatNumber(game.totalSalaries))];
  if (finalMoney < 0) {
    warnings.push(texts.warning_debt.replace('@', TEXT.formatNumber(finalMoney)));
    const unpaidAthlete = game.getUnpaidAthlete(finalMoney);
    if (unpaidAthlete !== null) {
      warnings.push(planification.warning_departure.replace('@', unpaidAthlete.fullName));
    }
  }
  // A contract may end just after the FIGHT
  return [...warnings, ...getContractsWarnings(game, finalMoney)];
}

export function getPlanningsWarnings(game: Game): string[] {
  const texts = TEXT.data.planification;
  // The money concerns the whole team, so it is displayed first
  const warnings: string[] = [];
  const finalMoney = game.money + game.getTrimesterTotalMoney();
  if (finalMoney < 0) {
    warnings.push(texts.warning_debt.replace('@', TEXT.formatNumber(finalMoney)));
    const unpaidAthlete = game.getUnpaidAthlete(finalMoney);
    if (unpaidAthlete !== null) {
      warnings.push(texts.warning_departure.replace('@', unpaidAthlete.fullName));
    }
  }
  warnings.push(...getContractsWarnings(game, finalMoney));
  for (const athlete of game.team.filter(({ isHurt }) => !isHurt)) {
    warnings.push(...getTrainingsWarnings(athlete));
    const { injury_risk: injuryRisk, fatigue } = athlete.getStateAfterPlanning();
    if (game.unlockedModes.includes('injury') && athlete.isInjuryLikely(injuryRisk, fatigue)) {
      warnings.push(texts.warning_injury.replace('@', athlete.fullName)
        .replace('€', formatPercentage(athlete.getProbabilityInjury(injuryRisk, fatigue))));
    } else if (game.unlockedModes.includes('fatigue') && fatigue >= MIN_FATIGUE_TIRED) {
      warnings.push(texts.warning_tired.replace('@', athlete.fullName));
    }
  }
  return warnings;
}
