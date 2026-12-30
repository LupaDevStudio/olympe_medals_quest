/**
 * Bars of the competitors going up until their final position, then medals and result.
 *
 * The bars are moved by the phone itself, without any update of React, which would be too slow for
 * each image. React only updates the points several times per second, and the main steps.
 */
import React, { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Animated, Easing, Pressable, View } from 'react-native';

import type { Overlay } from '../app/overlays';
import { Background, getArena } from '../components/Background';
import { AthletePortrait, Flag } from '../components/AthletePortrait';
import { Button } from '../components/Button';
import { FittedLabel, Label } from '../components/Label';
import { Medal, MEDALS_TYPES } from '../components/Medal';
import { playEffect } from '../audio/effects';
import type { Competitor } from '../engine/competitions';
import { count } from '../engine/math';
import { TEXT } from '../i18n/text';
import { Pictogram } from '../pictograms/Pictogram';
import { PORTRAITS } from '../portraits/images';
import { COLORS, FONT_SIZES, RADIUS, SIZES, useLayout } from '../theme';

/* Durations in seconds */
const INTRODUCTION_DURATION = 0.7;
const START_DURATION = 0.9;
const CLIMB_DURATION = 5;
/** Moments of the bronze, silver and gold medals, then of the result, after the climb. */
const MEDALS_TIMES = [0.7, 1.4, 2.4];
const RESULT_TIME = 3.2;
const MOVE_DURATION = START_DURATION + CLIMB_DURATION;
const CLIMB_END = INTRODUCTION_DURATION + MOVE_DURATION;
const ANIMATION_DURATION = CLIMB_END + RESULT_TIME;
/** Fall of a medal, in milliseconds. */
const MEDAL_DURATION = 650;
/** The rebounds are already at the end: `Easing.out` would put them at the beginning. */
export const MEDAL_EASING = Easing.bounce;
/** Number of parts of the move of a bar, each one having a constant speed. */
const NUMBER_PARTS = 90;
/** Time between two updates of the points, in milliseconds. */
const UPDATE_DURATION = 60;

/* Heights compared to the highest bar */
const MIN_HEIGHT = 0.35;
/** Height reached by all the bars before they begin to slow down. */
const START_HEIGHT = 0.28;
/** The bars do not climb exactly at the same speed. */
const AMPLITUDE_WAVES = 0.035;

/* Sizes of the elements of a column, in units */
const FLAG_HEIGHT = 17;
const NAME_HEIGHT = 34;
const POINTS_HEIGHT = 22;
const MEDAL_HEIGHT = 40;

/** Height of the bars after the introduction, `time` being in seconds. */
function getClimbHeight(time: number): number {
  if (time <= START_DURATION) {
    return START_HEIGHT * time / START_DURATION;
  }
  const ratio = Math.min((time - START_DURATION) / CLIMB_DURATION, 1);
  return START_HEIGHT + (1 - START_HEIGHT) * (1 - (1 - ratio) ** 1.7);
}

type Limits = { minimum: number; maximum: number };

function getFinalHeight(points: number, { minimum, maximum }: Limits): number {
  return maximum === minimum ? 1
    : MIN_HEIGHT + (1 - MIN_HEIGHT) * (points - minimum) / (maximum - minimum);
}

/** Successive heights of a bar at regular intervals, until its final one. */
export function getTrajectory(finalHeight: number, index: number): number[] {
  const heights = [0];
  for (let part = 1; part < NUMBER_PARTS; part++) {
    const time = MOVE_DURATION * part / NUMBER_PARTS;
    const base = getClimbHeight(time);
    const wave = AMPLITUDE_WAVES * base * Math.sin(2.3 * time + 2.4 * index);
    heights.push(Math.min(Math.max(base + wave, heights[part - 1]), finalHeight));
  }
  return [...heights, finalHeight];
}

/** Height of a bar when a part of the move, between 0 and 1, has been done. */
export function getHeight(trajectory: number[], progress: number): number {
  const position = Math.min(Math.max(progress, 0), 1) * NUMBER_PARTS;
  const part = Math.min(Math.floor(position), NUMBER_PARTS - 1);
  return trajectory[part] + (position - part) * (trajectory[part + 1] - trajectory[part]);
}

/** Points displayed above a bar during its climb. */
function getPoints(height: number, { minimum, maximum }: Limits): number {
  return Math.floor(height <= MIN_HEIGHT
    ? minimum * height / MIN_HEIGHT
    : minimum + (maximum - minimum) * (height - MIN_HEIGHT) / (1 - MIN_HEIGHT));
}

/** Part of the move already done, given regularly to the points of all the columns. */
class Clock {
  progress = 0;
  private listeners = new Set<() => void>();

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  }

  update(progress: number): void {
    this.progress = progress;
    this.listeners.forEach(listener => listener());
  }
}

/* Column of a competitor */

type Bar = {
  competitor: Competitor;
  isOurs: boolean;
  finalHeight: number;
  trajectory: number[];
  /** Part of the move after which the bar does not go up anymore. */
  end: number;
};

type PointsProps = { bar: Bar; limits: Limits; clock: Clock; isStopped: boolean; color: string };

function Points({ bar, limits, clock, isStopped, color }: PointsProps) {
  const { unit } = useLayout();
  const [points, setPoints] = useState(0);
  useEffect(() => isStopped ? undefined : clock.subscribe(
    () => setPoints(getPoints(getHeight(bar.trajectory, clock.progress), limits))),
  [bar, limits, clock, isStopped]);
  return (
    <Label
      font="title" size={15} color={color} lines={1} align="center"
      style={{ height: POINTS_HEIGHT * unit, width: '100%' }}>
      {isStopped ? bar.competitor.points : points}
    </Label>
  );
}

type ColumnProps = {
  bar: Bar;
  limits: Limits;
  clock: Clock;
  /** Same progress as the one of the clock, but known by the phone at each image. */
  progress: Animated.Value;
  hasFlag: boolean;
  isStopped: boolean;
  hasMedal: boolean;
  isFinished: boolean;
  /** Without any animation, once everything is displayed. */
  isImmediate: boolean;
  width: number;
  height: number;
};

const Column = memo(({
  bar, limits, clock, progress, hasFlag, isStopped, hasMedal, isFinished, isImmediate, width,
  height,
}: ColumnProps) => {
  const { unit } = useLayout();
  const { competitor: { athlete, position }, isOurs, finalHeight, trajectory } = bar;
  const [flash] = useState(() => new Animated.Value(0));
  const [medal] = useState(() => new Animated.Value(0));
  useEffect(() => {
    if (isStopped && !isImmediate) {
      flash.setValue(0.8);
      Animated.timing(flash, { toValue: 0, duration: 500, useNativeDriver: true }).start();
    }
  }, [isStopped, isImmediate, flash]);
  useEffect(() => {
    if (hasMedal) {
      Animated.timing(medal, {
        toValue: 1, duration: isImmediate ? 0 : MEDAL_DURATION, easing: MEDAL_EASING,
        useNativeDriver: true,
      }).start();
    }
  }, [hasMedal, isImmediate, medal]);

  const color = isOurs ? COLORS.gold : COLORS.lightBlue;
  const textColor = isOurs ? COLORS.gold : COLORS.white;
  const portraitSize = Math.min(0.86 * width, 90 * unit);
  const bottomHeight = portraitSize + (NAME_HEIGHT + FLAG_HEIGHT + 14) * unit;
  const maxBarHeight = height - bottomHeight - (POINTS_HEIGHT + MEDAL_HEIGHT + 6) * unit;
  const barHeight = finalHeight * maxBarHeight;
  const radius = RADIUS.small * unit;
  const hasPodium = position <= MEDALS_TYPES.length;
  // The bar has its final size from the beginning, and it goes out of the bottom of the column
  const translateY = useMemo(() => progress.interpolate({
    inputRange: trajectory.map((_, part) => part / NUMBER_PARTS),
    outputRange: trajectory.map(value => (finalHeight - value) * maxBarHeight),
    extrapolate: 'clamp',
  }), [progress, trajectory, finalHeight, maxBarHeight]);
  return (
    <View
      collapsable={false}
      style={{ width, alignItems: 'center', opacity: isFinished && !hasPodium && !isOurs ? 0.45 : 1 }}>
      <View style={{ flex: 1, width, alignItems: 'center', justifyContent: 'flex-end' }}>
        <View
          style={{
            height: maxBarHeight, width: 0.6 * width, borderRadius: radius, overflow: 'hidden',
            backgroundColor: COLORS.cardInCard,
          }}>
          <Animated.View
            style={{
              position: 'absolute', bottom: 0, width: '100%', height: barHeight,
              borderTopLeftRadius: radius, borderTopRightRadius: radius, backgroundColor: color,
              overflow: 'hidden', transform: [{ translateY }],
            }}>
            <View style={{ width: '34%', height: '100%', backgroundColor: COLORS.track }} />
            <Animated.View
              style={{
                position: 'absolute', width: '100%', height: '100%', opacity: flash,
                backgroundColor: COLORS.white,
              }}
            />
          </Animated.View>
        </View>
        <Animated.View
          style={{
            position: 'absolute', bottom: barHeight, width, alignItems: 'center',
            transform: [{ translateY }],
          }}>
          {hasPodium ? (
            <Animated.View
              style={{
                opacity: medal.interpolate({ inputRange: [0, 0.3], outputRange: [0, 1], extrapolate: 'clamp' }),
                transform: [{
                  translateY: medal.interpolate({
                    inputRange: [0, 1], outputRange: [-2.5 * MEDAL_HEIGHT * unit, 0],
                  }),
                }],
              }}>
              <Medal type={MEDALS_TYPES[position - 1]} size={MEDAL_HEIGHT * unit} />
            </Animated.View>
          ) : isFinished && isOurs && (
            <Label font="title" size={22} color={COLORS.gold}>{TEXT.getPosition(position)}</Label>
          )}
          <Points
            bar={bar} limits={limits} clock={clock} isStopped={isStopped} color={textColor}
          />
        </Animated.View>
      </View>
      <View style={{ height: bottomHeight, alignItems: 'center', paddingTop: 8 * unit }}>
        <View style={{ borderRadius: RADIUS.portrait * unit, borderWidth: 1.5 * unit, borderColor: color }}>
          <AthletePortrait athlete={athlete} size={portraitSize - 3 * unit} />
        </View>
        <View style={{ height: NAME_HEIGHT * unit, justifyContent: 'center' }}>
          <FittedLabel
            size={FONT_SIZES.small} color={textColor} align="center" width={0.96 * width}
            height={NAME_HEIGHT * unit}>
            {athlete.fullName}
          </FittedLabel>
        </View>
        {hasFlag && <Flag country={athlete.nationality} height={0.85 * FLAG_HEIGHT * unit} />}
      </View>
    </View>
  );
});

/* Animation */

/** Main steps of the animation: React only updates the columns when one of them changes. */
type Steps = { numberStopped: number; numberMedals: number; isFinished: boolean };

function getSteps(bars: Bar[], time: number): Steps {
  const progress = (time - INTRODUCTION_DURATION) / MOVE_DURATION;
  return {
    numberStopped: count(bars, ({ end }) => progress >= end),
    numberMedals: count(MEDALS_TIMES, moment => time >= CLIMB_END + moment),
    isFinished: time >= ANIMATION_DURATION,
  };
}

function createBars(competitors: Competitor[], athleteId: string, limits: Limits): Bar[] {
  return competitors.map((competitor, index) => {
    const finalHeight = getFinalHeight(competitor.points, limits);
    const trajectory = getTrajectory(finalHeight, index);
    return {
      competitor, finalHeight, trajectory, isOurs: competitor.athlete.id === athleteId,
      end: trajectory.indexOf(finalHeight) / NUMBER_PARTS,
    };
  });
}

type Props = {
  overlay: Overlay;
  title: string;
  subtitle: string;
  sportId: string;
  competitors: Competitor[];
  /** Id of the athlete of the user. */
  athleteId: string;
  hasFlags: boolean;
  resultText: string;
  isPodium: boolean;
  /** Whether other competitions are waiting. */
  canSkip: boolean;
  onFinish: (isSkipped: boolean) => void;
};

export function CompetitionAnimation({
  overlay, title, subtitle, sportId, competitors, athleteId, hasFlags, resultText, isPodium, canSkip,
  onFinish,
}: Props) {
  const { width, height, unit, insets } = useLayout();
  // The competitors do not change during the animation
  const [{ limits, bars, clock, progress }] = useState(() => {
    const points = competitors.map(competitor => competitor.points);
    const newLimits = { minimum: Math.min(...points), maximum: Math.max(...points) };
    return {
      limits: newLimits, bars: createBars(competitors, athleteId, newLimits), clock: new Clock(),
      progress: new Animated.Value(0),
    };
  });
  const [steps, setSteps] = useState(() => getSteps(bars, 0));
  const [isImmediate, setImmediate] = useState(false);
  const previousSteps = useRef(steps);

  const isFinished = isImmediate || steps.isFinished;
  useEffect(() => {
    if (isFinished) {
      progress.stopAnimation();
      progress.setValue(1);
      PORTRAITS.pause(0);
      playEffect(isPodium ? 'victory' : 'defeat');
      return undefined;
    }
    PORTRAITS.pause(1000 * ANIMATION_DURATION);
    Animated.timing(progress, {
      toValue: 1, delay: 1000 * INTRODUCTION_DURATION, duration: 1000 * MOVE_DURATION,
      easing: Easing.linear, useNativeDriver: true,
    }).start();
    const start = Date.now();
    const timer = setInterval(() => {
      const time = (Date.now() - start) / 1000;
      clock.update((time - INTRODUCTION_DURATION) / MOVE_DURATION);
      const newSteps = getSteps(bars, time);
      setSteps(current => current.numberStopped === newSteps.numberStopped &&
        current.numberMedals === newSteps.numberMedals &&
        current.isFinished === newSteps.isFinished ? current : newSteps);
    }, UPDATE_DURATION);
    return () => {
      clearInterval(timer);
      PORTRAITS.pause(0);
    };
  }, [isFinished, isPodium, bars, clock, progress]);

  // Sounds of the bars which stop and of the medals
  const ends = bars.map(({ end }) => end).sort((first, second) => first - second);
  const lastEnd = steps.numberStopped === 0 ? -1 : ends[steps.numberStopped - 1];
  useEffect(() => {
    const { numberStopped, numberMedals } = previousSteps.current;
    previousSteps.current = steps;
    if (steps.numberStopped > numberStopped) {
      const isOurs = bars.some(bar => bar.isOurs && bar.end <= lastEnd &&
        (numberStopped === 0 || bar.end > ends[numberStopped - 1]));
      playEffect(isOurs ? 'score' : 'click');
    }
    if (steps.numberMedals > numberMedals) {
      playEffect(`medal_${MEDALS_TYPES[MEDALS_TYPES.length - steps.numberMedals]}`);
    }
    // Only when a step begins
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [steps]);

  const press = () => isFinished ? onFinish(false) : setImmediate(true);
  useEffect(() => { overlay.onBack = press; });

  const pictogramSize = 104 * unit;
  const top = 0.045 * height + pictogramSize + 62 * unit;
  const columnsHeight = 0.83 * height - top;
  const columnWidth = 0.94 * width / competitors.length;
  return (
    <Pressable
      accessibilityLabel={isFinished ? `${resultText}. ${TEXT.data.general.touch_to_continue}` : title}
      onPress={press}
      style={{ flex: 1, backgroundColor: COLORS.darkBlue, paddingTop: insets.top }}>
      <Background name={getArena(sportId)} opacity={0.22} />
      <View style={{ alignItems: 'center', marginTop: 0.045 * height, gap: 5 * unit }}>
        <Pictogram sportId={sportId} width={pictogramSize} />
        <Label font="title" size={21} color={COLORS.gold} align="center">
          {title}
        </Label>
        <Label size={FONT_SIZES.subtitle} align="center">{subtitle}</Label>
      </View>
      <View
        style={{
          position: 'absolute', top: insets.top + top, height: columnsHeight,
          left: insets.left + 0.03 * width, flexDirection: 'row',
        }}>
        {bars.map(bar => (
          <Column
            key={bar.competitor.athlete.id} bar={bar} limits={limits} clock={clock}
            progress={progress} hasFlag={hasFlags} isStopped={isImmediate || bar.end <= lastEnd}
            // The bronze medal comes first
            hasMedal={isImmediate ||
              bar.competitor.position > MEDALS_TYPES.length - steps.numberMedals}
            isFinished={isFinished} isImmediate={isImmediate} width={columnWidth}
            height={columnsHeight}
          />
        ))}
      </View>
      {isFinished && (
        <View
          style={{
            position: 'absolute', bottom: insets.bottom + 0.095 * height, alignSelf: 'center',
            left: insets.left + 0.05 * width, width: 0.9 * width, height: 48 * unit,
            borderRadius: RADIUS.card * unit, alignItems: 'center', justifyContent: 'center',
            backgroundColor: isPodium ? COLORS.gold : COLORS.pill,
          }}>
          <FittedLabel
            font="title" size={19} width={0.85 * width} height={48 * unit} align="center"
            color={isPodium ? COLORS.darkBlue : COLORS.white}>
            {resultText}
          </FittedLabel>
        </View>
      )}
      <View
        style={{
          position: 'absolute', bottom: insets.bottom + 0.025 * height, left: 0, right: 0,
          alignItems: 'center', height: SIZES.button * unit, justifyContent: 'center',
        }}>
        {canSkip ? (
          <Button
            label={TEXT.data.competitions.skip} size={FONT_SIZES.label} width={0.45 * width}
            height={SIZES.button * unit} onPress={() => onFinish(true)}
          />
        ) : isFinished && (
          <Label color={COLORS.grayText}>{TEXT.data.general.touch_to_continue}</Label>
        )}
      </View>
    </Pressable>
  );
}
