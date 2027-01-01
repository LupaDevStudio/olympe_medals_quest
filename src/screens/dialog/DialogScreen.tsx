/** Conversations with the characters. They continue when the user touches the screen. */
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Animated, Pressable, View } from 'react-native';

import { useScreenBack } from '../../app/back';
import { ROUTER, ScreensParams } from '../../app/router';
import { SESSION } from '../../app/session';
import {
  playDialogSound, playShake, stopDialogAmbience, stopDialogSounds, stopLineSound,
} from '../../audio/effects';
import { MUSIC } from '../../audio/music';
import { Background, getComplexBackground } from '../../components/Background';
import { IconButton } from '../../components/Button';
import type { Athlete } from '../../engine/athlete';
import { solveDilemma } from '../../engine/dilemmas';
import { getEvent } from '../../engine/events';
import { finishDialog } from '../../engine/phases';
import type { Skill } from '../../engine/types';
import { USER_DATA } from '../../engine/userData';
import { TEXT } from '../../i18n/text';
import { openAthlete, openPopup } from '../../popups';
import { COLORS, RATIOS, useLayout } from '../../theme';
import { CAMERA_SOUND, CameraFlashes } from './CameraFlashes';
import { DialogPanel } from './DialogPanel';
import { DilemmaPopup } from './DilemmaPopup';
import { getDialogFrames } from './frames';
import { getNewPlace } from './places';
import { usePlaceTransition } from './usePlaceTransition';
import { useShake } from './useShake';
import { useTalkingText } from './useTalkingText';

/** The instructions are only displayed during this dialog. */
const FIRST_DIALOG = 'introduction';

const closePreview = () => ROUTER.goBack();

type CurrentDialog = { id: string; onEnd: () => void };

export function DialogScreen({
  dialogId, athleteName = '', isDilemma = false, nextScreen, previewGame,
}: ScreensParams['dialog']) {
  const { height, width, insets } = useLayout();
  const game = previewGame ?? SESSION.game;
  // Nothing is saved while the dialogs are only being read
  const isPreview = previewGame !== undefined;
  useScreenBack(isPreview ? closePreview : undefined);

  const openProfile = useCallback((athlete: Athlete, onClose: () => void) => openAthlete({
    athlete, skills: athlete.getSkills(athlete.getMainSport(game.unlockedSports)), onClose,
  }), [game]);

  /** Dialog telling the consequences of the decision. */
  const validateDilemma = (index: number) => {
    const previousTeam = [...game.team];
    const { dialogId: id, effectsText } = solveDilemma(game, index);
    SESSION.save();
    const finish = () => ROUTER.navigate('game', { dilemmaEffects: effectsText });
    // Show the profile of the athlete who has just joined the team
    const newAthlete = game.team.find(athlete => !previousTeam.includes(athlete));
    const onEnd = newAthlete === undefined ? finish : () => openProfile(newAthlete, finish);
    changeLine(TEXT.dialogs[id][0].background, () => {
      setDialog({ id, onEnd });
      setIndex(0);
    });
  };
  const openDilemma = () => {
    const goBack = () => ROUTER.navigate('game');
    openPopup(overlay => (
      <DilemmaPopup overlay={overlay} game={game} onLater={goBack} onChoose={validateDilemma} />
    ), goBack);
  };
  const finish = () => {
    if (isPreview) {
      closePreview();
      return;
    }
    // The credits are displayed after the last dialog of the story
    const { ending } = getEvent(dialogId).effects ?? {};
    finishDialog(game, dialogId);
    SESSION.save();
    if (ending === undefined) {
      ROUTER.navigate(nextScreen, {});
    } else {
      ROUTER.navigate('credits', { mode: ending });
    }
  };

  const [dialog, setDialog] = useState<CurrentDialog>(
    () => ({ id: dialogId, onEnd: isDilemma ? openDilemma : finish }));
  const [index, setIndex] = useState(0);
  // The team can change at the end of the dialog
  const frames = useMemo(
    () => getDialogFrames(game, dialog.id, athleteName), [game, dialog.id, athleteName]);
  const frame = frames[Math.min(index, frames.length - 1)];
  const text = frame.text ?? '';
  const { letters, isFinished, displayAll } = useTalkingText(frame);
  const { shake, isShaking, style: shakeStyle } = useShake();
  // The dialogs already seen during another game can be skipped
  const [canSkip] = useState(() => isPreview || USER_DATA.seenDialogs.includes(dialogId));

  const transition = usePlaceTransition();
  /** Display another line, after a transition if it happens in another place. */
  const changeLine = (background: string, change: () => void) => {
    const place = getNewPlace(
      frames.slice(0, index + 1).map(previous => previous.background), background);
    if (place === undefined) {
      change();
    } else {
      stopDialogAmbience();
      transition.start(place, change);
    }
  };
  const goToNextFrame = () => {
    if (index + 1 < frames.length) {
      changeLine(frames[index + 1].background, () => setIndex(index + 1));
    } else {
      dialog.onEnd();
    }
  };
  const press = () => {
    if (isShaking.current || transition.finish()) {
      return;
    }
    stopLineSound();
    if (frame.mode === undefined && !isFinished) {
      displayAll();
    } else if (frame.mode !== 'card') {
      goToNextFrame();
    }
  };

  /** Progress of the first athlete: the new points are added to the previous ones. */
  const openProgress = () => {
    const athlete = game.getFirstAthlete()!;
    const gains = game.getFirstAthleteProgress();
    const skills = athlete.getSkills(athlete.getMainSport(game.unlockedSports))
      .map(([id, skill]): [string, Skill] =>
        [id, { ...skill, points: skill.points - (gains[id] ?? 0) }]);
    openAthlete({
      athlete, skills, gains, title: TEXT.data.general.trimester_progress, onClose: goToNextFrame,
    });
  };

  useEffect(() => {
    MUSIC.fadeForDialog();
    return () => {
      stopDialogSounds();
      MUSIC.restoreVolume();
    };
  }, []);
  useEffect(() => {
    if (frame.mode === 'card') {
      if (frame.card_type === 'progress') {
        openProgress();
      } else {
        openProfile(game.team[0], goToNextFrame);
      }
    }
    if (frame.shake !== undefined) {
      shake(frame.shake);
      playShake(frame.shake);
    }
    if (frame.sound !== undefined) {
      playDialogSound(frame.sound);
    }
    if (frame.music !== undefined) {
      MUSIC.play(frame.music);
    }
    if (frame.volume !== undefined) {
      MUSIC.fadeForDialog(frame.volume);
    }
    // Only when a new frame is displayed
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [frame]);

  const buttonSize = RATIOS.iconButton * height;
  return (
    <View style={{ flex: 1, backgroundColor: COLORS.darkBlue }}>
      <Animated.View style={[{ flex: 1 }, shakeStyle]}>
        <Pressable
          testID="dialog" onPress={press} android_disableSound style={{ flex: 1 }}
          accessibilityRole="button" accessibilityHint={TEXT.data.general.touch_to_continue}
          accessibilityLabel={TEXT.spellCurrency(text)}>
          <Background
            name={frame.background === 'sports_complex'
              ? getComplexBackground(game) : frame.background}
          />
          {/* They stop with their sound, when the next line begins */}
          {frame.sound === CAMERA_SOUND && <CameraFlashes key={index} />}
          {frame.mode === undefined && (
            <DialogPanel
              frame={frame} letters={letters} isFinished={isFinished}
              hint={dialogId === FIRST_DIALOG ? TEXT.data.general.touch_to_continue : ''}
            />
          )}
        </Pressable>
      </Animated.View>
      {transition.screen}
      {canSkip && (
        <IconButton
          icon="skip" label={TEXT.data.accessibility.skip} size={buttonSize}
          style={{
            position: 'absolute', right: insets.right + 0.05 * width,
            top: insets.top + RATIOS.margin * height,
          }}
          onPress={() => {
            transition.cancel();
            stopDialogSounds();
            displayAll();
            dialog.onEnd();
          }}
        />
      )}
    </View>
  );
}
