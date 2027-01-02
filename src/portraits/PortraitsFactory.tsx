/** Conversion of the portraits into images, behind the screens. */
import React, { useEffect, useRef } from 'react';
import { PixelRatio, View } from 'react-native';
import type Svg from 'react-native-svg';

import { useOptionalGame } from '../app/session';
import { getPortraitKey, PORTRAITS, useNextPortrait } from './images';
import { PortraitDrawing } from './PortraitDrawing';

/** Size of the images, in pixels. */
const IMAGE_SIZE = 300;
/** Time to be sure that the drawing is visible, in milliseconds. */
const EXPORT_DELAY = 150;
/** Time after which a portrait which can not be converted is skipped. */
const MAX_DURATION = 3000;
/** Time between two checks of the end of a pause. */
const MAX_WAIT = 500;

export function PortraitsFactory() {
  const game = useOptionalGame();
  const portrait = useNextPortrait();
  const drawing = useRef<Svg>(null);

  // The portraits of the menus are ready before their first visit
  useEffect(() => {
    PORTRAITS.request([...game?.team ?? [], ...game?.recrutableAthletes ?? []].map(
      ({ id, gender, age, mood, appearance }) => ({
        key: getPortraitKey(id, age, mood), id, gender, age, mood, appearance })));
  });

  useEffect(() => {
    if (portrait === null) {
      return undefined;
    }
    const { key } = portrait;
    let timer: ReturnType<typeof setTimeout>;
    const convert = () => {
      const pause = PORTRAITS.getPause();
      if (pause > 0) {
        // The pause may be shortened
        timer = setTimeout(convert, Math.min(pause, MAX_WAIT));
        return;
      }
      timer = setTimeout(() => PORTRAITS.finish(key, null), MAX_DURATION);
      drawing.current?.toDataURL?.(
        data => {
          clearTimeout(timer);
          PORTRAITS.finish(key, `data:image/png;base64,${data.replace(/\s/g, '')}`);
        }, { width: IMAGE_SIZE, height: IMAGE_SIZE });
    };
    timer = setTimeout(convert, EXPORT_DELAY);
    return () => clearTimeout(timer);
  }, [portrait]);

  return portrait && (
    <View
      pointerEvents="none" accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants" style={{ position: 'absolute' }}>
      <PortraitDrawing
        key={portrait.key} portrait={portrait} size={IMAGE_SIZE / PixelRatio.get()}
        svgRef={drawing}
      />
    </View>
  );
}
