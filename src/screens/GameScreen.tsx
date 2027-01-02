/** Main screen of a game: situation of the team, and things to do. */
import React, { useLayoutEffect, useState } from 'react';
import { View } from 'react-native';

import { ROUTER, ScreenId, ScreensParams } from '../app/router';
import { SESSION, useGame } from '../app/session';
import { getGameMusic, MUSIC } from '../audio/music';
import { CharacterPortrait, Flag } from '../components/AthletePortrait';
import { FIGHT_BACKGROUND } from '../components/Background';
import { Button } from '../components/Button';
import { Card, StackCard } from '../components/Card';
import { Icon } from '../components/Icon';
import { Label } from '../components/Label';
import { Medal, MEDALS_TYPES } from '../components/Medal';
import { GoalRow } from '../components/Progress';
import { Row } from '../components/Row';
import { Screen } from '../components/Screen';
import { ScrollArea } from '../components/ScrollArea';
import { TASK_ICON_SIZE, TASK_PORTRAIT_SIZE, TaskCard } from '../components/TaskCard';
import { SPONSORS } from '../engine/data';
import { getDilemmaAthleteName, getDilemmaDialog } from '../engine/dilemmas';
import { getEvent } from '../engine/events';
import { isFightFinished } from '../engine/fight';
import type { Game } from '../engine/game';
import { addFirstAthlete } from '../engine/generation';
import {
  checkGoals, getGoalProgress, getGoalProgressText, getGoalText, getTimeLeftText,
} from '../engine/goals';
import { isSeasonOpen } from '../engine/season';
import {
  getTasks, getWaitingCharacter, getWaitingCharacterName, isCharacterKnown,
  isTeamAtFight, mustChooseSport, mustRecruit, Task, TaskId,
} from '../engine/tasks';
import type { Contract, Goal } from '../engine/types';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES, SIZES, useLayout, useUnit } from '../theme';
import { displayPendingPopups } from './pendingPopups';

/** Heights compared to the one of the screen. */
const SITUATION_HEIGHT = 0.12;
const BUTTON_HEIGHT = 0.07;

const TASKS_ICONS: Record<Exclude<TaskId, 'dilemma'>, string> = {
  money: 'money', tired: 'calendar', hurt: 'hurt', recruit: 'recruit', offers: 'objectives',
  research: 'sports_menu', rooms: 'sports_complex',
  rewards: 'objectives',
};

/* Next step */

function launchDialog(game: Game): void {
  const [dialogId] = game.notificationsList;
  if ('first_athlete' in (getEvent(dialogId).effects ?? {}) && game.team.length === 0) {
    addFirstAthlete(game, game.firstSport);
  }
  // The first athlete may have just been created
  const athleteName = game.notificationsData[dialogId]?.name_athlete ||
    (game.team[0]?.fullName ?? '');
  ROUTER.navigate('dialog', { dialogId, athleteName, nextScreen: 'game' });
}

function launchDilemma(game: Game): void {
  ROUTER.navigate('dialog', {
    dialogId: getDilemmaDialog(game.dilemma!.id), athleteName: getDilemmaAthleteName(game),
    isDilemma: true, nextScreen: 'game',
  });
}

/** Action of the main button. */
function getNextStep(game: Game): { label: string; launch: () => void } {
  const texts = TEXT.data.game;
  const goTo = (screen: ScreenId) => () => ROUTER.navigate(screen);
  if (game.notificationsList.length > 0) {
    return {
      label: texts.talk_to.replace('@', getWaitingCharacterName(game)),
      launch: () => launchDialog(game),
    };
  }
  if (game.dilemma !== null) {
    return { label: texts.solve_dilemma, launch: () => launchDilemma(game) };
  }
  if (mustChooseSport(game)) {
    return { label: texts.choose_sport, launch: goTo('sports_menu') };
  }
  if (mustRecruit(game)) {
    return { label: texts.recruit, launch: goTo('recruit') };
  }
  if (isSeasonOpen(game)) {
    return { label: texts.season_inscriptions, launch: goTo('season_inscriptions') };
  }
  if (game.getMainAction() === 'plan') {
    return { label: texts.plan, launch: goTo('planification') };
  }
  // The application may have been closed during the FIGHT
  if (isFightFinished(game)) {
    return { label: texts.see_results_summer, launch: goTo('competition_results') };
  }
  if (game.isFightStarted) {
    return { label: texts.resume_fight, launch: goTo('competition_event') };
  }
  return { label: texts.begin_competition_summer, launch: goTo('competition_inscriptions') };
}

/* Situation of the team */

function getCalendarText(game: Game): string {
  const texts = TEXT.data.game;
  const fight = game.getTrimestersBeforeFight();
  const fightText = [texts.fight_now, texts.fight_next_trimester][fight] ??
    texts.fight_in.replace('@', String(fight));
  // The competitions, if they come before the FIGHT
  const season = game.getTrimestersBeforeCompetitions();
  if (!game.areCompetitionsUnlocked() || season >= fight) {
    return fightText;
  }
  const seasonText = [texts.season_now, texts.season_next_trimester][season] ??
    texts.season_in.replace('@', String(season));
  return `${fightText}\n${seasonText}`;
}

function Situation({ width, height }: { width: number; height: number }) {
  const unit = useUnit();
  const game = useGame();
  return (
    <Card width={width} style={{ height }}>
      <View style={{ flex: 1, justifyContent: 'space-evenly', paddingHorizontal: 9 * unit }}>
        <Row gap={10}>
          <Flag country="our_country" height={0.36 * height} />
          <Label font="title" size={FONT_SIZES.subtitle} style={{ flex: 1 }}>
            {TEXT.data.countries.our_country}
          </Label>
          {game.medals.length > 0 && MEDALS_TYPES.map(type => (
            <Row key={type} gap={5}>
              <Medal type={type} size={0.31 * height} />
              <Label font="title">
                {game.medals.filter(medal => medal.type_medal === type).length}
              </Label>
            </Row>
          ))}
        </Row>
        <Label color={COLORS.gold} lines={2}>{getCalendarText(game)}</Label>
      </View>
    </Card>
  );
}

/* Things to do */

function GameTask({ task }: { task: Task }) {
  const unit = useUnit();
  const game = useGame();
  const texts = TEXT.data.game;
  if (task.id === 'dilemma') {
    return (
      <TaskCard
        image={(
          <CharacterPortrait characterId={task.character!} size={TASK_PORTRAIT_SIZE * unit} />
        )}
        title={texts.todo_dilemma.replace('@', String(task.number))}
        subtitle={texts.solve_dilemma} accentColor={COLORS.red}
        onPress={() => launchDilemma(game)}
      />
    );
  }
  const write = (text: string) => TEXT.replaceNumber(text, Number(task.number));
  return (
    <TaskCard
      image={<Icon name={TASKS_ICONS[task.id]} size={TASK_ICON_SIZE * unit} />}
      title={write(texts[`todo_${task.id}`])} subtitle={write(texts[`todo_${task.id}_help`])}
      accentColor={task.id === 'rewards' ? COLORS.gold
        : task.isUrgent ? COLORS.red : COLORS.lightBlue}
      onPress={() => task.id === 'hurt'
        ? ROUTER.navigate('team', { filters: { sportId: '', group: 'hurt' } })
        : ROUTER.navigate(task.screen as ScreenId)}
    />
  );
}

type GoalsCardProps = { title: string; screen: ScreenId; goals: (Goal | Contract)[] };

/** Progress of the missions or of the contracts. */
function GoalsCard({ title, screen, goals }: GoalsCardProps) {
  const unit = useUnit();
  const game = useGame();
  return (
    <StackCard onPress={() => ROUTER.navigate(screen)} label={title}>
      <Row>
        <Label font="title" size={FONT_SIZES.subtitle} style={{ flex: 1 }}>{title}</Label>
        <Icon name="right_arrow" size={14 * unit} />
      </Row>
      {goals.map((goal, index) => (
        <View key={index} style={{ gap: 8 * unit }}>
          {'sponsor' in goal && (
            <Label size={FONT_SIZES.small} color={COLORS.grayText}>
              {`${SPONSORS[goal.sponsor].name}  -  ${getTimeLeftText(game, goal)}`}
            </Label>
          )}
          <GoalRow
            text={getGoalText(goal)} progressText={getGoalProgressText(game, goal)}
            ratio={getGoalProgress(game, goal) / goal.target}
          />
        </View>
      ))}
    </StackCard>
  );
}

/* Screen */

function getBackground(game: Game): string | undefined {
  // Olympe's office at the beginning of the story
  if (game.year === 3 && game.trimester === 1 && game.notificationsList.length === 2) {
    return 'office';
  }
  return isTeamAtFight(game) ? FIGHT_BACKGROUND : undefined;
}

const getYearTitle = (game: Game) => {
  const { year, trimester } = TEXT.data.general;
  return `${year} ${game.year}\n${trimester} ${game.trimester}`;
};

export function GameScreen({ dilemmaEffects }: ScreensParams['game']) {
  const { width: windowWidth, height: windowHeight, unit } = useLayout();
  const game = useGame();
  // Some goals can be reached during the trimester
  useState(() => checkGoals(game));
  // Before the screen is displayed, so that it is not visible just before the first competition
  useLayoutEffect(() => {
    MUSIC.play(getGameMusic(game.sportsComplex.level));
    // The consequences must not be displayed again when the user comes back
    ROUTER.updateParams({});
    displayPendingPopups(game, dilemmaEffects);
    // Only when the screen is opened
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const { objectives } = TEXT.data;
  const [character, numberDialogs] = [getWaitingCharacter(game), game.notificationsList.length];
  const { label, launch } = getNextStep(game);
  const sideMargin = 0.03 * windowWidth;
  return (
    <Screen
      title={getYearTitle(game)} money={game.money} navigationId="game"
      background={getBackground(game)}
      onBack={() => {
        game.setLastTimePlayed();
        SESSION.save();
        ROUTER.navigate('save');
      }}>
      {({ width }) => (
        <>
          <Situation width={width} height={SITUATION_HEIGHT * windowHeight} />
          {/* As wide as the screen, so that the bar is in the margin and not on the cards */}
          <ScrollArea
            isMain gap={8} barMargin={3} padding={{ top: 5, bottom: 2, left: sideMargin / unit, right: sideMargin / unit }}
            style={{
              marginHorizontal: -sideMargin, marginTop: 0.008 * windowHeight,
              // The cards must not be cut just above the button
              marginBottom: SIZES.margin * unit,
            }}>
            {numberDialogs > 0 && character !== null && (
              <TaskCard
                image={(
                  <CharacterPortrait
                    characterId={character} size={TASK_PORTRAIT_SIZE * unit}
                    isHidden={!isCharacterKnown(game, character)}
                  />
                )}
                title={getWaitingCharacterName(game)} accentColor={COLORS.gold}
                subtitle={numberDialogs === 1 ? TEXT.data.game.talk_subtitle
                  : TEXT.data.game.talk_number.replace('@', String(numberDialogs))}
                onPress={() => launchDialog(game)}
              />
            )}
            {getTasks(game).map(task => <GameTask key={task.id} task={task} />)}
            {game.objectives.length > 0 && (
              <GoalsCard title={objectives.missions} screen="objectives" goals={game.objectives} />
            )}
            {game.contracts.length > 0 && (
              <GoalsCard title={objectives.sponsors} screen="sponsors" goals={game.contracts} />
            )}
          </ScrollArea>
          <Button
            label={label} color="gold" size={FONT_SIZES.bigButton} width={width}
            height={BUTTON_HEIGHT * windowHeight} guideId="main_button" onPress={launch}
          />
        </>
      )}
    </Screen>
  );
}
