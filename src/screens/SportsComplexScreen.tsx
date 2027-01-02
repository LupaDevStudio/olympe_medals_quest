/** Rooms of the sports complex, which can be bought and expanded. */
import React, { useState } from 'react';
import { Image, ScrollView, View } from 'react-native';

import { ROUTER } from '../app/router';
import { SESSION, useGame } from '../app/session';
import { THUMBNAILS } from '../assets/images';
import { getBackground } from '../components/Background';
import { Button, IconButton } from '../components/Button';
import { Card } from '../components/Card';
import { InformationRow } from '../components/InformationRow';
import { FittedLabel, Label } from '../components/Label';
import { Money } from '../components/Money';
import { ProgressiveList } from '../components/ProgressiveList';
import { Screen } from '../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../components/ScrollArea';
import { Touchable } from '../components/Touchable';
import { AUTOMATIONS, getAutomationRoom, isAutomationUnlocked } from '../engine/automation';
import { ROOM_SECRETS } from '../engine/constants';
import type { Game } from '../engine/game';
import { beginSponsors } from '../engine/goals';
import { getGenericActivityText } from '../engine/labels';
import {
  getRoomLevels, getRoomLevelText, getRoomsCards, RoomCard, RoomDetail, SPORTS_COMPLEX_ID,
} from '../engine/rooms';
import { TEXT } from '../i18n/text';
import { openMessage, openQuestion } from '../popups';
import { COLORS, FONT_SIZES, LINES, RADIUS, SIZES, useUnit } from '../theme';
import { launchImmediateDialog } from './immediateDialogs';
import { openAutomationSettings } from './planning/AutomationSettings';

const BUTTON_WIDTH = 0.3;

/* Information */

function openRoomInformation(game: Game, roomId: string): void {
  const { sports_complex: texts, rooms } = TEXT.data;
  openMessage(roomId === SPORTS_COMPLEX_ID
    ? { title: texts.sports_complex, text: texts.expansion_description }
    : {
      title: rooms[roomId].name,
      text: roomId === ROOM_SECRETS && game.hasHonestActivities()
        ? texts.honest_secret_room : rooms[roomId].description,
    });
}

function openActivityInformation(id: string): void {
  openMessage({
    title: getGenericActivityText(id), text: getGenericActivityText(id, 'description') });
}

function Details({ title, details }: { title: string; details: RoomDetail[] }) {
  const game = useGame();
  const unit = useUnit();
  return (
    <View style={{ gap: 10 * unit }}>
      <Label font="title" size={FONT_SIZES.subtitle} align="center">{title}</Label>
      {details.map(({ text, roomId, activityId }) => roomId || activityId ? (
        <InformationRow
          key={text} text={`  - ${text}`}
          onPress={() => roomId !== undefined
            ? openRoomInformation(game, roomId) : openActivityInformation(activityId!)}
        />
      ) : <Label key={text} size={FONT_SIZES.small}>{`  - ${text}`}</Label>)}
    </View>
  );
}

/* Cards */

function buyRoom(game: Game, { id, title, level, price }: RoomCard, onBought: () => void): void {
  const { sports_complex: texts, general } = TEXT.data;
  openQuestion({
    title: texts.buy_title,
    text: texts.buy_text.replace('[ROOM]', `${title} - ${general.level} ${level}`)
      .replace('[PRICE]', TEXT.formatNumber(price)),
    onConfirm: () => {
      game.buyRoom(id);
      beginSponsors(game);
      onBought();
      SESSION.save();
      // Someone may be waiting in the new room
      launchImmediateDialog(game);
    },
  });
}

/** Automation of the plannings made by a room, once the user knows it. */
const getAutomation = (game: Game, roomId: string) => AUTOMATIONS.find(
  id => getAutomationRoom(id) === roomId && isAutomationUnlocked(game, id));

type CardProps = {
  card: RoomCard;
  width: number;
  onFold: () => void;
  onBought: () => void;
};

function FoldedCard({ card, width, onFold }: CardProps) {
  const unit = useUnit();
  const game = useGame();
  const height = SIZES.smallRoom * unit;
  const imageSize = 0.8 * height;
  const priceWidth = card.isOwned ? 0 : 0.2 * width;
  const buttonSize = 0.65 * SIZES.header * unit;
  const automationId = getAutomation(game, card.id);
  // The price takes the place of this button, which is still displayed once unfolded
  const hasSettings = automationId !== undefined && card.isOwned;
  const textWidth = width - imageSize - priceWidth - buttonSize - 46 * unit -
    (hasSettings ? buttonSize + 9 * unit : 0);
  const levelText = getRoomLevelText(card);
  return (
    <Touchable
      onPress={onFold} label={`${card.title}, ${levelText}`} guideId={`room_${card.id}`}
      style={{
        width, height, flexDirection: 'row', alignItems: 'center', gap: 9 * unit,
        paddingHorizontal: 6 * unit, borderRadius: RADIUS.button * unit,
        borderWidth: LINES.thin * unit, borderColor: COLORS.border,
        backgroundColor: COLORS.cardInCard,
      }}
      pressedStyle={{ backgroundColor: COLORS.border }}>
      <Image
        source={THUMBNAILS[card.image]} fadeDuration={0}
        style={{
          width: imageSize, height: imageSize, borderRadius: 3 * unit,
          borderWidth: LINES.thin * unit, borderColor: COLORS.border,
        }}
      />
      <View style={{ width: textWidth, gap: 5 * unit }}>
        <FittedLabel
          font="title" size={FONT_SIZES.subtitle} width={textWidth} height={0.58 * height}
          maxLines={2}>
          {card.title}
        </FittedLabel>
        <Label color={COLORS.grayText} lines={1}>{levelText}</Label>
      </View>
      {!card.isOwned && (
        <Money
          amount={card.price} width={priceWidth} height={0.4 * height} size={FONT_SIZES.label}
          color={card.price <= game.money ? COLORS.white : COLORS.expense}
        />
      )}
      <View style={{ flexDirection: 'row', gap: 9 * unit, marginLeft: 'auto' }}>
        {hasSettings && (
          <IconButton
            icon="settings" label={`${TEXT.data.automation.settings}, ${card.title}`}
            size={buttonSize} radius={RADIUS.small}
            onPress={() => openAutomationSettings(automationId!)}
          />
        )}
        <IconButton
          icon="unfold" label={card.title} size={buttonSize} radius={RADIUS.small} onPress={onFold}
        />
      </View>
    </Touchable>
  );
}

function UnfoldedCard({ card, width, onFold, onBought }: CardProps) {
  const unit = useUnit();
  const game = useGame();
  const { sports_complex: texts, general } = TEXT.data;
  const { id, title, level, price, isOwned, image } = card;
  const imageWidth = BUTTON_WIDTH * width;
  const margin = SIZES.margin * unit;
  const automationId = getAutomation(game, id);
  const height = (SIZES.room + (isOwned ? 0 : SIZES.bigButton + SIZES.margin) +
    (automationId === undefined ? 0 : SIZES.button + SIZES.margin)) * unit;
  const getLevelName = (value: number) => `${general.level} ${value}`;
  return (
    <Card
      width={width} title={`${title} - ${getLevelName(level)}`} onFold={onFold}
      guideId={`room_${id}`}>
      <View style={{ flexDirection: 'row', height: height + 2 * margin, padding: margin, gap: margin }}>
        <View style={{ gap: margin }}>
          <Touchable
            onPress={() => openRoomInformation(game, id)}
            label={TEXT.data.accessibility.information.replace('@', title)}
            style={{
              borderRadius: 3 * unit, borderWidth: LINES.thin * unit, borderColor: COLORS.white,
              overflow: 'hidden',
            }}
            pressedStyle={{ opacity: 0.75 }}>
            <Image
              source={getBackground(image)} resizeMode="cover" fadeDuration={0}
              style={{ width: imageWidth, height: (SIZES.room - 2 * LINES.thin) * unit }}
            />
          </Touchable>
          {!isOwned && (
            <Button
              label={level === 1 ? texts.buy : texts.expand} price={price} width={imageWidth}
              height={SIZES.bigButton * unit} isDisabled={price > game.money}
              onPress={() => buyRoom(game, card, onBought)}
            />
          )}
          {automationId !== undefined && (
            <Button
              label={TEXT.data.automation.settings} width={imageWidth} height={SIZES.button * unit}
              size={FONT_SIZES.small} onPress={() => openAutomationSettings(automationId)}
            />
          )}
        </View>
        <View
          style={{
            flex: 1, borderRadius: RADIUS.portrait * unit, backgroundColor: COLORS.cardInCard,
          }}>
          <ScrollView
            nestedScrollEnabled persistentScrollbar indicatorStyle="white"
            contentContainerStyle={{ padding: margin, gap: margin }}>
            {getRoomLevels(game, card).map(({ level: value, details }, index) => (
              <React.Fragment key={value}>
                {index > 0 && (
                  <View style={{ height: LINES.thin * unit, backgroundColor: COLORS.border }} />
                )}
                <Details title={getLevelName(value)} details={details} />
              </React.Fragment>
            ))}
          </ScrollView>
        </View>
      </View>
    </Card>
  );
}

/* Screen */

export function SportsComplexScreen() {
  const unit = useUnit();
  const game = useGame();
  const [unfoldedIds, setUnfoldedIds] = useState<string[]>([]);
  const cards = getRoomsCards(game);
  const texts = TEXT.data.sports_complex;
  const fold = (id: string) => setUnfoldedIds(ids => ids.filter(other => other !== id));
  // The sports complex can still be expanded, which is displayed before this text
  const hasNoRoom = game.availableRooms.length === 0;
  return (
    <Screen
      titleIcon="sports_complex" money={game.money} navigationId="sports_complex"
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => (
        <Card width={width} title={texts.title} style={{ height }}>
          <ScrollArea isMain>
            {hasNoRoom && !cards.some(({ isOwned }) => !isOwned) && <Label>{texts.no_room}</Label>}
            <ProgressiveList items={cards} getKey={({ id }) => id}>
              {(card, index) => {
                const isUnfolded = unfoldedIds.includes(card.id);
                const CardComponent = isUnfolded ? UnfoldedCard : FoldedCard;
                const isLastForSale = !card.isOwned && cards[index + 1]?.isOwned !== false;
                return (
                  <>
                    <CardComponent
                      card={card} width={width - LIST_MARGINS * unit}
                      // The next level is displayed if it can already be bought
                      onBought={() => getRoomsCards(game).some(
                        ({ id, isOwned }) => id === card.id && isOwned) && fold(card.id)}
                      onFold={() => isUnfolded
                        ? fold(card.id) : setUnfoldedIds(ids => [...ids, card.id])}
                    />
                    {hasNoRoom && isLastForSale && <Label>{texts.no_room}</Label>}
                  </>
                );
              }}
            </ProgressiveList>
          </ScrollArea>
        </Card>
      )}
    </Screen>
  );
}
