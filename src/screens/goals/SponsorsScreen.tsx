/** Contracts of the sponsors: current ones, and offers. */
import React from 'react';

import { SESSION, useGame } from '../../app/session';
import { Button } from '../../components/Button';
import { Label } from '../../components/Label';
import { SPONSORS } from '../../engine/data';
import {
  canSignContract, checkGoals, getGoalText, getTimeLeftText, MAX_CONTRACTS, signContract,
} from '../../engine/goals';
import type { Contract } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import { COLORS, SIZES, useUnit } from '../../theme';
import { GoalCard, GoalDetail, GoalProgress, GoalsScreen, useCardButtonWidth } from './GoalsScreen';

type MoneyKey = 'advance' | 'bonus' | 'penalty';

const getMoneyText = (contract: Contract, key: MoneyKey) =>
  TEXT.data.objectives[key].replace('@', TEXT.formatNumber(contract[key]));

function ContractCard({ contract }: { contract: Contract }) {
  const game = useGame();
  const isUrgent = contract.deadline! - game.date <= 1;
  return (
    <GoalCard title={SPONSORS[contract.sponsor].name} accentColor={COLORS.lightBlue}>
      <GoalProgress goal={contract} />
      <GoalDetail color={isUrgent ? COLORS.expense : undefined}>
        {getTimeLeftText(game, contract)}
      </GoalDetail>
      <GoalDetail>
        {`${getMoneyText(contract, 'bonus')}  -  ${getMoneyText(contract, 'penalty')}`}
      </GoalDetail>
    </GoalCard>
  );
}

function OfferCard({ offer, index }: { offer: Contract; index: number }) {
  const unit = useUnit();
  const width = useCardButtonWidth();
  const game = useGame();
  const texts = TEXT.data.objectives;
  const askSign = () => openQuestion({
    title: texts.sign_title,
    text: (['advance', 'bonus', 'penalty'] as MoneyKey[]).reduce(
      (text, key) => text.replace(`[${key.toUpperCase()}]`, TEXT.formatNumber(offer[key])),
      texts.sign_text.replace('[GOAL]', getGoalText(offer).toLowerCase())
        .replace('[TIME]', String(offer.duration))),
    onConfirm: () => {
      signContract(game, offer);
      // The goal of the contract may be already reached
      checkGoals(game);
      SESSION.save();
    },
  });
  return (
    <GoalCard title={SPONSORS[offer.sponsor].name} guideId={`offer_${index}`}>
      <Label>{getGoalText(offer)}</Label>
      <GoalDetail>{texts.duration.replace('@', String(offer.duration))}</GoalDetail>
      <GoalDetail color={COLORS.gain}>{getMoneyText(offer, 'advance')}</GoalDetail>
      <GoalDetail color={COLORS.gain}>{getMoneyText(offer, 'bonus')}</GoalDetail>
      <GoalDetail color={COLORS.expense}>{getMoneyText(offer, 'penalty')}</GoalDetail>
      <Button
        label={texts.sign} width={width} height={SIZES.button * unit}
        isDisabled={!canSignContract(game)} onPress={askSign}
      />
    </GoalCard>
  );
}

export function SponsorsScreen() {
  const { contracts, sponsorOffers: offers } = useGame();
  const texts = TEXT.data.objectives;
  return (
    <GoalsScreen title={texts.sponsors} isAboutSponsors>
      {contracts.map((contract, index) => <ContractCard key={index} contract={contract} />)}
      {contracts.length === 0 && (
        <GoalCard title={texts.contracts}><GoalDetail>{texts.no_contract}</GoalDetail></GoalCard>
      )}
      <GoalCard title={texts.offers} guideId="offers">
        <GoalDetail>
          {offers.length === 0 ? texts.no_offer : texts.number_contracts
            .replace('@', String(contracts.length)).replace('€', String(MAX_CONTRACTS))}
        </GoalDetail>
      </GoalCard>
      {offers.map((offer, index) => (
        <OfferCard key={`${offer.sponsor}_${offer.type}`} offer={offer} index={index} />
      ))}
    </GoalsScreen>
  );
}
