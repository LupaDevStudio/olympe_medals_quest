/** Athletes created by the user, who may want to join the team. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER } from '../../app/router';
import { SESSION, useUserData } from '../../app/session';
import { Button, IconButton } from '../../components/Button';
import { Card, StackCard } from '../../components/Card';
import { FittedLabel, Label } from '../../components/Label';
import { Row } from '../../components/Row';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import { CustomAthlete, MAX_CUSTOM_ATHLETES } from '../../engine/customAthletes';
import { USER_DATA } from '../../engine/userData';
import { TEXT } from '../../i18n/text';
import { openQuestion } from '../../popups';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../../theme';
import { CustomPortrait } from './CustomPortrait';

const PORTRAIT_SIZE = 78;

const getFullName = ({ first_name: firstName, name }: CustomAthlete) => `${firstName} ${name}`;

function askDelete(custom: CustomAthlete): void {
  const { delete_title: title, delete_text: text } = TEXT.data.custom_athletes;
  openQuestion({
    title, text: text.replace('[NAME]', getFullName(custom)),
    onConfirm: () => {
      USER_DATA.deleteCustomAthlete(custom.id);
      SESSION.save();
    },
  });
}

function CustomCard({ custom, width }: { custom: CustomAthlete; width: number }) {
  const unit = useUnit();
  const { custom_athletes: texts, accessibility } = TEXT.data;
  const portraitSize = PORTRAIT_SIZE * unit;
  const gap = SIZES.margin * unit;
  const contentWidth = width - portraitSize - 3 * gap - 6 * unit;
  const buttonSize = SIZES.button * unit;
  return (
    <StackCard backgroundColor={COLORS.cardInCard}>
      <Row gap={SIZES.margin}>
        <CustomPortrait custom={custom} size={portraitSize} />
        <View style={{ flex: 1, gap: 6 * unit }}>
          <FittedLabel
            font="title" size={FONT_SIZES.subtitle} width={contentWidth} height={24 * unit}
            maxLines={1}>
            {getFullName(custom)}
          </FittedLabel>
          <Row gap={SIZES.margin}>
            <Button
              label={texts.edit} width={contentWidth - buttonSize - gap} height={buttonSize}
              onPress={() => ROUTER.navigate('custom_editor', { customId: custom.id })}
            />
            <IconButton
              icon="delete" label={`${accessibility.delete}, ${getFullName(custom)}`}
              color="red" size={buttonSize} onPress={() => askDelete(custom)}
            />
          </Row>
        </View>
      </Row>
    </StackCard>
  );
}

export function CustomAthletesScreen() {
  const { customAthletes } = useUserData();
  const { width: screenWidth, height: screenHeight, unit } = useLayout();
  const { custom_athletes: texts } = TEXT.data;
  return (
    <Screen
      background="office" titleIcon="recruit" onBack={() => ROUTER.navigate('home')}
      footer={(
        <Button
          label={texts.create} color="gold" width={RATIOS.cardWidth * screenWidth}
          height={RATIOS.buttonBottomBar * screenHeight}
          isDisabled={customAthletes.length >= MAX_CUSTOM_ATHLETES}
          onPress={() => ROUTER.navigate('custom_editor')}
        />
      )}>
      {({ width, height }) => (
        <Card
          width={width} style={{ height }}
          title={`${texts.title} (${customAthletes.length} / ${MAX_CUSTOM_ATHLETES})`}>
          <ScrollArea>
            <Label color={COLORS.grayText}>{texts.help}</Label>
            {customAthletes.map(
              custom => <CustomCard key={custom.id} custom={custom} width={width - LIST_MARGINS * unit} />)}
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
