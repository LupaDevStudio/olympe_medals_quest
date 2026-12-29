/** Card summarizing an athlete in the list of the team. */
import React, { memo } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

import {
  Athlete,
  MIN_FATIGUE_TIRED,
  MIN_FATIGUE_WARNING,
  POINTS_PER_RANK,
  Sport,
  getFlames,
  getRank,
} from '../game/skills';
import { ICONS, PORTRAITS } from '../generated/images';
import { Texts, formatShortMoney, getName, protectPunctuation, useLanguage } from '../i18n';
import { COLORS, FONTS, MARGIN, RADIUS, RANK_COLORS } from '../theme';

const LEVELS = Array.from({ length: POINTS_PER_RANK }, (_, index) => index + 1);

/** Sentence read by the screen readers instead of the bars and the icons. */
export function describeAthlete(athlete: Athlete, texts: Texts): string {
  const sports = athlete.sports.map(sport => {
    const { rank, level } = getRank(sport.points);
    return [
      texts.mobile.rank.replace('@', getName(texts.game.sports, sport.id)).replace('€', rank),
      texts.mobile.level.replace('@', String(level)),
      texts.mobile.flames[getFlames(sport.learningRate)],
    ]
      .filter(text => text !== '')
      .join(', ');
  });
  return [
    `${athlete.firstName} ${athlete.name}`,
    ...sports,
    texts.mobile.fatigue.replace('@', String(Math.round(100 * athlete.fatigue))),
    getName(texts.game.traits, athlete.trait),
    texts.mobile.salary.replace('@', String(athlete.salary)),
    texts.mobile.followers.replace('@', String(athlete.reputation)),
  ].join('. ');
}

function SportRow({ sport, texts }: { sport: Sport; texts: Texts }) {
  const { rank, level } = getRank(sport.points);
  return (
    <View style={styles.row}>
      <Text style={styles.sport}>{getName(texts.game.sports, sport.id)}</Text>
      {Array.from({ length: getFlames(sport.learningRate) }, (_, index) => (
        <Image key={index} source={ICONS.flame} style={styles.flame} />
      ))}
      <View style={[styles.rank, { backgroundColor: RANK_COLORS[rank] }]}>
        <Text style={styles.rankText} maxFontSizeMultiplier={1.3}>
          {rank}
        </Text>
      </View>
      <View style={styles.levels}>
        {LEVELS.map(value => (
          <View key={value} style={[styles.level, value <= level && styles.levelFilled]} />
        ))}
      </View>
    </View>
  );
}

function getFatigueColor(fatigue: number): string {
  if (fatigue >= MIN_FATIGUE_TIRED) {
    return COLORS.red;
  }
  return fatigue >= MIN_FATIGUE_WARNING ? COLORS.gold : COLORS.green;
}

function Card({ athlete }: { athlete: Athlete }) {
  const { language, texts } = useLanguage();
  const fatigueStyle = {
    width: `${100 * athlete.fatigue}%` as const,
    backgroundColor: getFatigueColor(athlete.fatigue),
  };
  return (
    <View accessible accessibilityLabel={describeAthlete(athlete, texts)} style={styles.card}>
      <View style={styles.row}>
        <View>
          <Image source={PORTRAITS[athlete.id]} style={styles.portrait} />
          <Image source={ICONS[`sports/${athlete.mainSport}`]} style={styles.badge} />
        </View>
        <View style={styles.names}>
          <Text style={styles.name}>{athlete.firstName}</Text>
          <Text style={styles.name}>{athlete.name}</Text>
        </View>
      </View>
      {athlete.sports.map(sport => (
        <SportRow key={sport.id} sport={sport} texts={texts} />
      ))}
      <View style={styles.row}>
        <Text style={styles.information}>{texts.game.general.fatigue}</Text>
        <View style={styles.fatigue}>
          <View style={[styles.fatigueValue, fatigueStyle]} />
        </View>
      </View>
      <Text style={styles.information}>
        {protectPunctuation(
          `${getName(texts.game.traits, athlete.trait)}  -  ${texts.game.general.salary}` +
            `${formatShortMoney(athlete.salary, language)} ¤`,
        )}
      </Text>
    </View>
  );
}

/** The cards already displayed are not computed again when the list is sorted. */
export const AthleteCard = memo(Card);

const styles = StyleSheet.create({
  card: {
    padding: MARGIN,
    marginBottom: MARGIN,
    gap: 8,
    borderRadius: RADIUS,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.cardInCard,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  portrait: { width: 64, height: 64, borderRadius: RADIUS, backgroundColor: COLORS.portrait },
  badge: {
    position: 'absolute',
    top: -4,
    right: -8,
    width: 26,
    height: 26,
    borderRadius: 13,
    borderWidth: 2,
    borderColor: COLORS.gold,
    backgroundColor: COLORS.darkBlue,
  },
  names: { flex: 1, marginLeft: MARGIN },
  name: { color: COLORS.white, fontFamily: FONTS.title, fontSize: 15 },
  sport: { flex: 1, color: COLORS.white, fontFamily: FONTS.text, fontSize: 14 },
  flame: { width: 14, height: 18, resizeMode: 'contain' },
  rank: { minWidth: 22, borderRadius: 5, alignItems: 'center' },
  rankText: { color: COLORS.darkBlue, fontFamily: FONTS.title, fontSize: 15 },
  levels: { flexDirection: 'row', gap: 3 },
  level: { width: 5, height: 14, borderRadius: 2, backgroundColor: COLORS.border },
  levelFilled: { backgroundColor: COLORS.white },
  information: { color: COLORS.grayText, fontFamily: FONTS.text, fontSize: 12 },
  fatigue: {
    flex: 1,
    height: 9,
    borderRadius: 5,
    overflow: 'hidden',
    backgroundColor: COLORS.border,
  },
  fatigueValue: { height: '100%', borderRadius: 5 },
});
