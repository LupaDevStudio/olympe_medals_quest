/** Skills of the athletes: name, progress, rank and level. */
import React from 'react';
import { View } from 'react-native';

import { LEARNING_RATE_DOUBLE_FLAME, LEARNING_RATE_FLAME } from '../engine/constants';
import { SPORTS } from '../engine/data';
import { range } from '../engine/math';
import { getRank } from '../engine/skills';
import type { Skill, StatId } from '../engine/types';
import type { GuideTargetId } from '../guides/targets';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, RANK_COLORS, SIZES, STATS_COLORS, useUnit } from '../theme';
import { Icon } from './Icon';
import { FittedLabel, Label } from './Label';
import { Touchable } from './Touchable';

/** Widths compared to the one of the list. */
const FLAME_WIDTH = 0.054;
const RANK_WIDTH = 0.06;
const BARS_WIDTH = 0.29;
const LEVEL_UP_WIDTH = 0.06;
const NAME_WIDTH = 0.4;
/** Space taken by the names when there is not any arrow. */
const EXTRA_NAME_WIDTH = 0.1;
const NUMBER_BARS = 10;
/** Opacity of the skills which are useless in the best sport of the athlete. */
const OPACITY_USELESS = 0.5;

type RowProps = {
  id: string;
  skill: Skill;
  /** Points won at the end of the trimester. */
  gain: number;
  hasLevelUp: boolean;
  isUseless: boolean;
  /** Whether the sport is on the portrait, for the ones which can be pinned. */
  isPinned?: boolean;
  onPress?: () => void;
  width: number;
  guideId?: GuideTargetId;
};

function SkillRow({
  id, skill, gain, hasLevelUp, isUseless, isPinned, onPress, width, guideId,
}: RowProps) {
  const unit = useUnit();
  const { stats, sports, accessibility } = TEXT.data;
  const isStat = id in stats;
  const name = isStat ? (stats as Record<string, string>)[id] : sports[id].name;
  const colors = isStat ? [id as StatId] : SPORTS[id].stats;
  const current = getRank(skill.points);
  const next = getRank(skill.points + gain);
  const isLevelUp = next.rank !== current.rank;
  const flames = skill.learning_rate === LEARNING_RATE_DOUBLE_FLAME ? 2
    : skill.learning_rate >= LEARNING_RATE_FLAME ? 1 : 0;
  const height = (SIZES.skill - 5) * unit;
  const nameWidth = width *
    (NAME_WIDTH + (hasLevelUp ? 0 : EXTRA_NAME_WIDTH) + (2 - flames) * FLAME_WIDTH);
  const description = [
    name, accessibility.rank.replace('@', next.rank).replace('€', String(next.level)),
    ...flames > 0 ? [flames === 2 ? accessibility.progress_double : accessibility.progress_fast] : [],
    ...isLevelUp ? [accessibility.level_up] : [],
    ...isPinned === undefined ? []
      : [isPinned ? accessibility.pinned : accessibility.not_pinned]].join(', ');
  return (
    <Touchable
      guideId={guideId} onPress={onPress} label={onPress && description}
      style={{ height: SIZES.skill * unit, width, opacity: isUseless ? OPACITY_USELESS : 1 }}
      pressedStyle={{ opacity: 0.75 }}>
      <View
        accessible={onPress === undefined} accessibilityLabel={onPress ? undefined : description}
        style={{ flex: 1, flexDirection: 'row', alignItems: 'center' }}>
        <View style={{ width: 4 * unit, height: height - 8 * unit, marginRight: 6 * unit }}>
          {colors.map(stat => (
            <View key={stat} style={{ flex: 1, backgroundColor: STATS_COLORS[stat] }} />
          ))}
        </View>
        <FittedLabel
          font="title" width={nameWidth - 10 * unit} height={height}
          style={{ width: nameWidth - 10 * unit }}>
          {name}
        </FittedLabel>
        {range(flames).map(index => (
          <Icon key={index} name="flame" size={FLAME_WIDTH * width} />
        ))}
        <View
          style={{
            width: RANK_WIDTH * width, height, borderRadius: 5 * unit, marginLeft: 0.012 * width,
            alignItems: 'center', justifyContent: 'center',
            backgroundColor: RANK_COLORS[next.rank],
          }}>
          <Label font="title" size={FONT_SIZES.title} color={COLORS.black} lines={1}>
            {next.rank}
          </Label>
        </View>
        <View
          style={{
            width: BARS_WIDTH * width, height: 0.7 * height, flexDirection: 'row',
            gap: 0.0108 * width, marginLeft: 0.03 * width,
          }}>
          {range(NUMBER_BARS).map(index => (
            <View
              key={index}
              style={{
                flex: 1, borderRadius: 2 * unit,
                backgroundColor: index + 1 <= current.level && !isLevelUp ? COLORS.white
                  : index + 1 <= next.level ? COLORS.gold : COLORS.track,
              }}
            />
          ))}
        </View>
        {hasLevelUp && (
          <View style={{ flex: 1, alignItems: 'flex-end' }}>
            {isLevelUp && <Icon name="level_up" size={0.9 * LEVEL_UP_WIDTH * width} />}
            {isPinned !== undefined && (
              <Icon
                name="pin" size={LEVEL_UP_WIDTH * width}
                color={isPinned ? COLORS.gold : COLORS.grayText}
              />
            )}
          </View>
        )}
      </View>
    </Touchable>
  );
}

type Props = {
  /** Displayed from the bottom to the top, as in the engine. */
  skills: [string, Skill][];
  gains?: Record<string, number>;
  /** The skills which are useless in this sport are discreet. */
  mainSport?: string;
  /** Whether there is a space for the arrows of the new ranks. */
  hasLevelUp?: boolean;
  width: number;
  /** Whether the first talented skill can be shown by the guides. */
  hasGuide?: boolean;
  /** Sports displayed on the portrait, when the user can choose them. */
  pinnedSports?: string[];
  onPin?: (sportId: string) => void;
};

export function SkillsList({
  skills, gains = {}, mainSport = '', hasLevelUp = false, width, hasGuide = false, pinnedSports,
  onPin,
}: Props) {
  const displayedSkills = [...skills].reverse();
  const firstTalent = displayedSkills.find(([, skill]) => skill.learning_rate > 1)?.[0];
  return (
    <View>
      {displayedSkills.map(([id, skill]) => (
        <SkillRow
          key={id} id={id} skill={skill} gain={gains[id] ?? 0}
          hasLevelUp={hasLevelUp || onPin !== undefined}
          {...onPin !== undefined && id in SPORTS
            ? {
              isPinned: pinnedSports?.includes(id) ?? false, onPress: () => onPin(id),
              guideId: `pin_${id}`,
            } : { guideId: hasGuide && id === firstTalent ? 'flames' : undefined }}
          width={width}
          isUseless={mainSport !== '' && id in TEXT.data.stats &&
            !SPORTS[mainSport].stats.includes(id as StatId)}
        />
      ))}
    </View>
  );
}
