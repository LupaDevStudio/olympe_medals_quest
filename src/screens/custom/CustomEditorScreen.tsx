/** Name and appearance of an athlete created by the user. */
import React, { useState } from 'react';
import { Keyboard, View } from 'react-native';

import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION } from '../../app/session';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Label } from '../../components/Label';
import { SegmentedControl } from '../../components/Options';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import { TextField } from '../../components/TextField';
import { cleanName, CustomAthlete, MAX_LENGTH_NAME } from '../../engine/customAthletes';
import { choose, generateId } from '../../engine/random';
import type { Gender } from '../../engine/types';
import { USER_DATA } from '../../engine/userData';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import {
  Appearance, BEARDS, CLOTHES, CLOTHES_COLORS, EARRINGS, EYEBROWS, EYES, EYES_COLORS,
  FANCY_HAIR_COLORS, generateAppearance, GLASSES, HAIRCUTS, HAIRCUTS_WITHOUT_HEADBAND,
  HEADBAND_COLORS, HEADS, MOUTHS, NATURAL_HAIR_COLORS, NOSES, SKIN_COLORS,
} from '../../portraits/features';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout } from '../../theme';
import { CustomPortrait } from './CustomPortrait';
import { ColorsRow, ShapeRow, SwitchRow } from './FeatureRows';

type TabId = 'face' | 'hair' | 'clothes' | 'extras';
const TABS: TabId[] = ['face', 'hair', 'clothes', 'extras'];
const GENDERS: Gender[] = ['female', 'male'];
const PORTRAIT_SIZE = 138;

/** The shapes of the women and of the men are available for everyone. */
const mergeGenders = (shapes: Record<Gender, string[]>) =>
  [...new Set([...shapes.female, ...shapes.male])];
const SHAPES = {
  heads: mergeGenders(HEADS), eyebrows: mergeGenders(EYEBROWS), mouths: mergeGenders(MOUTHS),
  haircuts: mergeGenders(HAIRCUTS), beards: [null, ...BEARDS], glasses: [null, ...GLASSES],
  earrings: [null, ...EARRINGS],
};
const toColors = (colors: string[]) => colors.map(color => [color]);
const COLORS_OPTIONS = {
  skin: toColors(SKIN_COLORS), eyes: toColors(EYES_COLORS),
  hair: toColors([...NATURAL_HAIR_COLORS, ...FANCY_HAIR_COLORS]),
  headband: [null, ...toColors(HEADBAND_COLORS)],
};

function createCustomAthlete(): CustomAthlete {
  const id = generateId();
  const gender = choose(GENDERS);
  return { id, first_name: '', name: '', gender, appearance: generateAppearance(id, gender) };
}

type FeaturesProps = {
  tab: TabId;
  appearance: Appearance;
  onChange: (changes: Partial<Appearance>) => void;
};

function Features({ tab, appearance, onChange }: FeaturesProps) {
  const { features: texts } = TEXT.data.custom_athletes;
  switch (tab) {
    case 'face':
      return (
        <>
          <ColorsRow
            name={texts.skin} colors={COLORS_OPTIONS.skin} selected={appearance.skinColor}
            onSelect={color => onChange({ skinColor: color![0] })}
          />
          <ShapeRow
            name={texts.head} options={SHAPES.heads} selected={appearance.head}
            onSelect={head => onChange({ head })}
          />
          <ShapeRow
            name={texts.eyes} options={EYES} selected={appearance.eyes}
            onSelect={eyes => onChange({ eyes })}
          />
          <ColorsRow
            name={texts.eyes_color} colors={COLORS_OPTIONS.eyes} selected={appearance.eyesColor}
            onSelect={color => onChange({ eyesColor: color![0] })}
          />
          <ShapeRow
            name={texts.eyebrows} options={SHAPES.eyebrows} selected={appearance.eyebrows}
            onSelect={eyebrows => onChange({ eyebrows })}
          />
          <ShapeRow
            name={texts.nose} options={NOSES} selected={appearance.nose}
            onSelect={nose => onChange({ nose })}
          />
          <ShapeRow
            name={texts.mouth} options={SHAPES.mouths} selected={appearance.mouth}
            onSelect={mouth => onChange({ mouth })}
          />
        </>
      );
    case 'hair':
      return (
        <>
          <ShapeRow
            name={texts.haircut} options={SHAPES.haircuts} selected={appearance.haircut}
            onSelect={haircut => onChange({ haircut })}
          />
          <ColorsRow
            name={texts.hair_color} colors={COLORS_OPTIONS.hair} selected={appearance.hairColor}
            onSelect={color => onChange({ hairColor: color![0] })}
          />
          <ShapeRow
            name={texts.beard} options={SHAPES.beards} selected={appearance.beard}
            onSelect={beard => onChange({ beard })}
          />
        </>
      );
    case 'clothes':
      return (
        <>
          <ShapeRow
            name={texts.clothes} options={CLOTHES} selected={appearance.clothes}
            onSelect={clothes => onChange({ clothes })}
          />
          <ColorsRow
            name={texts.clothes_color} colors={CLOTHES_COLORS} selected={appearance.clothesColor}
            onSelect={color => onChange({ clothesColor: color![0], detailsColor: color![1] })}
          />
          {HAIRCUTS_WITHOUT_HEADBAND.includes(appearance.haircut) ? (
            <Label size={FONT_SIZES.small} color={COLORS.grayText}>{texts.headband_hidden}</Label>
          ) : (
            <ColorsRow
              name={texts.headband} colors={COLORS_OPTIONS.headband}
              selected={appearance.hasHeadband ? appearance.headbandColor : null}
              onSelect={color => onChange({
                hasHeadband: color !== null,
                headbandColor: color?.[0] ?? appearance.headbandColor,
              })}
            />
          )}
        </>
      );
    default:
      return (
        <>
          <ShapeRow
            name={texts.glasses} options={SHAPES.glasses} selected={appearance.glasses}
            onSelect={glasses => onChange({ glasses })}
          />
          <ShapeRow
            name={texts.earrings} options={SHAPES.earrings} selected={appearance.earrings}
            onSelect={earrings => onChange({ earrings })}
          />
          <SwitchRow
            name={texts.freckles} isSelected={appearance.hasFreckles}
            onSelect={hasFreckles => onChange({ hasFreckles })}
          />
          <SwitchRow
            name={texts.mole} isSelected={appearance.hasMole}
            onSelect={hasMole => onChange({ hasMole })}
          />
          <SwitchRow
            name={texts.scar} isSelected={appearance.hasScar}
            onSelect={hasScar => onChange({ hasScar })}
          />
        </>
      );
  }
}

export function CustomEditorScreen({ customId }: ScreensParams['custom_editor']) {
  const layout = useLayout();
  const { unit } = layout;
  const { custom_athletes: texts } = TEXT.data;
  const [initial] = useState(() =>
    USER_DATA.customAthletes.find(({ id }) => id === customId) ?? createCustomAthlete());
  const [custom, setCustom] = useState(initial);
  const [tab, setTab] = useState<TabId>('face');
  const change = (changes: Partial<CustomAthlete>) =>
    setCustom(previous => ({ ...previous, ...changes }));
  const changeAppearance = (changes: Partial<Appearance>) => setCustom(
    previous => ({ ...previous, appearance: { ...previous.appearance, ...changes } }));

  const names = { first_name: custom.first_name.trim(), name: custom.name.trim() };
  const isComplete = names.first_name !== '' && names.name !== '';
  const goBack = () => ROUTER.navigate('custom_athletes');
  const askLeave = () => {
    Keyboard.dismiss();
    if (JSON.stringify(custom) === JSON.stringify(initial)) {
      goBack();
      return;
    }
    openQuestion({ title: texts.leave_title, text: texts.leave_text, onConfirm: goBack });
  };
  return (
    <Screen
      background="office" titleIcon="recruit" onBack={askLeave}
      footer={(
        <Button
          label={texts.save} color="gold" width={RATIOS.cardWidth * layout.width}
          height={RATIOS.buttonBottomBar * layout.height} isDisabled={!isComplete}
          onPress={() => {
            USER_DATA.saveCustomAthlete({ ...custom, ...names });
            SESSION.save();
            goBack();
          }}
        />
      )}>
      {({ width, height }) => {
        const gap = SIZES.margin * unit;
        const portraitSize = PORTRAIT_SIZE * unit;
        const fieldWidth = width - portraitSize - 3 * gap - 3 * unit;
        return (
          <Card width={width} style={{ height }}>
            <View style={{ flexDirection: 'row', padding: gap, gap }}>
              <View style={{ gap }}>
                <CustomPortrait custom={custom} size={portraitSize} />
                <Button
                  label={texts.random} width={portraitSize} height={SIZES.skill * unit}
                  size={FONT_SIZES.small}
                  onPress={() => change({
                    appearance: generateAppearance(generateId(), custom.gender) })}
                />
              </View>
              {/* At the top, so that the keyboard never hides them */}
              <View style={{ gap }}>
                <TextField
                  label={texts.first_name} value={custom.first_name} width={fieldWidth}
                  maxLength={MAX_LENGTH_NAME}
                  onChange={text => change({ first_name: cleanName(text) })}
                />
                <TextField
                  label={texts.name} value={custom.name} width={fieldWidth}
                  maxLength={MAX_LENGTH_NAME} onChange={text => change({ name: cleanName(text) })}
                />
                <SegmentedControl
                  options={GENDERS.map(id => ({ id, name: texts.genders[id as 'female' | 'male'] }))}
                  selectedId={custom.gender} onSelect={gender => change({ gender })}
                  width={fieldWidth}
                />
              </View>
            </View>
            <SegmentedControl
              options={TABS.map(id => ({ id, name: texts.tabs[id] }))} selectedId={tab}
              onSelect={setTab} width={width - LIST_MARGINS * unit} role="tab"
              style={{ alignSelf: 'center', marginBottom: 6 * unit }}
            />
            <ScrollArea isMain resetKey={tab}>
              <Features tab={tab} appearance={custom.appearance} onChange={changeAppearance} />
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
