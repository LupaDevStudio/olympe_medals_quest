/** Popups used by all the screens. */
import React, { ReactNode, useState } from 'react';
import { View } from 'react-native';

import { Overlay, OVERLAYS } from '../app/overlays';
import { AthletePortrait } from '../components/AthletePortrait';
import { Card } from '../components/Card';
import { Label } from '../components/Label';
import { Money } from '../components/Money';
import type { Option } from '../components/Options';
import { Pill } from '../components/Pill';
import { Select } from '../components/Select';
import { SkillsList } from '../components/Skills';
import type { Athlete } from '../engine/athlete';
import type { Skill } from '../engine/types';
import { TEXT } from '../i18n/text';
import { FONT_SIZES, RATIOS, SIZES, useLayout } from '../theme';
import { Popup } from './Popup';

/** Display a popup, `onBack` being called by the back button of the phone. */
export function openPopup(render: (overlay: Overlay) => ReactNode, onBack?: () => void): Overlay {
  return OVERLAYS.open({
    render,
    onBack: overlay => {
      if (onBack !== undefined && overlay.close()) {
        onBack();
      }
    },
  });
}

type MessageOptions = { title: string; text: string; onClose?: () => void };

export function openMessage({ title, text, onClose = () => {} }: MessageOptions): void {
  openPopup(overlay => (
    <Popup
      overlay={overlay} title={title}
      buttons={[{ label: TEXT.data.popup.close, color: 'gold', onPress: onClose }]}>
      <Label>{text}</Label>
    </Popup>
  ), onClose);
}

type QuestionOptions = {
  title: string;
  text: string;
  onConfirm: () => void;
};

export function openQuestion({ title, text, onConfirm }: QuestionOptions): void {
  openPopup(overlay => (
    <Popup
      overlay={overlay} title={title}
      buttons={[
        { label: TEXT.data.popup.no },
        { label: TEXT.data.popup.yes, color: 'gold', onPress: onConfirm }]}>
      <Label>{text}</Label>
    </Popup>
  ), () => {});
}

/** Popup without any choice to make. */
export function openContent(title: string, content: ReactNode): void {
  openPopup(overlay => (
    <Popup
      overlay={overlay} title={title} buttons={[{ label: TEXT.data.popup.close, color: 'gold' }]}>
      {content}
    </Popup>
  ), () => {});
}

/* List of choices */

type ChoiceOptions<Id extends string> = {
  title: string;
  text: string;
  options: Option<Id>[];
  defaultId: Id;
  onConfirm: (id: Id) => void;
};

function ChoicePopup<Id extends string>({
  overlay, title, text, options, defaultId, onConfirm,
}: ChoiceOptions<Id> & { overlay: Overlay }) {
  const { width, unit } = useLayout();
  const [selectedId, setSelectedId] = useState(defaultId);
  return (
    <Popup
      overlay={overlay} title={title}
      buttons={[{
        label: TEXT.data.popup.validate, color: 'gold', onPress: () => onConfirm(selectedId),
      }]}>
      <Label>{text}</Label>
      <Select
        label={title} options={options} selectedId={selectedId} onSelect={setSelectedId}
        width={0.45 * width} height={SIZES.button * unit} style={{ alignSelf: 'center' }}
      />
    </Popup>
  );
}

export function openChoice<Id extends string>(options: ChoiceOptions<Id>): void {
  openPopup(overlay => <ChoicePopup {...options} overlay={overlay} />);
}

/* Profile of an athlete */

type AthleteOptions = {
  athlete: Athlete;
  title?: string;
  skills: [string, Skill][];
  gains?: Record<string, number>;
  onClose: () => void;
};

function AthletePopup({
  overlay, athlete, title = TEXT.data.general.skills, skills, gains, onClose,
}: AthleteOptions & { overlay: Overlay }) {
  const { width, unit } = useLayout();
  const contentWidth = RATIOS.cardWidth * width - 2 * SIZES.margin * unit;
  const portraitSize = SIZES.portrait * unit;
  const informationWidth = contentWidth - portraitSize - SIZES.margin * unit;
  const rowHeight = (portraitSize - SIZES.margin * unit) / 2;
  return (
    <Popup
      overlay={overlay} title={athlete.fullName}
      buttons={[{ label: TEXT.data.popup.close, color: 'gold', onPress: onClose }]}>
      <View style={{ flexDirection: 'row', gap: SIZES.margin * unit }}>
        <AthletePortrait athlete={athlete} size={portraitSize} />
        <View style={{ gap: SIZES.margin * unit }}>
          <Pill
            text={TEXT.data.general.age.replace('@', String(athlete.age))}
            width={informationWidth} height={rowHeight} size={FONT_SIZES.label}
          />
          <Money
            amount={athlete.salary} mode="salary" width={informationWidth} height={rowHeight}
            size={FONT_SIZES.label}
          />
        </View>
      </View>
      <Card width={contentWidth} title={title}>
        <View style={{ padding: SIZES.margin * unit }}>
          <SkillsList
            skills={skills} gains={gains} hasLevelUp={gains !== undefined}
            width={contentWidth - 2 * (SIZES.margin + 2) * unit}
          />
        </View>
      </Card>
    </Popup>
  );
}

export function openAthlete(options: AthleteOptions): void {
  openPopup(overlay => <AthletePopup {...options} overlay={overlay} />);
}
