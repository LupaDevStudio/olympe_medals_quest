/** Settings of the buildings which choose the plannings of some athletes. */
import React, { useState } from 'react';

import { SESSION, useGame } from '../../app/session';
import type { Overlay } from '../../app/overlays';
import { IconButton } from '../../components/Button';
import { Label } from '../../components/Label';
import { Pill } from '../../components/Pill';
import { Row } from '../../components/Row';
import { getAutomationRoom, updateAutomaticPlannings } from '../../engine/automation';
import { round } from '../../engine/math';
import type { AutomationId } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { openPopup } from '../../popups';
import { Popup } from '../../popups/Popup';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';

const MIN_FATIGUE = 0.2;
const STEP_FATIGUE = 0.1;
const VALUE_WIDTH = 84;

type StepperProps = {
  name: string;
  text: string;
  canDecrease: boolean;
  canIncrease: boolean;
  /** Called with -1 or 1. */
  onChange: (variation: number) => void;
};

/** Value between two buttons, to decrease it or to increase it. */
function Stepper({ name, text, canDecrease, canIncrease, onChange }: StepperProps) {
  const unit = useUnit();
  const { increase, decrease } = TEXT.data.accessibility;
  const size = SIZES.skill * unit;
  return (
    <Row>
      <Label style={{ flex: 1 }}>{name}</Label>
      <IconButton
        icon="minus" label={decrease.replace('@', name)} size={size} isDisabled={!canDecrease}
        onPress={() => onChange(-1)}
      />
      <Pill text={text} width={VALUE_WIDTH * unit} height={size} size={FONT_SIZES.label} />
      <IconButton
        icon="plus" label={increase.replace('@', name)} size={size} isDisabled={!canIncrease}
        onPress={() => onChange(1)}
      />
    </Row>
  );
}

function SettingsPopup({ overlay, id }: { overlay: Overlay; id: AutomationId }) {
  const game = useGame();
  const { automation: texts, rooms, popup } = TEXT.data;
  const [maxFatigue, setMaxFatigue] = useState(game.agencyMaxFatigue);
  const save = () => {
    game.agencyMaxFatigue = maxFatigue;
    updateAutomaticPlannings(game);
    SESSION.save();
  };
  return (
    <Popup
      overlay={overlay} title={rooms[getAutomationRoom(id)].name}
      buttons={[{ label: popup.validate, color: 'gold', onPress: save }]}>
      <Label color={COLORS.grayText}>{texts.settings_text[id]}</Label>
      <Stepper
        name={texts.max_fatigue} text={`${round(100 * maxFatigue)}${TEXT.percentUnit}`}
        canDecrease={maxFatigue > MIN_FATIGUE} canIncrease={maxFatigue < 1}
        onChange={variation => setMaxFatigue(round(maxFatigue + STEP_FATIGUE * variation, 1))}
      />
    </Popup>
  );
}

export const openAutomationSettings = (id: AutomationId): void => {
  openPopup(overlay => <SettingsPopup overlay={overlay} id={id} />, () => {});
};
