/** Card of a sport in the tree. */
import React, { memo } from 'react';
import { View } from 'react-native';

import { SESSION, useGame } from '../../app/session';
import { Button, IconButton } from '../../components/Button';
import { Icon } from '../../components/Icon';
import { FittedLabel, Label } from '../../components/Label';
import { SPORTS } from '../../engine/data';
import type { Game } from '../../engine/game';
import { unlockOfficialSport } from '../../engine/phases';
import {
  canChooseSport, getSportInformation, getSportState, isSportKnown, startResearch,
} from '../../engine/sportsMenu';
import { TEXT, UNKNOWN_VALUE } from '../../i18n/text';
import { Pictogram } from '../../pictograms/Pictogram';
import { openContent, openQuestion } from '../../popups';
import { COLORS, FONT_SIZES, LINES, RADIUS, RATIOS, SIZES, STATS_COLORS, useLayout, useUnit } from '../../theme';

export const CARD_WIDTH = 200;
export const CARD_HEIGHT = 120;
const PICTOGRAM_HEIGHT = 200;
/** Height of the colors of the skills, compared to the card. */
const STATS_RATIO = 0.12;

function chooseSport(game: Game, sportId: string): void {
  const { sports, sports_menu: texts } = TEXT.data;
  if (SPORTS[sportId].category === 3) {
    unlockOfficialSport(game, sportId);
    SESSION.save();
    return;
  }
  const begin = () => {
    startResearch(game, sportId);
    SESSION.save();
  };
  const currentSport = game.getResearchedSport();
  if (currentSport === null) {
    begin();
    return;
  }
  const progress = Math.floor(100 * game.sportsUnlockingProgress[currentSport]);
  openQuestion({
    title: texts.cancel_research_title,
    text: texts.cancel_research_text.replace('@', sports[sportId].the_name)
      .replace('[SPORT]', sports[currentSport].name).replace('[PROGRESS]', String(progress)),
    onConfirm: begin,
  });
}

function SportInformation({ game, sportId }: { game: Game; sportId: string }) {
  const { width, unit } = useLayout();
  return (
    <>
      <Pictogram
        sportId={sportId} height={PICTOGRAM_HEIGHT * unit}
        width={RATIOS.cardWidth * width - (2 * SIZES.margin + 3) * unit}
      />
      <Label>{getSportInformation(game, sportId)}</Label>
    </>
  );
}

/** Negotiation of a sport: button to begin it, or progress. */
function SportProgress({ sportId }: { sportId: string }) {
  const unit = useUnit();
  const game = useGame();
  const { general, sports_menu: texts } = TEXT.data;
  const state = getSportState(game, sportId);
  const width = 0.8 * CARD_WIDTH * unit;
  if (state === 'locked') {
    return (
      <Button
        label={SPORTS[sportId].category === 3 ? general.unlock : texts.negotiate}
        width={width} height={0.25 * CARD_HEIGHT * unit}
        isDisabled={!canChooseSport(game, sportId)} onPress={() => chooseSport(game, sportId)}
      />
    );
  }
  if (state === 'unlocked') {
    return <Label font="title">{general.unlocked}</Label>;
  }
  const time = game.getLobbyingTime(sportId);
  return (
    <View style={{ alignItems: 'center', gap: 5 * unit }}>
      <Label font="title">{general.unlocking}</Label>
      <View
        style={{
          width, height: 8 * unit, borderRadius: 4 * unit, backgroundColor: COLORS.track,
          overflow: 'hidden',
        }}>
        <View
          style={{
            width: `${100 * game.sportsUnlockingProgress[sportId]}%`, height: '100%',
            backgroundColor: COLORS.gold,
          }}
        />
      </View>
      <Label size={FONT_SIZES.small} color={COLORS.gold}>
        {(time === 1 ? texts.time_left_one : texts.time_left).replace('[TIME]', String(time))}
      </Label>
    </View>
  );
}

export const SportCard = memo(({ sportId }: { sportId: string }) => {
  const unit = useUnit();
  const game = useGame();
  const { sports, accessibility } = TEXT.data;
  const state = getSportState(game, sportId);
  const isKnown = isSportKnown(game, sportId);
  const { name } = sports[sportId];
  const height = CARD_HEIGHT * unit;
  const nameWidth = (0.8 * CARD_WIDTH - (isKnown ? 0.5 * CARD_HEIGHT : 0)) * unit;
  return (
    <View
      style={{
        width: CARD_WIDTH * unit, height, backgroundColor: COLORS.bar,
        borderWidth: LINES.thin * unit,
        borderColor: state === 'locked' ? COLORS.border
          : state === 'in_research' ? COLORS.gold : COLORS.lightBlue,
      }}>
      <View
        style={{
          height: 0.4 * height, flexDirection: 'row', alignItems: 'center',
          justifyContent: isKnown ? 'space-between' : 'center', paddingHorizontal: 8 * unit,
        }}>
        {isKnown && <Icon name={`sports/${sportId}`} size={0.3 * height} />}
        <FittedLabel
          font="title" size={FONT_SIZES.button} width={nameWidth} height={0.4 * height}
          align="center" style={{ width: nameWidth }}>
          {isKnown ? name : UNKNOWN_VALUE}
        </FittedLabel>
        {isKnown && (
          <IconButton
            icon="tutorial" label={accessibility.information.replace('@', name)}
            size={0.2 * height} radius={RADIUS.small}
            onPress={() => openContent(name, <SportInformation game={game} sportId={sportId} />)}
          />
        )}
      </View>
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
        {isKnown && <SportProgress sportId={sportId} />}
      </View>
      <View style={{ height: STATS_RATIO * height, flexDirection: 'row', gap: LINES.thin * unit }}>
        {SPORTS[sportId].stats.map(stat => (
          <View key={stat} style={{ flex: 1, backgroundColor: STATS_COLORS[stat] }} />
        ))}
      </View>
    </View>
  );
});
