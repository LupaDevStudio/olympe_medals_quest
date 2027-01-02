/** Athletes who would like to join the team. */
import React from 'react';
import { View } from 'react-native';

import { ROUTER, ScreensParams } from '../app/router';
import { useRememberedState, useToggledIds } from '../app/screenMemory';
import { SESSION, useGame } from '../app/session';
import { AthletePortrait } from '../components/AthletePortrait';
import { AthleteSummary, getAgeText } from '../components/AthleteSummary';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { Label } from '../components/Label';
import { Money } from '../components/Money';
import { Pill } from '../components/Pill';
import { ProgressiveList } from '../components/ProgressiveList';
import { Screen } from '../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../components/ScrollArea';
import { SortControl } from '../components/Select';
import { SkillsList } from '../components/Skills';
import { SportsFilter } from '../components/SportsFilter';
import type { Athlete } from '../engine/athlete';
import { STATS } from '../engine/constants';
import { isLastPlaceReserved } from '../engine/dilemmas';
import type { Game } from '../engine/game';
import { getPotentialText, getTraitDescription } from '../engine/labels';
import {
  AthletesOrder, filterAthletes, getSportsOfAthletes, sortAthletes,
} from '../engine/sorting';
import { getWaitingCharacterName } from '../engine/tasks';
import type { StatId } from '../engine/types';
import { TEXT } from '../i18n/text';
import { openMessage, openQuestion } from '../popups';
import { FONT_SIZES, SIZES, useUnit } from '../theme';
import { launchImmediateDialog } from './immediateDialogs';
import { TEAM_TABS } from './TeamScreen';

/** The filters must not disappear as soon as the user recruits a few athletes. */
const MIN_RECRUITS_TO_SORT = 2;
/** Widths of the buttons compared to the card. */
const REFUSE_WIDTH = 0.28;
const RECRUIT_WIDTH = 0.58;

function recruitAthlete(game: Game, athlete: Athlete): void {
  game.recruitAthlete(athlete);
  SESSION.save();
  launchImmediateDialog(game);
}

function askRecruitAthlete(game: Game, athlete: Athlete): void {
  const { last_place: lastPlace, recruit_athlete: recruit } = TEXT.data.popup;
  // Another athlete may join the team after this decision
  if (isLastPlaceReserved(game)) {
    openMessage({
      title: lastPlace.title,
      text: lastPlace.text.replace('@', getWaitingCharacterName(game)),
      onClose: () => ROUTER.navigate('game'),
    });
    return;
  }
  openQuestion({
    title: recruit.title,
    text: recruit.text.replace('[NAME]', athlete.fullName)
      .replace('[PRICE]', TEXT.formatNumber(athlete.recruitPrice))
      .replace('[SALARY]', TEXT.formatNumber(athlete.salary)),
    onConfirm: () => recruitAthlete(game, athlete),
  });
}

/* Cards */

type CardProps = { athlete: Athlete; width: number; onFold: () => void; guidePrefix?: string; statId?: StatId };

function ReducedCard({ athlete, width, onFold, guidePrefix, statId }: CardProps) {
  const game = useGame();
  const { traits, recruit } = TEXT.data;
  // Only displayed for the athletes who begin to decline
  const potential = athlete.getPhysicalPotential() === 1
    ? '' : getPotentialText(game, athlete, 'short');
  const information = [
    [getAgeText(athlete), traits[athlete.trait]?.name, potential]
      .filter(text => text).join('  -  '),
    recruit.salary.replace('[SALARY]', TEXT.formatNumber(athlete.salary)),
    TEXT.replaceNumber(recruit.time_left, athlete.timeForRecruit),
  ].join('\n');
  return (
    <AthleteSummary
      athlete={athlete} width={width} information={information} price={athlete.recruitPrice}
      onFold={onFold} guidePrefix={guidePrefix} statId={statId}
      guideId={guidePrefix && `${guidePrefix}_card`}
    />
  );
}

function CompleteCard({ athlete, width, onFold, guidePrefix }: CardProps) {
  const unit = useUnit();
  const game = useGame();
  const { traits, general, recruit } = TEXT.data;
  const mainSport = athlete.getMainSport(game.unlockedSports);
  const trait = getTraitDescription(game, athlete.trait);
  const padding = 0.05 * width;
  const portraitSize = SIZES.portrait * unit;
  const informationWidth = width - portraitSize - 3 * padding;
  const rowHeight = portraitSize / 3 - 6 * unit;
  return (
    <Card
      width={width} title={athlete.fullName} onFold={onFold}
      guideId={guidePrefix && `${guidePrefix}_card`}>
      <View style={{ paddingHorizontal: padding, paddingVertical: SIZES.margin * unit, gap: SIZES.margin * unit }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: padding }}>
          <AthletePortrait athlete={athlete} size={portraitSize} hasBadge />
          <View style={{ gap: 9 * unit }}>
            <Money
              amount={athlete.salary} mode="salary" width={informationWidth} height={rowHeight} />
            <Pill text={getAgeText(athlete)} width={informationWidth} height={rowHeight} />
            {game.unlockedModes.includes('reputation') && (
              <Pill
                text={general.reputation.replace('@', TEXT.formatFollowers(athlete.reputation))}
                width={informationWidth} height={rowHeight}
              />
            )}
          </View>
        </View>
        <SkillsList
          skills={athlete.getSkills(mainSport)} mainSport={mainSport} width={0.9 * width} />
        <Label size={FONT_SIZES.small}>
          {(traits[athlete.trait]?.name ?? '') + (trait === '' ? '' : TEXT.colon + trait) + '\n' +
            TEXT.replaceNumber(recruit.time_left, athlete.timeForRecruit)}
        </Label>
        <View style={{ flexDirection: 'row', justifyContent: 'center', gap: SIZES.margin * unit }}>
          {/* An empty team needs one of these athletes */}
          {game.team.length > 0 && (
            <Button
              label={recruit.refuse} color="red" width={REFUSE_WIDTH * width}
              height={SIZES.button * unit}
              onPress={() => {
                game.refuseAthlete(athlete);
                SESSION.save();
              }}
            />
          )}
          <Button
            label={`${general.recruit}${TEXT.addCurrency(TEXT.formatNumber(athlete.recruitPrice))}`}
            width={RECRUIT_WIDTH * width} height={SIZES.button * unit}
            isDisabled={!game.canRecruitAthlete(athlete)}
            onPress={() => askRecruitAthlete(game, athlete)}
          />
        </View>
      </View>
    </Card>
  );
}

/* Screen */

export function RecruitScreen({ sportId: shortcutSport }: ScreensParams['recruit']) {
  const unit = useUnit();
  const game = useGame();
  const texts = TEXT.data.recruit;
  const candidates = game.recrutableAthletes;
  const [order, setOrder] = useRememberedState<AthletesOrder>('recruit_order', 'level');
  const options = Object.entries({ ...texts.sort, ...TEXT.data.stats })
    .map(([id, name]) => ({ id: id as AthletesOrder, name }));
  // The skill used to sort the athletes is displayed on their cards
  const statId = STATS.find(id => id === order);
  const [rememberedSport, setRememberedSport] = useRememberedState('recruit_sport', '');
  const chosenSport = shortcutSport ?? rememberedSport;
  const setSport = (id: string) => shortcutSport === undefined
    ? setRememberedSport(id) : ROUTER.updateParams({ sportId: id });
  const [isUnfolded, toggle] = useToggledIds('recruit_unfolded');
  const sports = getSportsOfAthletes(candidates);
  const canSort = candidates.length >= MIN_RECRUITS_TO_SORT;
  const sportId = canSort && sports.includes(chosenSport) ? chosenSport : '';
  const athletes = sortAthletes(
    filterAthletes(candidates, sportId), order, game.unlockedSports, sportId);
  return (
    <Screen
      titleIcon="recruit" money={game.money} navigationId="team" tabs={TEAM_TABS}
      onBack={() => ROUTER.navigate('game')}>
      {({ width, height }) => {
        const listWidth = width - LIST_MARGINS * unit;
        return (
          <Card
            width={width} style={{ height }}
            title={`${game.team.length} / ${game.maxAthletes}${texts.athletes}`}>
            {canSort && (
              <>
                <View style={{ alignItems: 'center', marginTop: 5 * unit }}>
                  <SortControl
                    options={options} selectedId={order} onSelect={setOrder}
                    width={width - 20 * unit}
                  />
                </View>
                <SportsFilter sports={sports} selectedId={sportId} onSelect={setSport} />
              </>
            )}
            <ScrollArea
              isMain isLong resetKey={`${order}${sportId}`}
              style={{ marginTop: 13 * unit }}>
              {candidates.length === 0 && <Label>{texts.no_athlete}</Label>}
              <ProgressiveList isCached items={athletes} getKey={athlete => athlete.id}>
                {(athlete, index) => {
                  const AthleteCard = isUnfolded(athlete.id) ? CompleteCard : ReducedCard;
                  return (
                    <AthleteCard
                      athlete={athlete} width={listWidth} onFold={() => toggle(athlete.id)}
                      guidePrefix={index === 0 ? 'recruit' : undefined} statId={statId}
                    />
                  );
                }}
              </ProgressiveList>
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
