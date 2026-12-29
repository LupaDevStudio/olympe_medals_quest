/** Text with a button displaying more information. */
import React from 'react';

import { TEXT } from '../i18n/text';
import { FONT_SIZES, FontId, RADIUS, SIZES, useUnit } from '../theme';
import { IconButton } from './Button';
import { Label } from './Label';
import { Row } from './Row';

type Props = {
  text: string;
  size?: number;
  font?: FontId;
  onPress: () => void;
};

export function InformationRow({ text, size = FONT_SIZES.small, font, onPress }: Props) {
  const unit = useUnit();
  return (
    <Row gap={10}>
      <Label size={size} font={font} style={{ flex: 1 }}>{text}</Label>
      <IconButton
        icon="tutorial" label={TEXT.data.accessibility.information.replace('@', text.trim())}
        size={SIZES.label * unit} radius={RADIUS.small} onPress={onPress}
      />
    </Row>
  );
}
