/** Choice of the user at the end of the dialog of a dilemma. */
import React, { useState } from 'react';

import type { Overlay } from '../../app/overlays';
import { ChoiceCard } from '../../components/Options';
import { DILEMMAS } from '../../engine/data';
import { canAffordChoice, getChoiceHelp, getChoiceLabel } from '../../engine/dilemmas';
import type { Game } from '../../engine/game';
import { TEXT } from '../../i18n/text';
import { Popup } from '../../popups/Popup';

type Props = {
  overlay: Overlay;
  game: Game;
  onLater: () => void;
  onChoose: (index: number) => void;
};

export function DilemmaPopup({ overlay, game, onLater, onChoose }: Props) {
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const { general, dilemmas } = TEXT.data;
  const { choices } = DILEMMAS[game.dilemma!.id];
  return (
    <Popup
      overlay={overlay} title={dilemmas.choose}
      buttons={[
        { label: general.later, onPress: onLater },
        {
          label: general.validate, color: 'gold', isDisabled: selectedIndex === null,
          onPress: () => onChoose(selectedIndex!),
        }]}>
      {choices.map((choice, index) => (
        <ChoiceCard
          key={index} title={getChoiceLabel(game, index)} subtitle={getChoiceHelp(game, choice)}
          isSelected={index === selectedIndex} isDisabled={!canAffordChoice(game, choice)}
          onPress={() => setSelectedIndex(index)}
        />
      ))}
    </Popup>
  );
}
