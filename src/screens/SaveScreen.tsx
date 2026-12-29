/** Choice of the game: three saves at most. */
import React, { useEffect, useState } from 'react';
import { View } from 'react-native';

import { Overlay } from '../app/overlays';
import { ROUTER } from '../app/router';
import { SESSION, useUserData } from '../app/session';
import { AthletePortrait, CharacterPortrait } from '../components/AthletePortrait';
import { Button, IconButton } from '../components/Button';
import { Card } from '../components/Card';
import { FittedLabel, Label } from '../components/Label';
import { Money } from '../components/Money';
import { ChoiceCard } from '../components/Options';
import { Pill } from '../components/Pill';
import { ContentArea, Screen } from '../components/Screen';
import type { Difficulty, Heritage } from '../engine/types';
import { GameId, GAMES_IDS, USER_DATA } from '../engine/userData';
import { TEXT } from '../i18n/text';
import { openPopup, openQuestion } from '../popups';
import { Popup } from '../popups/Popup';
import { COLORS, FONT_SIZES, RATIOS, SIZES, useLayout, useUnit } from '../theme';

const GAP = 10;
/** Number of characters met displayed with their complete portrait. */
const MIN_CHARACTERS = 8;

function launchGame(id: GameId): void {
  SESSION.gameId = id;
  if (SESSION.game.seenDialogs.includes('introduction')) {
    ROUTER.navigate('game');
  } else {
    ROUTER.navigate('dialog', { dialogId: 'introduction', nextScreen: 'game' });
  }
}

/* New game */

function NewGamePopup({ overlay }: { overlay: Overlay }) {
  const { save, popup, general } = TEXT.data;
  const [difficulty, setDifficulty] = useState<Difficulty>('medium');
  const [heritage, setHeritage] = useState<Heritage | 'none'>('none');
  return (
    <Popup
      overlay={overlay} title={save.difficulty_title}
      buttons={[
        { label: general.cancel },
        {
          label: save.start,
          color: 'gold',
          onPress: () => {
            const id = USER_DATA.startGame(difficulty, heritage === 'none' ? '' : heritage);
            SESSION.save();
            launchGame(id);
          },
        }]}>
      <Label>{popup.choose_difficulty.text}</Label>
      {(Object.entries(save.difficulties) as [Difficulty, string][]).map(([id, description]) => (
        <ChoiceCard
          key={id} title={save[id]} subtitle={description} isSelected={id === difficulty}
          onPress={() => setDifficulty(id)}
        />
      ))}
      {/* Reward for the users who have already finished the story */}
      {USER_DATA.hasHeritage && (
        <>
          <Label>{save.heritage_text}</Label>
          {(Object.keys(save.heritages) as (keyof typeof save.heritages)[]).map(id => (
            <ChoiceCard
              key={id} title={save.heritages[id].name} subtitle={save.heritages[id].description}
              isSelected={id === heritage} onPress={() => setHeritage(id)}
            />
          ))}
        </>
      )}
    </Popup>
  );
}

const openNewGame = () => openPopup(overlay => <NewGamePopup overlay={overlay} />, () => {});

/* Saves */

/** Date written in the saves: month/day/year - hour:minutes. */
function formatDate(date: string | null): string {
  const parts = date?.match(/^(\d+)\/(\d+)\/(\d+) - (\d+):(\d+)$/);
  if (!parts) {
    return '';
  }
  const [, month, day, year, hour, minutes] = parts;
  return TEXT.isFrench ? `${day}/${month}/${year} - ${hour}h${minutes}` : parts[0];
}

/** The user has to confirm twice. */
function askDeleteGame(id: GameId): void {
  const { delete_game_confirmation_1: first, delete_game_confirmation_2: second } = TEXT.data.popup;
  openQuestion({
    ...first,
    onConfirm: () => openQuestion({
      ...second,
      onConfirm: () => {
        USER_DATA.deleteGame(id);
        SESSION.save();
      },
    }),
  });
}

function SaveCard({ id, width, height }: { id: GameId } & ContentArea) {
  const unit = useUnit();
  const { save, team, accessibility } = TEXT.data;
  const game = USER_DATA.games[id];
  if (game === null) {
    return null;
  }
  const headerHeight = SIZES.smallHeader * unit;
  const margin = GAP * unit;
  const bodyHeight = height - headerHeight;
  const portraitSize = 0.6 * bodyHeight;
  const informationWidth = width - portraitSize - 3 * margin;
  const rowHeight = (portraitSize - 2 * 0.05 * bodyHeight) / 2;
  const pillWidth = (informationWidth - margin) / 2;
  const characters = game.allies;
  const characterGap = 3 * unit;
  const numberCharacters = Math.max(MIN_CHARACTERS, characters.length);
  const characterWidth = (informationWidth - characterGap * (numberCharacters - 1)) /
    numberCharacters;
  const number = game.team.length;
  const bestAthlete = game.getBestAthlete();
  const deleteSize = 0.65 * headerHeight;
  return (
    <Card
      width={width} headerHeight={SIZES.smallHeader} style={{ height }}
      title={save.save.replace('@', String(id)).replace('€', save[game.difficulty])}
      right={{
        width: deleteSize,
        element: (
          <IconButton
            icon="delete" label={accessibility.delete} size={deleteSize} iconRatio={0.6}
            color="red" radius={7} onPress={() => askDeleteGame(id)}
          />
        ),
      }}>
      <View style={{ flex: 1, flexDirection: 'row', padding: margin, paddingTop: 0.05 * bodyHeight, gap: margin }}>
        <View style={{ width: portraitSize, gap: 0.05 * bodyHeight }}>
          {bestAthlete === null ? <View style={{ height: portraitSize }} /> : (
            <AthletePortrait athlete={bestAthlete} size={portraitSize} />
          )}
          <Button
            label={save.load} width={portraitSize} height={0.25 * bodyHeight}
            onPress={() => launchGame(id)}
          />
        </View>
        <View style={{ flex: 1 }}>
          <View style={{ height: rowHeight, flexDirection: 'row', gap: characterGap }}>
            {characters.map(characterId => (
              <CharacterPortrait
                key={characterId} characterId={characterId} size={rowHeight}
                width={characterWidth} isFramed
              />
            ))}
          </View>
          <View
            style={{
              flexDirection: 'row', gap: margin, marginTop: 0.05 * bodyHeight,
              paddingBottom: 0.05 * bodyHeight, borderBottomWidth: 1.5 * unit,
              borderBottomColor: COLORS.border,
            }}>
            <Pill
              text={number + (number > 1 ? team.athletes : team.athlete)} width={pillWidth}
              height={rowHeight} size={FONT_SIZES.label}
            />
            <Money amount={game.money} width={pillWidth} height={rowHeight} />
          </View>
          <View style={{ flex: 1, justifyContent: 'center' }}>
            <FittedLabel
              size={FONT_SIZES.small} width={informationWidth} height={0.3 * bodyHeight}>
              {save.information.replace('[YEAR]', String(game.year))
                .replace('[TRIMESTER]', String(game.trimester))
                .replace('[DATE]', formatDate(game.lastTimePlayed))}
            </FittedLabel>
          </View>
        </View>
      </View>
    </Card>
  );
}

export function SaveScreen() {
  const userData = useUserData();
  const { width, height, unit } = useLayout();
  useEffect(() => {
    if (USER_DATA.listGames.length === 0) {
      openNewGame();
    }
  }, []);
  return (
    <Screen
      background="office"
      onBack={() => ROUTER.navigate('home')}
      footer={(
        <Button
          label={TEXT.data.save.new_game} color="gold" width={0.4 * width}
          height={RATIOS.buttonBottomBar * height} isDisabled={!userData.canStartGame}
          onPress={openNewGame} style={{ marginLeft: 0.27 * width }}
        />
      )}>
      {area => (
        <View style={{ gap: GAP * unit }}>
          {GAMES_IDS.filter(id => userData.games[id] !== null).map(id => (
            <SaveCard
              key={id} id={id} width={area.width} height={(area.height - 2 * GAP * unit) / 3}
            />
          ))}
        </View>
      )}
    </Screen>
  );
}
