/** Popups and animations telling what happened during the last trimester. */
import React from 'react';

import { OVERLAYS } from '../app/overlays';
import { SESSION } from '../app/session';
import { CompetitionAnimation } from '../animations/CompetitionAnimation';
import { playReportEffect } from '../audio/effects';
import { getGameMusic, MUSIC } from '../audio/music';
import { ACTIVITIES, CompetitionActivity } from '../engine/activities';
import { getCompetitionRanking, getDisplayedRanking } from '../engine/competitions';
import { getEvent } from '../engine/events';
import type { Game } from '../engine/game';
import { EXPLANATIONS, POPUP_TUTORIALS } from '../engine/guides';
import { getActivityText, getReportText } from '../engine/labels';
import type { CompetitionResult } from '../engine/types';
import { TEXT } from '../i18n/text';
import { openMessage } from '../popups';

/** Some dialogs have to be read before the report of the trimester. */
export const isReportDelayed = (game: Game) =>
  game.notificationsList.some(dialogId => getEvent(dialogId).before_report);

/** Display the pending popups one after the other. */
export function displayPendingPopups(game: Game, dilemmaEffects = ''): void {
  const displayNext = () => displayPendingPopups(game);
  if (dilemmaEffects !== '') {
    openMessage({ title: TEXT.data.dilemmas.title, text: dilemmaEffects, onClose: displayNext });
    return;
  }

  // Some tutorials are already explained by a dialog
  const explained = Object.entries(EXPLANATIONS)
    .flatMap(([id, explanation]) => explanation.tutorials ?? [id]);
  game.pendingTutorials = game.pendingTutorials.filter(
    id => explained.includes(id) || POPUP_TUTORIALS.includes(id));
  const tutorialId = game.pendingTutorials.find(id => POPUP_TUTORIALS.includes(id));
  const isDelayed = isReportDelayed(game);

  if (game.competitionResults.length > 0 && !isDelayed) {
    displayCompetition(game, displayNext);
  } else if (game.trimesterReport.length > 0 && !isDelayed) {
    const text = getReportText(game);
    playReportEffect(game.trimesterReport);
    game.trimesterReport = [];
    openMessage({ title: TEXT.data.popup.report.title, text, onClose: displayNext });
    SESSION.save();
  } else if (tutorialId !== undefined) {
    game.pendingTutorials = game.pendingTutorials.filter(id => id !== tutorialId);
    openMessage({ ...TEXT.data.tutorial[tutorialId], onClose: displayNext });
    SESSION.save();
  }
}

/** Order of the competitions, from the least to the most important. */
const getCompetitionIndex = ({ activity_id: id }: CompetitionResult) =>
  Object.keys(ACTIVITIES).indexOf(id);

function displayCompetition(game: Game, displayNext: () => void): void {
  game.competitionResults.sort(
    (first, second) => getCompetitionIndex(first) - getCompetitionIndex(second));
  const result = game.competitionResults.shift()!;
  const ranking = getCompetitionRanking(game, result);
  if (ranking === null) {
    displayNext();
    return;
  }
  MUSIC.play('fight');
  const finish = (isSkipped: boolean) => {
    if (isSkipped) {
      game.competitionResults = [];
    }
    if (game.competitionResults.length === 0) {
      MUSIC.play(getGameMusic(game.sportsComplex.level));
    }
    SESSION.save();
    displayNext();
  };
  const { competitions } = TEXT.data;
  const position = TEXT.getPosition(result.position);
  const resultText = result.position === 1 ? competitions.victory
    : result.money > 0 ? competitions.podium : competitions.place;
  const activity = ACTIVITIES[result.activity_id] as CompetitionActivity;
  const [title, ...sport] = getActivityText(result.activity_id).split(' - ');
  OVERLAYS.open({
    isAnimation: true,
    // The menu must not be visible between two competitions
    isImmediate: true,
    render: overlay => (
      <CompetitionAnimation
        overlay={overlay}
        title={title} subtitle={sport.join(' - ')} sportId={activity.sportId}
        competitors={getDisplayedRanking(ranking, result.athlete_id)}
        athleteId={result.athlete_id}
        hasFlags={activity.type !== 'national'}
        resultText={resultText.replace('@', position)
          .replace('€', TEXT.formatNumber(result.money))}
        isPodium={result.money > 0} canSkip={game.competitionResults.length > 0}
        onFinish={isSkipped => overlay.close() && finish(isSkipped)}
      />
    ),
  });
}
