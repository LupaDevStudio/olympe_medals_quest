/** Settings of the buildings which choose the plannings of some athletes. */
import React, { useState } from 'react';

import { SESSION, useGame } from '../../app/session';
import type { Overlay } from '../../app/overlays';
import { IconButton } from '../../components/Button';
import { Label } from '../../components/Label';
import { SegmentedControl } from '../../components/Options';
import { Pill } from '../../components/Pill';
import { Row } from '../../components/Row';
import { getAutomationRoom, updateAutomaticPlannings } from '../../engine/automation';
import { round } from '../../engine/math';
import type { AutomationId, CenterMode } from '../../engine/types';
import { TEXT } from '../../i18n/text';
import { openPopup } from '../../popups';
import { Popup } from '../../popups/Popup';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../../theme';

const MIN_FATIGUE = 0.2;
const STEP_FATIGUE = 0.1;
const VALUE_WIDTH = 84;
const CENTER_MODES: CenterMode[] = ['economy', 'performance'];
/** Money that the training center can spend each month, `null` without any limit. */
const BUDGETS = [
  0, 1000, 2000, 5000, 10000, 15000, 20000, 30000, 40000, 50000, 75000, 100000, 150000, 200000,
  300000, null];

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
  const { width, unit } = useLayout();
  const contentWidth = RATIOS.cardWidth * width - 2 * SIZES.margin * unit;
  const { automation: texts, rooms, popup } = TEXT.data;
  const [maxFatigue, setMaxFatigue] = useState(game.agencyMaxFatigue);
  const [mode, setMode] = useState(game.centerMode);
  const [budget, setBudget] = useState(game.centerBudget);
  const budgetIndex = BUDGETS.indexOf(budget);
  const save = () => {
    game.agencyMaxFatigue = maxFatigue;
    game.centerMode = mode;
    game.centerBudget = budget;
    updateAutomaticPlannings(game);
    SESSION.save();
  };
  return (
    <Popup
      overlay={overlay} title={rooms[getAutomationRoom(id)].name}
      buttons={[{ label: popup.validate, color: 'gold', onPress: save }]}>
      <Label color={COLORS.grayText}>{texts.settings_text[id]}</Label>
      {id === 'agency' ? (
        <Stepper
          name={texts.max_fatigue} text={`${round(100 * maxFatigue)}${TEXT.percentUnit}`}
          canDecrease={maxFatigue > MIN_FATIGUE} canIncrease={maxFatigue < 1}
          onChange={variation => setMaxFatigue(round(maxFatigue + STEP_FATIGUE * variation, 1))}
        />
      ) : (
        <>
          <SegmentedControl
            options={CENTER_MODES.map(modeId => ({ id: modeId, name: texts.modes[modeId] }))}
            selectedId={mode} onSelect={setMode} width={contentWidth}
          />
          <Label size={FONT_SIZES.small}>{texts.modes_text[mode]}</Label>
          <Stepper
            name={texts.budget}
            text={budget === null ? texts.unlimited
              : TEXT.addCurrency(TEXT.formatShortMoney(budget))}
            canDecrease={budgetIndex > 0} canIncrease={budgetIndex < BUDGETS.length - 1}
            onChange={variation => setBudget(BUDGETS[budgetIndex + variation])}
          />
        </>
      )}
    </Popup>
  );
}

export const openAutomationSettings = (id: AutomationId): void => {
  openPopup(overlay => <SettingsPopup overlay={overlay} id={id} />, () => {});
};
