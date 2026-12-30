/** Result that an athlete can hope for, whose color makes the comparisons easier. */
import React from 'react';

import { Forecast, getForecast } from '../engine/forecasts';
import { TEXT } from '../i18n/text';
import { COLORS, FONT_SIZES } from '../theme';
import { Label } from './Label';

const FORECASTS_COLORS: Record<Forecast, string> = {
  gold: COLORS.gold, podium: COLORS.gain, possible: COLORS.white, hard: COLORS.expense,
};

type Props = {
  /** Probabilities, between 0 and 1. */
  podium: number;
  gold: number;
};

export function ForecastLabel({ podium, gold }: Props) {
  const forecast = getForecast(podium, gold);
  return (
    <Label size={FONT_SIZES.small} color={FORECASTS_COLORS[forecast]}>
      {TEXT.data.competitions.forecasts[forecast]}
    </Label>
  );
}
