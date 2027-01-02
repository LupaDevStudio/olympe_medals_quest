/** Pages of a calendar turned between two trimesters. */
import React, { useEffect, useState } from 'react';
import { Animated, Easing, Pressable, View } from 'react-native';

import { playEffect } from '../audio/effects';
import { Label } from '../components/Label';
import { COLORS, RADIUS, useLayout, useUnit } from '../theme';

/* Durations in milliseconds */
const MONTH_DURATION = 600;
const PAGE_DURATION = 350;
const LAST_PAGE_DURATION = 450;
/** From January to December. */
const DAYS_PER_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

const WIDTH = 210;
const HEIGHT = 230;
const HEADER_HEIGHT = 62;
const PAPER_COLOR = 'rgb(250, 247, 240)';
const PAPER_EDGE_COLOR = 'rgb(204, 199, 186)';

type PageProps = { month: string; day: number; isTurned: boolean; zIndex: number };

function CalendarPage({ month, day, isTurned, zIndex }: PageProps) {
  const unit = useUnit();
  const [turn] = useState(() => new Animated.Value(0));
  useEffect(() => {
    if (isTurned) {
      Animated.timing(turn, {
        toValue: 1, duration: PAGE_DURATION, easing: Easing.in(Easing.quad),
        useNativeDriver: true,
      }).start();
    }
  }, [isTurned, turn]);
  const move = (outputRange: number[] | string[]) =>
    turn.interpolate({ inputRange: [0, 1], outputRange: outputRange as number[] });
  return (
    <Animated.View
      style={{
        position: 'absolute', width: WIDTH * unit, height: HEIGHT * unit, zIndex,
        borderRadius: RADIUS.card * unit, overflow: 'hidden', backgroundColor: PAPER_COLOR,
        borderBottomWidth: 3 * unit, borderBottomColor: PAPER_EDGE_COLOR,
        opacity: move([1, 0]),
        transform: [
          { translateX: move([0, 0.35 * WIDTH * unit]) },
          { translateY: move([0, -0.9 * HEIGHT * unit]) },
          { rotate: move(['0deg', '28deg']) as unknown as string }],
      }}>
      <View
        style={{
          height: HEADER_HEIGHT * unit, backgroundColor: COLORS.red, alignItems: 'center',
          justifyContent: 'center',
        }}>
        <Label font="title" size={26}>{month}</Label>
      </View>
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
        <Label font="title" size={96} color={COLORS.darkBlue}>{day}</Label>
      </View>
    </Animated.View>
  );
}

type Props = {
  title: string;
  /** Names of the months, the last one being the beginning of the next trimester. */
  months: string[];
  /** Index of the first month in the year. */
  firstMonth: number;
  onFinish: () => void;
};

export function CalendarAnimation({ title, months, firstMonth, onFinish }: Props) {
  const { unit } = useLayout();
  const [position, setPosition] = useState({ month: 0, day: 1 });
  useEffect(() => {
    let lastTime = Date.now();
    let month = 0;
    let time = 0;
    let request = requestAnimationFrame(function update() {
      const now = Date.now();
      // A slow frame must not hide a month
      time += Math.min(now - lastTime, 100);
      lastTime = now;
      if (month === months.length - 1) {
        if (time >= LAST_PAGE_DURATION) {
          onFinish();
          return;
        }
      } else {
        const numberDays = DAYS_PER_MONTH[(firstMonth + month) % 12];
        const day = Math.min(1 + Math.floor(numberDays * time / MONTH_DURATION), numberDays);
        if (time >= MONTH_DURATION) {
          playEffect('page');
          month += 1;
          time = 0;
          setPosition({ month, day: 1 });
        } else {
          setPosition(current => current.day === day ? current : { month, day });
        }
      }
      request = requestAnimationFrame(update);
    });
    return () => cancelAnimationFrame(request);
    // The animation is only played once
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <Pressable
      accessibilityLabel={title} onPress={onFinish}
      style={{
        flex: 1, alignItems: 'center', justifyContent: 'center', gap: 40 * unit,
        backgroundColor: COLORS.calendarOverlay,
      }}>
      <Label font="title" size={22} color={COLORS.gold}>{title}</Label>
      <View style={{ width: WIDTH * unit, height: HEIGHT * unit, marginBottom: 65 * unit }}>
        {months.map((month, index) => (
          <CalendarPage
            key={index} month={month} isTurned={index < position.month}
            zIndex={months.length - index}
            day={index === position.month ? position.day
              : index < position.month ? DAYS_PER_MONTH[(firstMonth + index) % 12] : 1}
          />
        ))}
        {[0.25, 0.75].map(ratio => (
          <View
            key={ratio}
            style={{
              position: 'absolute', left: (ratio * WIDTH - 5) * unit, top: -18 * unit,
              width: 10 * unit, height: 30 * unit, borderRadius: 5 * unit,
              backgroundColor: COLORS.grayText, zIndex: months.length + 1,
            }}
          />
        ))}
      </View>
    </Pressable>
  );
}
