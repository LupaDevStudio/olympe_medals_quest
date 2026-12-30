/** Card with the main information and the best sports of an athlete. */
import React, { ReactNode } from 'react';
import { View } from 'react-native';

import type { Athlete } from '../engine/athlete';
import type { Skill, StatId } from '../engine/types';
import type { GuideTargetId } from '../guides/targets';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../theme';
import { AthletePortrait } from './AthletePortrait';
import { Card } from './Card';
import { Icon } from './Icon';
import { Label } from './Label';
import { Money } from './Money';
import { FatigueBar } from './Progress';
import { SkillsList } from './Skills';
import { Touchable } from './Touchable';

/** Name of the athlete, on two lines. */
export const getShortTitle = (athlete: Athlete) => `${athlete.firstName}\n${athlete.name}`;

type HeaderProps = {
  athlete: Athlete;
  onPress?: () => void;
  medal?: ReactNode;
  guideId?: GuideTargetId;
};

/** Portrait on the left of a big header. */
export function usePortraitPart({ athlete, onPress, medal, guideId }: HeaderProps) {
  const unit = useUnit();
  const size = 0.8 * SIZES.bigHeader * unit;
  return {
    width: size,
    element: (
      <AthletePortrait
        athlete={athlete} size={size} onPress={onPress} hasBadge hasHurtIcon medal={medal}
        guideId={guideId}
      />
    ),
  };
}

type Props = {
  athlete: Athlete;
  width: number;
  information: string;
  /** Problem displayed before the other information. */
  alert?: string;
  /** Skill displayed before the best sports. */
  statId?: StatId;
  /** Whether the fatigue is displayed. */
  hasFatigue?: boolean;
  /** The card can be pressed, or unfolded. */
  onPress?: () => void;
  onFold?: () => void;
  /** Money displayed in the header. */
  price?: number;
  guideId?: GuideTargetId;
  guidePrefix?: string;
};

export function AthleteSummary({
  athlete, width, information, alert, statId, hasFatigue = false, onPress, onFold, price, guideId, guidePrefix,
}: Props) {
  const unit = useUnit();
  const portrait = usePortraitPart({
    athlete, onPress, guideId: guidePrefix && `${guidePrefix}_portrait`,
  });
  const priceWidth = 0.33 * width;
  const numberLines = information.split('\n').length + Number(alert !== undefined);
  // Displayed from the last one to the first one
  const skills: [string, Skill][] = [
    ...athlete.getBestSports(),
    ...statId === undefined ? [] : [[statId, athlete.stats[statId]] as [string, Skill]]];
  const right = onPress !== undefined
    ? { width: 14 * unit, element: <Icon name="right_arrow" size={14 * unit} /> }
    : {
      width: priceWidth,
      element: (
        <Touchable guideId={guidePrefix && `${guidePrefix}_price`} style={{}}>
          <Money amount={price ?? 0} width={priceWidth} height={0.5 * SIZES.bigHeader * unit} />
        </Touchable>
      ),
    };
  return (
    <Card
      width={width} title={getShortTitle(athlete)} titleSize={FONT_SIZES.label}
      headerHeight={SIZES.bigHeader} left={portrait} right={right} isFolded hasLine
      onFold={onFold} onPress={onPress} label={onPress && [athlete.fullName, alert, information].filter(Boolean).join('. ')}
      guideId={guideId}>
      <View
        style={{
          paddingHorizontal: 0.05 * width, paddingTop: 6 * unit, paddingBottom: 8 * unit,
        }}>
        <SkillsList skills={skills} width={0.9 * width} />
        {hasFatigue && (
          <FatigueBar
            fatigue={athlete.fatigue} hasBackground={false} height={SIZES.information * unit}
          />
        )}
        <Touchable guideId={guidePrefix && `${guidePrefix}_information`} style={{}}>
          <View
            style={{
              minHeight: numberLines * SIZES.information * unit, justifyContent: 'center',
              gap: 3 * unit,
            }}>
            {alert !== undefined && (
              <Label size={FONT_SIZES.small} color={COLORS.expense}>{alert}</Label>
            )}
            <Label size={FONT_SIZES.small} color={COLORS.grayText}>{information}</Label>
          </View>
        </Touchable>
      </View>
    </Card>
  );
}

/** Text with the age of an athlete. */
export const getAgeText = (athlete: Athlete) =>
  TEXT.data.general.age.replace('@', String(athlete.age));
