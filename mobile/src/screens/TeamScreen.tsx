/** List of the athletes, created little by little during the scroll. */
import React, { useMemo, useState } from 'react';
import { FlatList, Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { AthleteCard } from '../components/AthleteCard';
import { Background } from '../components/Background';
import { Button } from '../components/Buttons';
import { Athlete, SortKey, sortAthletes } from '../game/skills';
import { ICONS } from '../generated/images';
import team from '../generated/team.json';
import { protectPunctuation, useLanguage } from '../i18n';
import { COLORS, FONTS, MARGIN, RADIUS, TOUCH_SIZE } from '../theme';

const SORT_KEYS: SortKey[] = ['level', 'fatigue', 'salary', 'reputation'];

function renderAthlete({ item }: { item: Athlete }) {
  return <AthleteCard athlete={item} />;
}

export function TeamScreen({ onBack }: { onBack: () => void }) {
  const { texts } = useLanguage();
  const insets = useSafeAreaInsets();
  const [sortKey, setSortKey] = useState<SortKey>('level');
  const athletes = useMemo(() => sortAthletes(team, sortKey), [sortKey]);

  return (
    <Background name="sport_complex_1">
      <View style={[styles.header, { paddingTop: insets.top + 8 }]}>
        <Button label={texts.mobile.back} icon="left_arrow" onPress={onBack} />
        <Image source={ICONS.team} style={styles.titleIcon} />
        {/* Same width as the button, to keep the icon in the middle */}
        <View style={styles.space} />
      </View>
      <View style={[styles.card, { marginBottom: insets.bottom + MARGIN }]}>
        <Text accessibilityRole="header" style={styles.title}>
          {protectPunctuation(`${team.length} / ${team.length}${texts.game.team.athletes}`)}
        </Text>
        <View accessibilityRole="tablist" style={styles.sorts}>
          {SORT_KEYS.map(key => (
            <Pressable
              key={key}
              accessibilityRole="tab"
              accessibilityLabel={texts.mobile.sortBy.replace('@', texts.game.team.sort[key])}
              accessibilityState={{ selected: key === sortKey }}
              onPress={() => setSortKey(key)}
              style={[styles.sort, key === sortKey && styles.sortSelected]}>
              <Text style={styles.sortText} numberOfLines={1} adjustsFontSizeToFit>
                {texts.game.team.sort[key]}
              </Text>
            </Pressable>
          ))}
        </View>
        <FlatList
          data={athletes}
          keyExtractor={athlete => athlete.id}
          renderItem={renderAthlete}
          initialNumToRender={5}
        />
      </View>
    </Background>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingBottom: 8,
    borderBottomWidth: 2,
    borderBottomColor: COLORS.gold,
    backgroundColor: COLORS.navigation,
  },
  titleIcon: { width: 44, height: 44, resizeMode: 'contain' },
  space: { width: TOUCH_SIZE },
  card: {
    flex: 1,
    margin: MARGIN,
    padding: MARGIN,
    gap: MARGIN,
    borderRadius: RADIUS,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.card,
  },
  title: { color: COLORS.white, fontFamily: FONTS.title, fontSize: 17 },
  sorts: { flexDirection: 'row', borderRadius: RADIUS, backgroundColor: COLORS.pill },
  sort: {
    flex: 1,
    minHeight: TOUCH_SIZE,
    paddingHorizontal: 4,
    borderRadius: RADIUS,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sortSelected: { backgroundColor: COLORS.blue },
  sortText: { color: COLORS.white, fontFamily: FONTS.text, fontSize: 14 },
});
