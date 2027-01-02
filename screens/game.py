"""
Module to create the game screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    StringProperty,
    BooleanProperty
)
from kivy.uix.image import Image

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    CompetitionAnimation,
    GoalRow,
    OlympeScreen,
    RowLayout,
    StackCard,
    TaskCard
)
from tools.path import (
    BACKGROUND_FIGHT,
    PATH_CHARACTERS_IMAGES,
    PATH_ICONS,
    PATH_BACKGROUNDS,
    PATH_FLAGS_IMAGES,
    PATH_TITLE_FONT,
    get_background_path
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_YEAR,
    USER_DATA
)
from tools.competitions import (
    get_competition_ranking,
    get_displayed_ranking
)
from tools.data_structures import (
    ACTIVITIES,
    SPORTS
)
from tools.dilemmas import (
    get_dilemma_athlete_name,
    get_dilemma_dialog
)
from tools.fight import (
    is_fight_finished
)
from tools.goals import (
    SPONSORS_DICT,
    check_goals,
    get_goal_progress,
    get_goal_progress_text,
    get_goal_text,
    get_time_left_text
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.guides import EXPLANATIONS, POPUP_TUTORIALS
from tools.navigation import (
    get_tasks,
    get_waiting_character,
    get_waiting_character_name,
    is_character_known,
    is_dialog_waiting_at_fight,
    must_choose_sport,
    must_recruit
)
from tools.olympe import (
    delete_portrait,
    format_money,
    generate_and_add_first_athlete,
    get_activity_name_or_description,
    get_events_dict,
    get_report_text
)
from tools.sounds import play_report_effect
from tools import (
    music_mixer
)

#################
### Constants ###
#################

# Departure of the team for its first FIGHT
DIALOG_FIRST_TRIP = "olympe_first_trip"

# Icon of each task displayed on the screen
TASKS_ICONS = {
    "money": "money",
    "tired": "calendar",
    "hurt": "hurt",
    "recruit": "recruit",
    "offers": "objectives",
    "research": "sports_menu",
    "rooms": "sports_complex",
    "season": "categories/competition",
    "rewards": "objectives"
}

#############
### Class ###
#############


class GameScreen(OlympeScreen):
    """
    Class to manage the game screen of the game.
    """

    navigation_id = "game"
    dict_type_screen = {
        SCREEN_TITLE_YEAR: True,
        SCREEN_BACK_ARROW: "backwards",
        SCREEN_MONEY_RIGHT: True
    }
    launch_main_action_label = StringProperty()
    main_action = "plan"  # can be "plan" or "begin_competition_{mode}"
    # "dialog", "dilemma", "plan", "inscriptions", "event" or "results"
    next_step = "plan"
    # Consequences of the last decision, displayed after its dialog
    dilemma_effects = ""

    our_country_label = StringProperty()
    fight_label = StringProperty()
    has_medals = BooleanProperty(False)
    number_gold = StringProperty("0")
    number_silver = StringProperty("0")
    number_bronze = StringProperty("0")

    def reload_language(self):
        super().reload_language()
        self.my_text = TEXT.game
        self.update_next_step()
        self.our_country_label = TEXT.countries["our_country"]
        self.update_situation()

    def reload_kwargs(self, dict_kwargs: dict) -> None:
        self.dilemma_effects = dict_kwargs.get("dilemma_effects", "")

    def update_situation(self) -> None:
        """
        Update the medals won and the time before the FIGHT and the competitions.
        """
        list_types = [medal.type_medal for medal in self.GAME.medals]
        self.has_medals = list_types != []
        self.number_gold = str(list_types.count("gold"))
        self.number_silver = str(list_types.count("silver"))
        self.number_bronze = str(list_types.count("bronze"))

        number_trimesters = self.GAME.get_number_trimesters_before_fight()
        if number_trimesters == 0:
            self.fight_label = self.my_text["fight_now"]
        elif number_trimesters == 1:
            self.fight_label = self.my_text["fight_next_trimester"]
        else:
            self.fight_label = self.my_text["fight_in"].replace("@", str(number_trimesters))
        # The competitions, if they come before the FIGHT
        number_seasons = self.GAME.get_number_trimesters_before_competitions()
        if self.GAME.are_competitions_unlocked() and number_seasons < number_trimesters:
            key = "season_now" if number_seasons == 0 else \
                "season_next_trimester" if number_seasons == 1 else "season_in"
            self.fight_label += "\n" + self.my_text[key].replace("@", str(number_seasons))

    def update_next_step(self) -> None:
        """
        Find what the main button should do, so that it always makes the game progress.
        """
        self.main_action = self.GAME.get_main_action()

        if self.GAME.notifications_list != []:
            self.next_step = "dialog"
            label = self.my_text["talk_to"].replace(
                "@", get_waiting_character_name(GAME=self.GAME))
        elif self.GAME.dilemma != {}:
            self.next_step = "dilemma"
            label = self.my_text["solve_dilemma"]
        elif must_choose_sport(GAME=self.GAME):
            self.next_step = "choose_sport"
            label = self.my_text["choose_sport"]
        elif must_recruit(GAME=self.GAME):
            self.next_step = "recruit"
            label = self.my_text["recruit"]
        elif self.main_action == "plan":
            self.next_step = "plan"
            label = self.my_text["plan"]
        elif is_fight_finished(GAME=self.GAME):
            # The application was closed before the end of the FIGHT
            self.next_step = "results"
            label = self.my_text["see_results_summer"]
        elif self.GAME.fight_state != {}:
            self.next_step = "event"
            label = self.my_text["resume_fight"]
        else:
            self.next_step = "inscriptions"
            label = self.my_text[self.main_action]

        self.launch_main_action_label = label

    def on_pre_enter(self, *args):
        # Some goals can be reached during the trimester
        self.set_game()
        check_goals(GAME=self.GAME)
        super().on_pre_enter(*args)
        self.update_background()

        # Display what happened during the last trimester
        self.display_pending_popups()

    def refresh(self) -> None:
        """
        Update the whole screen after a decision of the user.
        """
        check_goals(GAME=self.GAME)
        self.reload_language()
        self.money_amount = self.GAME.money
        self.update_navigation()
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def display_pending_popups(self) -> None:
        """
        Open one after the other the effects of the last decision, the results of the
        competitions, the report of the last trimester and the end of the story. The other
        tutorials are explained in the screen that they concern.

        The report waits for the dialogs which would lose their surprise.
        """
        # Some of them are already explained by a dialog
        list_explained = [
            tutorial_id for explanation_id, explanation in EXPLANATIONS.items()
            for tutorial_id in explanation.get("tutorials", [explanation_id])]
        self.GAME.pending_tutorials = [
            tutorial_id for tutorial_id in self.GAME.pending_tutorials
            if tutorial_id in list_explained + POPUP_TUTORIALS]
        popup_tutorial = next((
            tutorial_id for tutorial_id in self.GAME.pending_tutorials
            if tutorial_id in POPUP_TUTORIALS), None)
        is_report_delayed = any(
            get_events_dict(dialog_code=dialog_id).get("before_report", False)
            for dialog_id in self.GAME.notifications_list)
        if self.dilemma_effects != "":
            text, self.dilemma_effects = self.dilemma_effects, ""
            self.create_message_popup(
                title=TEXT.dilemmas["title"],
                text=text,
                confirm_function=self.display_pending_popups)
            return
        if self.GAME.competition_results != [] and not is_report_delayed:
            self.open_competition_animation()
            return
        if self.GAME.trimester_report != [] and not is_report_delayed:
            text = get_report_text(GAME=self.GAME)
            play_report_effect(report=self.GAME.trimester_report)
            self.GAME.trimester_report = []
            self.create_message_popup(
                title=TEXT.popup["report"]["title"],
                text=text,
                confirm_function=self.display_pending_popups)
        elif popup_tutorial is not None:
            self.GAME.pending_tutorials.remove(popup_tutorial)
            tutorial = TEXT.tutorial[popup_tutorial]
            self.create_message_popup(
                title=tutorial["title"],
                text=tutorial["text"],
                confirm_function=self.display_pending_popups)
        else:
            return
        USER_DATA.save_changes()

    def open_competition_animation(self) -> None:
        """
        Reveal the results of the next competition, the most prestigious one being the last.
        """
        my_text = TEXT.competitions
        results = self.GAME.competition_results
        results.sort(key=lambda result: list(ACTIVITIES).index(result["activity_id"]))
        result = results.pop(0)
        ranking = get_competition_ranking(GAME=self.GAME, result=result)
        if ranking is None:
            self.display_pending_popups()
            return

        activity = ACTIVITIES[result["activity_id"]]
        list_displayed = get_displayed_ranking(ranking=ranking, athlete_id=result["athlete_id"])
        rivals = [
            competitor["athlete"] for competitor in list_displayed
            if competitor["athlete"].id != result["athlete_id"]]
        is_national = activity.type_competition == "national"

        def finish(is_skipped: bool = False) -> None:
            # These rivals are not displayed anywhere else
            for rival in rivals:
                delete_portrait(athlete=rival)
            if is_skipped:
                self.GAME.competition_results = []
            if self.GAME.competition_results == []:
                music_mixer.play("game", loop=True)
            self.display_pending_popups()

        position_text = TEXT.get_position(position=result["position"])
        text_id = "victory" if result["position"] == 1 else \
            "podium" if result["money"] > 0 else "place"
        competition_name, sport_name = get_activity_name_or_description(
            full_activity_id=activity.id).split(" - ", maxsplit=1)
        if not music_mixer.is_playing("fight"):
            music_mixer.play("fight", loop=True)
        CompetitionAnimation(
            font_ratio=self.font_ratio,
            title=competition_name,
            subtitle=sport_name,
            sport_id=activity.sport_id,
            arena_image=SPORTS[activity.sport_id].arena_image,
            list_competitors=[
                {
                    "name": competitor["athlete"].full_name,
                    "flag": "" if is_national else
                    PATH_FLAGS_IMAGES + competitor["athlete"].nationality + ".jpg",
                    "get_image": competitor["athlete"].get_image,
                    "points": competitor["points"],
                    "position": competitor["position"],
                    "position_text": TEXT.get_position(position=competitor["position"]),
                    "is_ours": competitor["athlete"].id == result["athlete_id"]
                } for competitor in list_displayed],
            result_text=my_text[text_id].replace("@", position_text).replace(
                "€", format_money(result["money"])),
            is_podium=result["money"] > 0,
            hint_text=TEXT.general["touch_to_continue"],
            skip_text=my_text["skip"] if results != [] else "",
            on_finish=finish,
            on_skip=partial(finish, is_skipped=True)
        ).open()

    def on_enter(self, *args):
        super().on_enter(*args)

        # Launch the music of the game
        if not music_mixer.is_playing("game"):
            music_mixer.play("game", loop=True)

    def go_backwards(self):
        self.GAME.set_last_time_played()
        USER_DATA.save_changes()
        self.go_to_next_screen(
            screen_name="save"
        )

    def get_dialog_character(self) -> str:
        return get_waiting_character(GAME=self.GAME)

    def update_background(self) -> None:
        # Olympe's office at the beginning of the story
        if self.GAME.year == 3 and self.GAME.trimester == 1 and \
                len(self.GAME.notifications_list) == 2:
            self.set_back_image_path(PATH_BACKGROUNDS + "office.jpg")
        # The team is at the FIGHT once the first trip has been told, and until the dialogs following
        # the last event
        elif DIALOG_FIRST_TRIP not in self.GAME.notifications_list and (
                self.GAME.get_main_action() != "plan" or
                is_dialog_waiting_at_fight(GAME=self.GAME)):
            self.set_back_image_path(get_background_path(BACKGROUND_FIGHT))

    ### Content of the screen ###

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]
        number_dialogs = len(self.GAME.notifications_list)

        # Characters who want to talk
        if number_dialogs > 0:
            character_id = self.get_dialog_character()
            scrollview_layout.add_widget(TaskCard(
                font_ratio=self.font_ratio,
                image_source=PATH_CHARACTERS_IMAGES + character_id + "/neutral.png",
                portrait_mode=True,
                is_hidden=not is_character_known(GAME=self.GAME, character_id=character_id),
                title=get_waiting_character_name(GAME=self.GAME),
                subtitle=self.my_text["talk_subtitle"] if number_dialogs == 1 else
                self.my_text["talk_number"].replace("@", str(number_dialogs)),
                accent_color=COLORS.gold,
                release_function=self.launch_dialog))

        # Shortcuts to the menus where there is something to do
        tasks = get_tasks(GAME=self.GAME)
        for task in tasks:
            scrollview_layout.add_widget(self.create_task_card(task=task))

        # Progress of the missions of Olympe, then of the contracts of the sponsors
        for title, screen_name, list_goals in (
                (TEXT.objectives["missions"], "objectives", self.GAME.objectives),
                (TEXT.objectives["sponsors"], "sponsors", self.GAME.contracts)):
            if list_goals != []:
                scrollview_layout.add_widget(
                    self.create_goals_card(
                    title=title, screen_name=screen_name, list_goals=list_goals))

    def create_goals_card(
            self, title: str, screen_name: str, list_goals: list[dict]) -> StackCard:
        """
        Create the card with the progress of several goals, which opens the menu of the goals.

        Parameters
        ----------
        title : str
            Title of the card.
        screen_name : str
            Menu to open.
        list_goals : list[dict]
            Missions of Olympe or contracts of the sponsors.

        Returns
        -------
        StackCard
            Card to add in the scrollview.
        """
        goals_card = StackCard(
            font_ratio=self.font_ratio,
            release_function=partial(self.go_to_menu, screen_name))
        header = RowLayout(font_ratio=self.font_ratio)
        header.add_widget(AutoLabel(
            text=title,
            font_ratio=self.font_ratio,
            label_font=PATH_TITLE_FONT,
            label_size=FONTS_SIZES.subtitle))
        # Same arrow as the other cards which can be pressed
        header.add_widget(Image(
            source=PATH_ICONS + "right_arrow.png",
            size_hint=(None, None),
            size=(14 * self.font_ratio, 14 * self.font_ratio),
            pos_hint={"center_y": 0.5}))
        goals_card.add_widget(header)

        for goal in list_goals:
            # Name of the sponsor and time left
            if "sponsor" in goal:
                goals_card.add_widget(AutoLabel(
                    text=SPONSORS_DICT[goal["sponsor"]]["name"] + "  -  " +
                    get_time_left_text(GAME=self.GAME, contract=goal),
                    font_ratio=self.font_ratio,
                    label_size=FONTS_SIZES.small_label,
                    color=COLORS.gray_text))
            progress = get_goal_progress(GAME=self.GAME, goal=goal)
            goals_card.add_widget(GoalRow(
                font_ratio=self.font_ratio,
                text=get_goal_text(goal=goal),
                progress_text=get_goal_progress_text(GAME=self.GAME, goal=goal),
                progress=progress / goal["target"],
                is_done=progress >= goal["target"]))
        return goals_card

    def create_task_card(self, task: dict) -> TaskCard:
        """
        Create the shortcut towards something to do.
        """
        task_id = task["id"]
        text = "todo_" + task_id
        is_dilemma = task_id == "dilemma"
        title: str = self.my_text[text]
        subtitle: str = self.my_text["solve_dilemma"] if is_dilemma else self.my_text[text + "_help"]

        if is_dilemma:
            release_function = self.launch_dilemma
            image_source = PATH_CHARACTERS_IMAGES + task["character"] + "/neutral.png"
        else:
            release_function = partial(self.go_to_next_screen, task["screen_name"])
            image_source = PATH_ICONS + TASKS_ICONS[task_id] + ".png"

        def write_number(text: str) -> str:
            # The dilemmas have the name of a character instead of a number
            if is_dilemma:
                return text.replace("@", task["number"])
            return TEXT.replace_number(text, number=task["number"])

        return TaskCard(
            font_ratio=self.font_ratio,
            image_source=image_source,
            portrait_mode=is_dilemma,
            title=write_number(title),
            subtitle=write_number(subtitle),
            accent_color=COLORS.gold if task_id == "rewards" else
            COLORS.red if task["is_urgent"] else COLORS.light_blue_olympe,
            release_function=release_function)

    ### Actions ###

    def launch_main_action(self):
        if self.next_step == "dialog":
            self.launch_dialog()
        elif self.next_step == "dilemma":
            self.launch_dilemma()
        elif self.next_step == "plan":
            self.go_to_next_screen(screen_name="planification")
        elif self.next_step == "choose_sport":
            self.go_to_next_screen(screen_name="sports_menu")
        elif self.next_step == "recruit":
            self.go_to_next_screen(screen_name="recruit")
        else:
            self.go_to_next_screen(screen_name="competition_" + self.next_step)

    def launch_dilemma(self) -> None:
        """
        Launch the dialog in which the user takes a decision.
        """
        self.go_to_next_screen(
            screen_name="dialog",
            next_dict_kwargs={
                "dialog_code": get_dilemma_dialog(dilemma_id=self.GAME.dilemma["id"]),
                "name_athlete": get_dilemma_athlete_name(GAME=self.GAME),
                "is_dilemma": True,
                "next_screen": "game",
                "next_dict_kwargs": {}
            }
        )

    def launch_dialog(self):
        dialog_id = self.GAME.notifications_list[0]
        event_dict = get_events_dict(dialog_code=dialog_id)

        if "first_athlete" in event_dict.get("effects", {}) and self.GAME.team == []:
            generate_and_add_first_athlete(
                GAME=self.GAME,
                main_sport=self.GAME.first_sport)

        name_athlete = self.GAME.notifications_data.get(
            dialog_id, {}).get("name_athlete", "")
        # The first athlete has just been created
        if name_athlete == "" and self.GAME.team != []:
            name_athlete = self.GAME.team[0].full_name

        self.go_to_next_screen(
            screen_name="dialog",
            next_dict_kwargs={
                "dialog_code": dialog_id,
                "name_athlete": name_athlete,
                "next_screen": "game",
                "next_dict_kwargs": {}
            }
        )
