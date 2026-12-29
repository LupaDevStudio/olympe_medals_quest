/** Bars of the competitors going up until their final position, then medals and result. */
import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, Pressable, View } from 'react-native';

import type { Overlay } from '../app/overlays';
import { Background, getArena } from '../components/Background';
import { AthletePortrait, Flag } from '../components/AthletePortrait';
import { Button } from '../components/Button';
import { FittedLabel, Label } from '../components/Label';
import { Medal, MEDALS_TYPES } from '../components/Medal';
import { playEffect } from '../audio/effects';
import type { Competitor } from '../engine/competitions';
import { TEXT } from '../i18n/text';
import { Pictogram } from '../pictograms/Pictogram';
import { COLORS, FONT_SIZES, RADIUS, SIZES, useLayout } from '../theme';

/* Durations in seconds */
const INTRODUCTION_DURATION = 0.7;
const START_DURATION = 0.9;
const CLIMB_DURATION = 5;
/** Moments of the bronze, silver and gold medals, then of the result, after the climb. */
const MEDALS_TIMES = [0.7, 1.4, 2.4];
const RESULT_TIME = 3.2;
const CLIMB_END = INTRODUCTION_DURATION + START_DURATION + CLIMB_DURATION;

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
export function getClimbHeight(time: number): number {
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

/** Points displayed above a bar during its climb. */
function getPoints(height: number, { minimum, maximum }: Limits): number {
  return Math.floor(height <= MIN_HEIGHT
    ? minimum * height / MIN_HEIGHT
    : minimum + (maximum - minimum) * (height - MIN_HEIGHT) / (1 - MIN_HEIGHT));
}

/* Column of a competitor */

type ColumnProps = {
  competitor: Competitor;
  isOurs: boolean;
  hasFlag: boolean;
  /** Height of the bar compared to the highest one, and points above it. */
  ratio: number;
  points: number;
  isStopped: boolean;
  hasMedal: boolean;
  isFinished: boolean;
  /** Without any animation, once everything is displayed. */
  isImmediate: boolean;
  width: number;
  height: number;
};

function Column({
  competitor, isOurs, hasFlag, ratio, points, isStopped, hasMedal, isFinished, isImmediate, width,
  height,
}: ColumnProps) {
  const { unit } = useLayout();
  const { athlete, position } = competitor;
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
        toValue: 1, duration: isImmediate ? 0 : 450, easing: Easing.out(Easing.bounce),
        useNativeDriver: true,
      }).start();
    }
  }, [hasMedal, isImmediate, medal]);

  const color = isOurs ? COLORS.gold : COLORS.lightBlue;
  const textColor = isOurs ? COLORS.gold : COLORS.white;
  const portraitSize = Math.min(0.86 * width, 90 * unit);
  const bottomHeight = portraitSize + (NAME_HEIGHT + FLAG_HEIGHT + 14) * unit;
  const maxBarHeight = height - bottomHeight - (POINTS_HEIGHT + MEDAL_HEIGHT + 6) * unit;
  const barHeight = ratio * maxBarHeight;
  const radius = Math.min(RADIUS.small * unit, barHeight / 2);
  const barWidth = 0.6 * width;
  const hasPodium = position <= MEDALS_TYPES.length;
  return (
    <View
      style={{ width, alignItems: 'center', opacity: isFinished && !hasPodium && !isOurs ? 0.45 : 1 }}>
      <View style={{ flex: 1, justifyContent: 'flex-end', alignItems: 'center' }}>
        {/* Empty part of the bar */}
        <View
          style={{
            position: 'absolute', bottom: 0, height: maxBarHeight, width: barWidth,
            borderRadius: RADIUS.small * unit, backgroundColor: COLORS.cardInCard,
          }}
        />
        <View style={{ height: MEDAL_HEIGHT * unit, justifyContent: 'flex-end' }}>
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
        </View>
        <Label
          font="title" size={15} color={textColor} lines={1}
          style={{ height: POINTS_HEIGHT * unit }}>
          {points}
        </Label>
        <View
          style={{
            width: barWidth, height: barHeight, borderRadius: radius, backgroundColor: color,
            overflow: 'hidden',
          }}>
          <View style={{ width: '34%', height: '100%', backgroundColor: COLORS.track }} />
          <Animated.View
            style={{
              position: 'absolute', width: '100%', height: '100%', opacity: flash,
              backgroundColor: COLORS.white,
            }}
          />
        </View>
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
}

/* Animation */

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
  const [time, setTime] = useState(0);
  const [isImmediate, setImmediate] = useState(false);
  const heights = useRef(competitors.map(() => 0));
  const stoppedIds = useRef(new Set<string>());
  const numberMedals = useRef(0);

  const limits = {
    minimum: Math.min(...competitors.map(({ points }) => points)),
    maximum: Math.max(...competitors.map(({ points }) => points)),
  };
  const isFinished = isImmediate || time >= CLIMB_END + RESULT_TIME;
  useEffect(() => {
    if (isFinished) {
      playEffect(isPodium ? 'victory' : 'defeat');
      return undefined;
    }
    let lastTime = Date.now();
    let frame = requestAnimationFrame(function update() {
      const now = Date.now();
      // A slow frame must not hide a part of the animation
      const delay = Math.min((now - lastTime) / 1000, 0.1);
      lastTime = now;
      setTime(current => current + delay);
      frame = requestAnimationFrame(update);
    });
    return () => cancelAnimationFrame(frame);
  }, [isFinished, isPodium]);

  const climbTime = time - INTRODUCTION_DURATION;
  const columns = competitors.map((competitor, index) => {
    const finalHeight = getFinalHeight(competitor.points, limits);
    if (isImmediate || time >= CLIMB_END) {
      heights.current[index] = finalHeight;
    } else if (climbTime > 0) {
      const base = getClimbHeight(climbTime);
      const wave = AMPLITUDE_WAVES * base * Math.sin(2.3 * climbTime + 2.4 * index);
      heights.current[index] = Math.min(Math.max(base + wave, heights.current[index]), finalHeight);
    }
    const ratio = heights.current[index];
    const isStopped = ratio >= finalHeight;
    // The bronze medal comes first
    const medalTime = CLIMB_END + MEDALS_TIMES[MEDALS_TYPES.length - competitor.position];
    return {
      competitor, ratio, isStopped, isOurs: competitor.athlete.id === athleteId,
      points: isStopped ? competitor.points : getPoints(ratio, limits),
      hasMedal: isImmediate || time >= medalTime,
    };
  });

  // Sounds of the bars which stop and of the medals
  const medals = isImmediate ? 0 : MEDALS_TIMES.filter(moment => time >= CLIMB_END + moment).length;
  useEffect(() => {
    const stopped = columns.filter(({ isStopped }) => isStopped);
    const newStopped = stopped.filter(({ competitor }) => !stoppedIds.current.has(competitor.athlete.id));
    if (newStopped.length > 0 && !isImmediate) {
      playEffect(newStopped.some(({ isOurs }) => isOurs) ? 'score' : 'click');
    }
    newStopped.forEach(({ competitor }) => stoppedIds.current.add(competitor.athlete.id));
  });
  useEffect(() => {
    if (medals > numberMedals.current) {
      playEffect(`medal_${MEDALS_TYPES[MEDALS_TYPES.length - medals]}`);
    }
    numberMedals.current = medals;
  }, [medals]);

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
      <View style={{ alignItems: 'center', marginTop: 0.045 * height }}>
        <Pictogram sportId={sportId} width={pictogramSize} />
        <Label font="title" size={21} color={COLORS.gold} align="center" style={{ marginTop: 6 * unit }}>
          {title}
        </Label>
        <Label size={FONT_SIZES.subtitle} align="center">{subtitle}</Label>
      </View>
      <View
        style={{
          position: 'absolute', top: insets.top + top, height: columnsHeight,
          left: insets.left + 0.03 * width, flexDirection: 'row',
        }}>
        {columns.map(column => (
          <Column
            key={column.competitor.athlete.id} {...column} hasFlag={hasFlags}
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
