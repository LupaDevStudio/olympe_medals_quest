/**
 * Temporary menu used by the team to read all the dialogs again, with their scenery and sounds.
 *
 * It is only written in French. To remove it, delete this folder and everything which uses the
 * screen `dialogs_viewer` or the parameter `previewGame`.
 */
import React, { ReactNode, useEffect } from 'react';
import { View } from 'react-native';

import { ROUTER } from '../../app/router';
import { useRememberedState, useToggledIds } from '../../app/screenMemory';
import { getGameMusic, MUSIC } from '../../audio/music';
import { Button } from '../../components/Button';
import { Card, StackCard } from '../../components/Card';
import { Label } from '../../components/Label';
import { SegmentedControl } from '../../components/Options';
import { Screen } from '../../components/Screen';
import { LIST_MARGINS, ScrollArea } from '../../components/ScrollArea';
import { DILEMMAS, DilemmaChoice, EVENTS, EventType } from '../../engine/data';
import { getDilemmaDialog, getEffectsText } from '../../engine/dilemmas';
import { getDialogCharacter } from '../../engine/tasks';
import { scrollToTarget } from '../../guides/targets';
import { protectPunctuation, TEXT } from '../../i18n/text';
import { COLORS, FONT_SIZES, SIZES, useUnit } from '../../theme';
import {
  getDilemmaConditions, getEventConditions, getPercentage, getSpeaker, getTitle,
} from './conditions';
import { getGameOfYear, getPreviewAthlete, getPreviewGame } from './previewGame';

const TABS = [
  { id: 'story', name: 'Histoire' }, { id: 'events', name: 'Événements' },
  { id: 'dilemmas', name: 'Décisions' }] as const;
type TabId = typeof TABS[number]['id'];
const FIRST_YEAR = 2;
const DILEMMAS_HELP = 'À partir de l\'année 5, une décision peut arriver au hasard, quand aucun ' +
  'autre dialogue n\'attend et en dehors du trimestre des compétitions. Elle ne revient pas ' +
  'avant quatre ans. Montants au niveau 1 du complexe sportif.';
const EVENTS_HELP = 'Les événements au hasard n\'arrivent que si aucun dialogue de l\'histoire ' +
  'n\'attend, et jamais pendant le trimestre des compétitions.';

const write = (text: string) => protectPunctuation(text, 'french');

/** Dialog read just before, shown again when the user comes back. */
let lastDialog = '';

function readDialog(cardId: string, dialogId: string, year: number, athleteName: string): void {
  lastDialog = cardId;
  ROUTER.navigate('dialog', {
    dialogId, athleteName, nextScreen: 'dialogs_viewer', previewGame: getGameOfYear(year) });
}

type DialogCardProps = {
  id: string;
  title: string;
  /** Who wants to talk to the user, empty if it is not displayed. */
  speaker: string;
  conditions: string[];
  width: number;
  onRead: () => void;
  children?: ReactNode;
};

function DialogCard({ id, title, speaker, conditions, width, onRead, children }: DialogCardProps) {
  const unit = useUnit();
  return (
    <StackCard backgroundColor={COLORS.cardInCard} gap={6} style={{ width }} guideId={`viewer_${id}`}>
      <Label font="title" size={FONT_SIZES.button}>{write(title)}</Label>
      <View style={{ gap: 3 * unit }}>
        {speaker !== '' && (
          <Label size={FONT_SIZES.small} color={COLORS.gold}>{write(speaker)}</Label>
        )}
        {conditions.map(condition => (
          <Label key={condition} size={FONT_SIZES.small} color={COLORS.grayText}>
            {write(`• ${condition}`)}
          </Label>
        ))}
      </View>
      <Button
        label="Lire" width={width - 24 * unit}
        height={SIZES.skill * unit} onPress={onRead}
      />
      {children}
    </StackCard>
  );
}

type EventCardProps = { type: EventType; id: string; width: number };

function EventCard({ type, id, width }: EventCardProps) {
  const { year = type === 'endings' ? 20 : 9, pass_athlete_name: athlete } = EVENTS[type][id];
  return (
    <DialogCard
      id={id} title={getTitle(id)} conditions={getEventConditions(type, id)} width={width}
      speaker={id === 'introduction' ? '' : getSpeaker(getDialogCharacter(id))}
      onRead={() => readDialog(
        id, id, year, athlete === undefined ? '' : getPreviewAthlete().fullName)}
    />
  );
}

/** Dialogs following a choice, which can depend on luck. */
function getResults({ probability, effects, failure = {} }: DilemmaChoice) {
  return probability === undefined ? [{ name: 'Résultat', effects, isSuccess: true }] : [
    { name: `Réussite (${getPercentage(probability)})`, effects, isSuccess: true },
    { name: `Échec (${getPercentage(1 - probability)})`, effects: failure, isSuccess: false }];
}

function DilemmaCard({ id, width }: { id: string; width: number }) {
  const unit = useUnit();
  const { athlete, athlete_gender: gender, choices, conditions } = DILEMMAS[id];
  const { fullName } = getPreviewAthlete(gender);
  const read = (dialogId: string) => readDialog(
    id, dialogId, conditions.min_year ?? 5, athlete === undefined ? '' : fullName);
  return (
    <DialogCard
      id={id} title={getTitle(getDilemmaDialog(id))} conditions={getDilemmaConditions(id)}
      speaker={getSpeaker(DILEMMAS[id].character)} width={width}
      onRead={() => read(getDilemmaDialog(id))}>
      {choices.map((choice, index) => (
        <View key={index} style={{ gap: 4 * unit, marginTop: 4 * unit }}>
          <Label>
            {`${index + 1}. ${TEXT.data.dilemmas[id].choices[index].replace('[NAME]', fullName)}`}
          </Label>
          {getResults(choice).map(({ name, effects, isSuccess }) => (
            <View key={name} style={{ gap: 4 * unit }}>
              <Label size={FONT_SIZES.small} color={COLORS.grayText}>
                {write(`${name} : ${getEffectsText(getPreviewGame(), effects)}`)}
              </Label>
              <Button
                label={write(`Lire : ${name.toLowerCase()}`)} width={width - 24 * unit}
                height={SIZES.skill * unit} size={FONT_SIZES.small}
                onPress={() => read(getDilemmaDialog(id, index, isSuccess))}
              />
            </View>
          ))}
        </View>
      ))}
    </DialogCard>
  );
}

type Section = { id: string; title: string; events: [EventType, string][] };

const listEvents = (type: EventType): [EventType, string][] =>
  Object.keys(EVENTS[type]).map(id => [type, id]);

/** Dialogs of the story, sorted by date. */
function getStorySections(): Section[] {
  const getEvent = ([type, id]: [EventType, string]) => EVENTS[type][id];
  const getYear = (item: [EventType, string]) => getEvent(item).year ?? FIRST_YEAR;
  const events = listEvents('story').sort((first, second) => {
    const [one, two] = [getEvent(first), getEvent(second)];
    return getYear(first) - getYear(second) || (one.trimester ?? 1) - (two.trimester ?? 1) ||
      (one.order ?? 1) - (two.order ?? 1);
  });
  return [
    ...[...new Set(events.map(getYear))].map(year => ({
      id: `year_${year}`, title: `Année ${year}`,
      events: events.filter(item => getYear(item) === year) })),
    { id: 'endings', title: 'Fins de l\'histoire', events: listEvents('endings') }];
}

const EVENTS_SECTIONS: Section[] = [
  { id: 'random', title: 'Au hasard', events: listEvents('random_events') },
  { id: 'repeatable', title: 'Équipe vide', events: listEvents('repeatable_events') }];

export function DialogsViewerScreen() {
  const unit = useUnit();
  const [tab, setTab] = useRememberedState<TabId>('viewer_tab', 'story');
  const [isOpen, toggle] = useToggledIds('viewer_sections');
  useEffect(() => {
    // Music of the usual screens, as before a dialog during a game
    MUSIC.play(getGameMusic(1));
    if (lastDialog !== '') {
      scrollToTarget(`viewer_${lastDialog}`);
    }
  }, []);
  const sections = tab === 'story' ? getStorySections() : EVENTS_SECTIONS;
  return (
    <Screen background="office" titleIcon="tutorial" onBack={() => ROUTER.navigate('home')}>
      {({ width, height }) => {
        const cardWidth = width - LIST_MARGINS * unit;
        const innerWidth = 0.94 * cardWidth;
        return (
          <Card width={width} title="Relecture des dialogues" style={{ height }}>
            <SegmentedControl
              options={[...TABS]} selectedId={tab} onSelect={setTab} width={cardWidth} role="tab"
              style={{ alignSelf: 'center', marginTop: SIZES.margin * unit }}
            />
            <ScrollArea isMain resetKey={tab}>
              {tab !== 'story' && (
                <Label size={FONT_SIZES.small} color={COLORS.grayText}>
                  {write(tab === 'events' ? EVENTS_HELP : DILEMMAS_HELP)}
                </Label>
              )}
              {tab === 'dilemmas' ? Object.keys(DILEMMAS).map(
                id => <DilemmaCard key={id} id={id} width={cardWidth} />,
              ) : sections.map(({ id, title, events }) => (
                <Card
                  key={id} width={cardWidth} title={`${title} (${events.length})`}
                  isFolded={!isOpen(id)} onFold={() => toggle(id)}>
                  {isOpen(id) && (
                    <View
                      style={{
                        alignItems: 'center', gap: SIZES.margin * unit,
                        paddingVertical: SIZES.margin * unit,
                      }}>
                      {events.map(([type, eventId]) => (
                        <EventCard key={eventId} type={type} id={eventId} width={innerWidth} />
                      ))}
                    </View>
                  )}
                </Card>
              ))}
            </ScrollArea>
          </Card>
        );
      }}
    </Screen>
  );
}
