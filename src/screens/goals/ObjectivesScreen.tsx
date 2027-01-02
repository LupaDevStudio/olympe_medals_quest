/** Missions of Olympe, to accomplish before the next FIGHT. */
import React from 'react';

import { useGame } from '../../app/session';
import { Label } from '../../components/Label';
import { getRewardAllObjectives, getRewardObjective } from '../../engine/goals';
import { TEXT } from '../../i18n/text';
import { COLORS } from '../../theme';
import { GoalCard, GoalDetail, GoalProgress, GoalsScreen } from './GoalsScreen';

export function ObjectivesScreen() {
  const game = useGame();
  const texts = TEXT.data.objectives;
  const reward = texts.reward.replace('@', TEXT.formatNumber(getRewardObjective(game)));
  const rewardAll = texts.reward_all.replace('@', TEXT.formatNumber(getRewardAllObjectives(game)));
  return (
    <GoalsScreen title={texts.missions}>
      {game.objectives.length === 0 ? <Label>{texts.no_mission}</Label> : (
        <GoalCard
          title={texts.before_fight.replace('@', String(game.objectivesEdition))}
          accentColor={COLORS.gold} guideId="missions">
          <GoalDetail>{`${reward}, ${rewardAll}`}</GoalDetail>
          {game.objectives.map((goal, index) => <GoalProgress key={index} goal={goal} />)}
        </GoalCard>
      )}
    </GoalsScreen>
  );
}
