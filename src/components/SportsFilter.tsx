/** Choice of the sport of the athletes displayed in a list. */
import React from 'react';
import { ScrollView } from 'react-native';

import { TEXT } from '../i18n/text';
import { useUnit } from '../theme';
import { IconOption } from './Options';

/** Size of the icons of the sports. */
const FILTER_SIZE = 42;

type Props = {
  sports: string[];
  /** Empty if all the sports are displayed. */
  selectedId: string;
  onSelect: (id: string) => void;
};

export function SportsFilter({ sports, selectedId, onSelect }: Props) {
  const unit = useUnit();
  const size = FILTER_SIZE * unit;
  return (
    <ScrollView
      horizontal showsHorizontalScrollIndicator={false}
      style={{ flexGrow: 0, marginHorizontal: 10 * unit, marginTop: 8 * unit }}
      contentContainerStyle={{ gap: 6 * unit }}>
      {['', ...sports].map(id => (
        <IconOption
          key={id} icon={id === '' ? 'team' : `sports/${id}`}
          label={id === '' ? TEXT.data.accessibility.all_sports : TEXT.data.sports[id].name}
          isSelected={id === selectedId} onPress={() => onSelect(id)} width={size} height={size}
        />
      ))}
    </ScrollView>
  );
}
