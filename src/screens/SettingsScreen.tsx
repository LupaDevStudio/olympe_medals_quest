/** Settings: language, sounds, guides and dialogs. */
import React from 'react';
import { StyleSheet, View } from 'react-native';

import { ROUTER } from '../app/router';
import { SESSION, useUserData } from '../app/session';
import { MUSIC } from '../audio/music';
import { Button, IconButton } from '../components/Button';
import { Card } from '../components/Card';
import { Label } from '../components/Label';
import { SegmentedControl } from '../components/Options';
import { Row } from '../components/Row';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import { Select } from '../components/Select';
import { range, round } from '../engine/math';
import { DialogSize, Settings, USER_DATA } from '../engine/userData';
import { TEXT } from '../i18n/text';
import { COLORS, DIALOG_RATIOS, FONT_SIZES, SIZES, useUnit } from '../theme';
import { VERSION } from '../version';
import { changeLanguage, LANGUAGES_OPTIONS } from './HomeScreen';

const MAX_VOLUME = 10;
const GAP = 10;

function changeSetting<Key extends keyof Settings>(key: Key, value: Settings[Key]): void {
  USER_DATA.settings[key] = value;
  SESSION.save();
}

type VolumeProps = {
  name: string;
  setting: 'music_volume' | 'sound_volume' | 'voice_volume';
};

function VolumeRow({ name, setting }: VolumeProps) {
  const unit = useUnit();
  const { increase, decrease } = TEXT.data.accessibility;
  const level = round(USER_DATA.settings[setting] * MAX_VOLUME);
  const change = (variation: number) => {
    changeSetting(setting, (level + variation) / MAX_VOLUME);
    MUSIC.updateVolumes();
  };
  const size = SIZES.skill * unit;
  return (
    <Row gap={GAP} style={{ height: size }}>
      <Label lines={1} style={{ flex: 1 }}>{name}</Label>
      <IconButton
        icon="minus" label={decrease.replace('@', name)} size={size} isDisabled={level === 0}
        onPress={() => change(-1)}
      />
      <View
        accessible accessibilityLabel={`${name}${TEXT.colon}${level} / ${MAX_VOLUME}`}
        style={{ flexDirection: 'row', gap: 3 * unit }}>
        {range(MAX_VOLUME).map(index => (
          <View
            key={index}
            style={{
              width: 4.5 * unit, height: 0.7 * size, borderRadius: 2 * unit,
              backgroundColor: index < level ? COLORS.white : COLORS.track,
            }}
          />
        ))}
      </View>
      <IconButton
        icon="plus" label={increase.replace('@', name)} size={size}
        isDisabled={level === MAX_VOLUME} onPress={() => change(1)}
      />
    </Row>
  );
}

export function SettingsScreen() {
  const { settings } = useUserData();
  const unit = useUnit();
  const texts = TEXT.data.settings;
  const padding = { padding: SIZES.margin * unit };
  const height = SIZES.button * unit;
  return (
    <Screen background="office" titleIcon="settings" onBack={() => ROUTER.navigate('home')}>
      {({ width }) => {
        const halfWidth = (width - GAP * unit) / 2;
        const innerWidth = width - 2 * SIZES.margin * unit;
        return (
          <ScrollArea gap={GAP} barMargin={-5} padding={{}} style={styles.list}>
            <Row gap={GAP}>
              <Card width={halfWidth} title={texts.language}>
                <View style={padding}>
                  <Select
                    label={texts.language} options={LANGUAGES_OPTIONS} height={height}
                    selectedId={settings.language} onSelect={changeLanguage}
                    width={halfWidth - 2 * SIZES.margin * unit - 3 * unit}
                  />
                </View>
              </Card>
              <Card width={halfWidth} title={texts.credits}>
                <View style={padding}>
                  <Button
                    label={texts.see_credits} height={height}
                    width={halfWidth - 2 * SIZES.margin * unit - 3 * unit}
                    onPress={() => ROUTER.navigate('credits', { mode: 'normal' })}
                  />
                </View>
              </Card>
            </Row>
            <Card
              width={width} title={texts.configuration}
              right={{
                width: 90 * unit,
                element: (
                  <Label size={FONT_SIZES.small} color={COLORS.grayText}>
                    {`Version ${VERSION}`}
                  </Label>
                ),
              }}>
              <View style={{ ...padding, paddingHorizontal: 1.8 * SIZES.margin * unit, gap: GAP * unit }}>
                <VolumeRow name={texts.music} setting="music_volume" />
                <VolumeRow name={texts.sound_effects} setting="sound_volume" />
                <VolumeRow name={texts.voices} setting="voice_volume" />
              </View>
            </Card>
            <Card width={width} title={texts.tutorial}>
              <Row gap={GAP} style={padding}>
                <SegmentedControl
                  options={[
                    { id: 'on', name: texts.tutorial_on }, { id: 'off', name: texts.tutorial_off }]}
                  selectedId={settings.tutorial ? 'on' : 'off'}
                  onSelect={mode => changeSetting('tutorial', mode === 'on')}
                  width={(innerWidth - (GAP + 3) * unit) / 2} height={height}
                />
                <Button
                  label={texts.see_tutorial} height={height}
                  width={(innerWidth - (GAP + 3) * unit) / 2}
                  onPress={() => ROUTER.navigate('tutorial')}
                />
              </Row>
            </Card>
            <Card
              width={width} title={texts.dialogs}
              right={{
                width: 120 * unit,
                element: (
                  <Label size={FONT_SIZES.dialog * DIALOG_RATIOS[settings.dialog_size]} lines={1}>
                    {texts.dialog_preview}
                  </Label>
                ),
              }}>
              <View style={padding}>
                <SegmentedControl
                  options={(Object.keys(DIALOG_RATIOS) as DialogSize[])
                    .map(id => ({ id, name: texts[`dialog_${id}`] }))}
                  selectedId={settings.dialog_size}
                  onSelect={size => changeSetting('dialog_size', size)}
                  width={innerWidth - 3 * unit} height={height}
                />
              </View>
            </Card>
          </ScrollArea>
        );
      }}
    </Screen>
  );
}

const styles = StyleSheet.create({ list: { marginTop: 0 } });
