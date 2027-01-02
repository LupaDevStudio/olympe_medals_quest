/** Component of each screen. */
import React, { ComponentType } from 'react';

import { AchievementsScreen } from '../screens/AchievementsScreen';
import { AthleteScreen } from '../screens/AthleteScreen';
import { CreditsScreen } from '../screens/CreditsScreen';
import { CustomAthletesScreen } from '../screens/custom/CustomAthletesScreen';
import { CustomEditorScreen } from '../screens/custom/CustomEditorScreen';
import { DialogScreen } from '../screens/dialog/DialogScreen';
import { DistributionScreen } from '../screens/DistributionScreen';
import { EventScreen } from '../screens/fight/EventScreen';
import { InscriptionsScreen } from '../screens/fight/InscriptionsScreen';
import { ResultsScreen } from '../screens/fight/ResultsScreen';
import { GameScreen } from '../screens/GameScreen';
import { ObjectivesScreen } from '../screens/goals/ObjectivesScreen';
import { SponsorsScreen } from '../screens/goals/SponsorsScreen';
import { HomeScreen } from '../screens/HomeScreen';
import { MedalsScreen } from '../screens/MedalsScreen';
import { PlanificationScreen } from '../screens/planning/PlanificationScreen';
import { ScheduleScreen } from '../screens/planning/ScheduleScreen';
import { SeasonScreen } from '../screens/planning/SeasonScreen';
import { RecruitScreen } from '../screens/RecruitScreen';
import { SaveScreen } from '../screens/SaveScreen';
import { SettingsScreen } from '../screens/SettingsScreen';
import { SportsMenuScreen } from '../screens/sports/SportsMenuScreen';
import { SportsComplexScreen } from '../screens/SportsComplexScreen';
import { TeamScreen } from '../screens/TeamScreen';
import { TutorialScreen } from '../screens/TutorialScreen';
import { DialogsViewerScreen } from '../screens/viewer/DialogsViewerScreen';
import { ScreenId, ScreensParams, useCurrentVisit } from './router';

const SCREENS: { [Id in ScreenId]: ComponentType<ScreensParams[Id]> } = {
  home: HomeScreen,
  settings: SettingsScreen,
  credits: CreditsScreen,
  tutorial: TutorialScreen,
  achievements: AchievementsScreen,
  custom_athletes: CustomAthletesScreen,
  custom_editor: CustomEditorScreen,
  save: SaveScreen,
  dialogs_viewer: DialogsViewerScreen,
  game: GameScreen,
  dialog: DialogScreen,
  team: TeamScreen,
  recruit: RecruitScreen,
  distribution: DistributionScreen,
  athlete: AthleteScreen,
  planification: PlanificationScreen,
  schedule: ScheduleScreen,
  season_inscriptions: SeasonScreen,
  sports_complex: SportsComplexScreen,
  sports_menu: SportsMenuScreen,
  medals: MedalsScreen,
  objectives: ObjectivesScreen,
  sponsors: SponsorsScreen,
  competition_inscriptions: InscriptionsScreen,
  competition_event: EventScreen,
  competition_results: ResultsScreen,
};

export function CurrentScreen() {
  const { id, key, params } = useCurrentVisit();
  const ScreenComponent = SCREENS[id] as ComponentType<object>;
  return <ScreenComponent key={key} {...params} />;
}
