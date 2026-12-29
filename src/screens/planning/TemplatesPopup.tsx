/** Give the same planning to several athletes. */
import React, { useState } from 'react';

import type { Overlay } from '../../app/overlays';
import { SESSION, useGame } from '../../app/session';
import { Label } from '../../components/Label';
import { ChoiceCard, FlatIconButton, SegmentedControl } from '../../components/Options';
import { Row } from '../../components/Row';
import type { Game } from '../../engine/game';
import { sum } from '../../engine/math';
import {
  applyTemplate, deleteTemplate, getAthletesFromGroup, getGroups, getGroupTemplates,
  getPlanningFromTemplate, getPlanningMoney, getTemplateText, GroupId, GROUPS, Template,
} from '../../engine/plannings';
import { TEXT } from '../../i18n/text';
import { openMessage, openQuestion } from '../../popups';
import { Popup } from '../../popups/Popup';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout } from '../../theme';

const DELETE_BUTTON_SIZE = 44;

type TemplateOption = { id: string; template: Template; name: string; description: string };

function getOptions(game: Game, group: GroupId): TemplateOption[] {
  const { templates, custom } = TEXT.data.plannings;
  return getGroupTemplates(game, group).map(template => {
    if (typeof template === 'string') {
      return { id: template, template, ...templates[template] };
    }
    const index = game.planningTemplates.indexOf(template);
    return {
      id: `custom_${index}`, template, name: custom.replace('@', String(index + 1)),
      description: getTemplateText(template),
    };
  });
}

function askDeleteTemplate(game: Game, { template, name, description }: TemplateOption): void {
  const { delete_title: title, delete_text: text } = TEXT.data.plannings;
  openQuestion({
    title, text: text.replace('[NAME]', name).replace('[PLANNING]', description),
    onConfirm: () => {
      deleteTemplate(game, template as string[]);
      SESSION.save();
    },
  });
}

function giveTemplate(game: Game, group: GroupId, template: Template): void {
  const athletes = getAthletesFromGroup(game, group);
  const number = applyTemplate(game, athletes, template);
  SESSION.save();
  // The changes are already visible on the cards if everybody is concerned
  if (number < athletes.length) {
    const { title, applied } = TEXT.data.plannings;
    openMessage({
      title,
      text: TEXT.replaceNumber(applied, number).replace('€', String(athletes.length - number)),
    });
  }
}

export function TemplatesPopup({ overlay }: { overlay: Overlay }) {
  const { width, unit } = useLayout();
  const game = useGame();
  const { plannings: texts, general, accessibility } = TEXT.data;
  // Begin with a group which contains athletes
  const [group, setGroup] = useState<GroupId>(
    () => GROUPS.find(id => getAthletesFromGroup(game, id).length > 0) ?? GROUPS[0]);
  const [selectedId, setSelectedId] = useState('');
  const options = getOptions(game, group);
  const selected = options.find(({ id }) => id === selectedId) ?? options[0];
  const plannings = getAthletesFromGroup(game, group).flatMap(athlete => {
    const planning = getPlanningFromTemplate(game, athlete, selected.template);
    return planning === null ? [] : [{ athlete, planning }];
  });
  const money = sum(
    plannings.map(({ athlete, planning }) => getPlanningMoney(athlete, planning)));
  const contentWidth = RATIOS.cardWidth * width - (2 * SIZES.margin + 3) * unit;
  return (
    <Popup
      overlay={overlay} title={texts.title}
      buttons={[
        { label: general.cancel },
        {
          label: texts.apply, color: 'gold', isDisabled: plannings.length === 0,
          onPress: () => giveTemplate(game, group, selected.template),
        }]}>
      <Label>{texts.group}</Label>
      <SegmentedControl
        options={getGroups(game)} selectedId={group} onSelect={setGroup} width={contentWidth}
        size={FONT_SIZES.small}
      />
      <Label color={COLORS.gold}>
        {(money >= 0 ? texts.preview_gain : texts.preview)
          .replace('@', String(plannings.length))
          .replace('€', TEXT.formatNumber(Math.abs(money)))}
      </Label>
      <Label>{texts.template}</Label>
      {options.map(option => (
        <Row key={option.id}>
          <ChoiceCard
            title={option.name} subtitle={option.description} style={{ flex: 1 }}
            isSelected={option.id === selected.id} onPress={() => setSelectedId(option.id)}
          />
          {/* The user can only delete the plannings which have been saved */}
          {typeof option.template !== 'string' && (
            <FlatIconButton
              icon="delete" label={`${accessibility.delete} ${option.name}`}
              width={DELETE_BUTTON_SIZE * unit} height={DELETE_BUTTON_SIZE * unit}
              onPress={() => askDeleteTemplate(game, option)}
            />
          )}
        </Row>
      ))}
    </Popup>
  );
}
