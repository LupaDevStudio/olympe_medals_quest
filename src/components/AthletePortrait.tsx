/** Framed portraits of the athletes and of the characters. */
import React from 'react';
import { Image, StyleProp, View, ViewStyle } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { useOptionalGame } from '../app/session';
import { CHARACTERS, FLAGS } from '../assets/images';
import type { Athlete } from '../engine/athlete';
import { SPORTS } from '../engine/data';
import type { Mood } from '../engine/types';
import type { GuideTargetId } from '../guides/targets';
import { TEXT } from '../i18n/text';
import { Portrait } from '../portraits/Portrait';
import { COLORS, LINES, RADIUS, STATS_COLORS, useUnit } from '../theme';
import { Icon } from './Icon';
import { Touchable } from './Touchable';

/** Size of the badge with the best sport, and position of its center, compared to the portrait. */
const BADGE_SIZE = 0.4;
const BADGE_POSITION = 0.92;
/** With this size, the badge does not hide anything. */
const IMAGE_RATIO_WITH_BADGE = 0.92;
const IMAGE_RATIO = 0.9;

/** Position on a circle whose size is 100, the angle being between 0 and 1. */
function getCirclePoint(angle: number, radius: number): string {
  const position = 2 * Math.PI * angle;
  return `${50 + radius * Math.sin(position)} ${50 - radius * Math.cos(position)}`;
}

/** Icon of a sport, surrounded by the colors of its skills. */
export function SportBadge({ sportId, size }: { sportId: string; size: number }) {
  const { stats } = SPORTS[sportId];
  const width = 9;
  const radius = 50 - width / 2;
  return (
    <View
      style={{
        width: size, height: size, borderRadius: size / 2, backgroundColor: COLORS.darkBlue,
        alignItems: 'center', justifyContent: 'center',
      }}>
      <Svg width={size} height={size} viewBox="0 0 100 100" style={{ position: 'absolute' }}>
        {stats.map((stat, index) => (
          <Path
            key={stat} fill="none" stroke={STATS_COLORS[stat]} strokeWidth={width}
            // A complete circle needs two arcs
            d={`M${getCirclePoint(index / stats.length, radius)} ` +
              [0.5, 1].map(ratio => `A${radius} ${radius} 0 0 1 ` +
                getCirclePoint((index + ratio) / stats.length, radius)).join(' ')}
          />
        ))}
      </Svg>
      <Icon name={`sports/${sportId}`} size={0.7 * size} />
    </View>
  );
}

type FrameProps = {
  size: number;
  /** Name read by the screen readers. */
  label?: string;
  onPress?: () => void;
  badge?: React.ReactNode;
  children: React.ReactNode;
  style?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
};

/** The white frame shows the portraits that can be pressed. */
function PortraitFrame({ size, label, onPress, badge, children, style, guideId }: FrameProps) {
  const unit = useUnit();
  const borderRadius = Math.min(RADIUS.portrait * unit, size / 4);
  return (
    <Touchable
      onPress={onPress} label={label} guideId={guideId}
      style={[{ width: size, height: size }, style]} pressedStyle={{ opacity: 0.75 }}>
      <View
        style={{
          flex: 1, borderRadius, overflow: 'hidden', backgroundColor: COLORS.portrait,
          alignItems: 'center', justifyContent: 'flex-end',
        }}>
        <View
          style={{
            position: 'absolute', left: -0.1 * size, top: -0.45 * size, width: 1.2 * size,
            height: 1.2 * size, borderRadius: 0.6 * size, backgroundColor: COLORS.pill,
          }}
        />
        {children}
      </View>
      <View
        style={{
          position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, borderRadius,
          borderWidth: LINES.large * 0.8 * unit,
          borderColor: onPress === undefined ? COLORS.border : COLORS.white,
        }}
      />
      {badge}
    </Touchable>
  );
}

type AthletePortraitProps = {
  athlete: Athlete;
  size: number;
  onPress?: () => void;
  /** Whether the best sport is displayed on the corner. */
  hasBadge?: boolean;
  /** Icon displayed when the athlete is absent. */
  hasHurtIcon?: boolean;
  /** Medal displayed on the corner. */
  medal?: React.ReactNode;
  mood?: Mood;
  style?: StyleProp<ViewStyle>;
  guideId?: GuideTargetId;
};

export function AthletePortrait({
  athlete, size, onPress, hasBadge = false, hasHurtIcon = false, medal, mood, style, guideId,
}: AthletePortraitProps) {
  const game = useOptionalGame();
  const mainSport = hasBadge && game !== null ? athlete.getMainSport(game.unlockedSports) : '';
  const hasSport = mainSport !== '';
  const badgeSize = BADGE_SIZE * size;
  return (
    <PortraitFrame
      size={size} onPress={onPress} style={style} guideId={guideId}
      label={onPress && athlete.fullName + (hasSport
        ? `, ${TEXT.data.accessibility.best_sport.replace('@', TEXT.data.sports[mainSport].name)}`
        : '')}
      badge={hasSport && (
        <View
          style={{
            position: 'absolute', left: BADGE_POSITION * size - badgeSize / 2,
            top: (1 - BADGE_POSITION) * size - badgeSize / 2,
          }}>
          <SportBadge sportId={mainSport} size={badgeSize} />
        </View>
      )}>
      <Portrait
        athlete={athlete} mood={mood}
        size={(hasSport ? IMAGE_RATIO_WITH_BADGE : IMAGE_RATIO) * size}
      />
      {hasHurtIcon && athlete.isHurt && (
        <View style={{ position: 'absolute', right: 0.04 * size, bottom: 0.04 * size }}>
          <Icon name="hurt" size={0.3 * size} />
        </View>
      )}
      {medal !== undefined && (
        <View style={{ position: 'absolute', right: 0.03 * size, bottom: 0.03 * size }}>
          {medal}
        </View>
      )}
    </PortraitFrame>
  );
}

type CharacterPortraitProps = {
  characterId: string;
  size: number;
  /** Width, if it is not a square. */
  width?: number;
  /** Only the silhouette is displayed, on a gray background. */
  isHidden?: boolean;
  isFramed?: boolean;
};

export function CharacterPortrait({
  characterId, size, width = size, isHidden = false, isFramed = false,
}: CharacterPortraitProps) {
  const unit = useUnit();
  return (
    <View
      style={{
        width, height: size, borderRadius: Math.min(RADIUS.portrait * unit, width / 4),
        overflow: 'hidden', alignItems: 'center', justifyContent: 'flex-end',
        backgroundColor: isHidden ? COLORS.disabled : isFramed ? COLORS.portrait : undefined,
        borderWidth: isFramed ? LINES.thin * unit : 0, borderColor: COLORS.border,
      }}>
      <Image
        source={CHARACTERS[`${characterId}/neutral`]} fadeDuration={0} resizeMode="contain"
        tintColor={isHidden ? COLORS.darkBlue : undefined} style={{ width: size, height: size }}
      />
    </View>
  );
}

export function Flag({ country, height }: { country: string; height: number }) {
  const unit = useUnit();
  return (
    <View
      style={{
        borderRadius: 3 * unit, overflow: 'hidden', borderWidth: LINES.thin * unit,
        borderColor: COLORS.border,
      }}>
      <Image
        source={FLAGS[country]} fadeDuration={0} resizeMode="stretch"
        style={{ height, width: 1.73 * height }}
      />
    </View>
  );
}
