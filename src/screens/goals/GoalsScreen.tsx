/** Common structure of the two screens about the goals: missions and contracts. */
import React, { ReactNode, useState } from 'react';

import { ROUTER, TabId } from '../../app/router';
import { SESSION, useGame } from '../../app/session';
import { playEffect } from '../../audio/effects';
import { Button } from '../../components/Button';
import { Card, StackCard } from '../../components/Card';
import { Label } from '../../components/Label';
import { GoalRow } from '../../components/Progress';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import {
  checkGoals, claimRewards, getGoalProgress, getGoalProgressText, getGoalText, getPendingRewards,
  getRewardText,
} from '../../engine/goals';
import type { Goal } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { openMessage } from '../../popups';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../../theme';

/** Width of the buttons inside the cards. */
export function useCardButtonWidth(): number {
  const { width, unit } = useLayout();
  // The list has its own margins and its bar
  return RATIOS.cardWidth * width - (LIST_MARGINS + 24) * unit;
}

const TABS: TabId[] = ['objectives', 'sponsors'];

type GoalCardProps = {
  title: string;
  accentColor?: string;
  guideId?: string;
  children: ReactNode;
};

export const GoalCard = ({ title, children, ...props }: GoalCardProps) => (
  <StackCard backgroundColor={COLORS.cardInCard} {...props}>
    <Label font="title" size={FONT_SIZES.subtitle}>{title}</Label>
    {children}
  </StackCard>
);

export const GoalDetail = ({ children, color = COLORS.grayText }: {
  children: string; color?: string;
}) => <Label size={FONT_SIZES.small} color={color}>{children}</Label>;

export function GoalProgress({ goal }: { goal: Goal }) {
  const game = useGame();
  return (
    <GoalRow
      text={getGoalText(goal)} progressText={getGoalProgressText(game, goal)}
      ratio={getGoalProgress(game, goal) / goal.target}
    />
  );
}

/** Rewards of the goals which have been reached. */
function RewardsCard({ isAboutSponsors }: { isAboutSponsors: boolean }) {
  const unit = useUnit();
  const width = useCardButtonWidth();
  const game = useGame();
  const texts = TEXT.data.objectives;
  const rewards = getPendingRewards(game, isAboutSponsors);
  if (rewards.length === 0) {
    return null;
  }
  const claim = () => {
    const money = claimRewards(game, isAboutSponsors);
    // This money may be enough to reach another goal
    checkGoals(game);
    SESSION.save();
    playEffect('objective');
    openMessage({
      title: texts.received_title,
      text: texts.received_text.replace('@', TEXT.formatNumber(money)),
    });
  };
  return (
    <GoalCard title={texts.accomplished} accentColor={COLORS.gold}>
      {rewards.map((reward, index) => (
        <GoalRow
          key={index} text={getRewardText(reward)} ratio={1}
          progressText={texts.money.replace('@', TEXT.formatNumber(reward.money))}
        />
      ))}
      <Button
        label={texts.complete} color="gold" width={width} height={SIZES.button * unit}
        onPress={claim}
      />
    </GoalCard>
  );
}

type Props = { title: string; isAboutSponsors?: boolean; children: ReactNode };

export function GoalsScreen({ title, isAboutSponsors = false, children }: Props) {
  const game = useGame();
  // Some goals can be reached during the trimester
  useState(() => checkGoals(game));
  const numberRewards = getPendingRewards(game, isAboutSponsors).length;
  return (
    <Screen
      titleIcon="objectives" money={game.money} navigationId="objectives" tabs={TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => (
        <Card width={width} title={title} style={{ height }}>
          {/* The new rewards are at the beginning of the list */}
          <ScrollArea isMain resetKey={numberRewards}>
            <RewardsCard isAboutSponsors={isAboutSponsors} />
            {children}
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
