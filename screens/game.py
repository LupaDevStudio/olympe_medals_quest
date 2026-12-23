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

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    ChoiceCard,
    GoalRow,
    OlympeScreen,
    RowLayout,
    StackCard,
    TaskCard,
    CharacterButtonWithIcon
)
from tools.path import (
    PATH_CHARACTERS_IMAGES,
    PATH_ICONS,
    PATH_BACKGROUNDS,
    PATH_TITLE_FONT
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_YEAR,
    USER_DATA
)
from tools.data_structures import (
    MIN_FATIGUE_TIRED_PORTRAIT
)
from tools.dilemmas import (
    DILEMMAS_DICT,
    can_afford_choice,
    get_choice_consequences,
    get_choice_label,
    get_dilemma_text,
    solve_dilemma
)
from tools.fight import (
    is_fight_finished
)
from tools.goals import (
    get_goal_progress,
    get_goal_progress_text,
    get_goal_text
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.navigation import (
    get_character_name,
    get_tasks
)
from tools.olympe import (
    generate_and_add_first_athlete,
    get_events_dict,
    get_report_text
)
from tools import (
    music_mixer
)

#################
### Constants ###
#################

# Icon of each task displayed on the screen
TASKS_ICONS = {
    "money": "money",
    "tired": "calendar",
    "hurt": "hurt",
    "recruit": "recruit",
    "offers": "objectives",
    "research": "sports_menu",
    "rooms": "sports_complex"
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

    our_country_label = StringProperty()
    fight_label = StringProperty()
    team_state_label = StringProperty()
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

    def update_situation(self) -> None:
        """
        Update the medals won, the time before the FIGHT and the number of unavailable athletes.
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

        number_hurt = sum(athlete.is_hurt for athlete in self.GAME.team)
        number_tired = sum(
            athlete.fatigue >= MIN_FATIGUE_TIRED_PORTRAIT and not athlete.is_hurt
            for athlete in self.GAME.team)
        self.team_state_label = "  ".join(
            self.my_text[key].replace("@", str(number))
            for key, number in (("hurt", number_hurt), ("tired", number_tired))
            if number > 0)

    def update_next_step(self) -> None:
        """
        Find what the main button should do, so that it always makes the game progress.
        """
        self.main_action = self.GAME.get_main_action()

        if self.GAME.notifications_list != []:
            self.next_step = "dialog"
            label = self.my_text["talk_to"].replace(
                "@", get_character_name(character_id=self.get_dialog_character()))
        elif self.GAME.dilemma != {}:
            self.next_step = "dilemma"
            label = self.my_text["solve_dilemma"]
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
        super().on_pre_enter(*args)
        self.update_background()

        # Display what happened during the last trimester
        self.display_pending_popups()

    def refresh(self) -> None:
        """
        Update the whole screen after a decision of the user.
        """
        self.reload_language()
        self.money_amount = self.GAME.money
        self.update_navigation()
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def display_pending_popups(self) -> None:
        """
        Open one after the other the report of the last trimester and the new tutorials.
        """
        if self.GAME.trimester_report != []:
            text = get_report_text(GAME=self.GAME)
            self.GAME.trimester_report = []
            self.create_message_popup(
                title=TEXT.popup["report"]["title"],
                text=text,
                confirm_function=self.display_pending_popups)
        elif self.GAME.pending_tutorials != []:
            tutorial = TEXT.tutorial[self.GAME.pending_tutorials.pop(0)]
            self.create_message_popup(
                title=tutorial["title"],
                text=tutorial["text"],
                confirm_function=self.display_pending_popups)
        else:
            return
        USER_DATA.save_changes()

    def on_enter(self, *args):
        super().on_enter(*args)

        # Launch the music of the game
        if music_mixer.musics["game"].state == "stop":
            music_mixer.play("game", loop=True)

    def go_backwards(self):
        self.GAME.set_last_time_played()
        USER_DATA.save_changes()
        self.go_to_next_screen(
            screen_name="save"
        )

    def get_dialog_character(self) -> str:
        return self.GAME.notifications_list[0].split("_")[0]

    def update_background(self) -> None:
        # Olympe's office at the beginning of the story
        if self.GAME.year == 3 and self.GAME.trimester == 1 and \
                len(self.GAME.notifications_list) == 2:
            self.set_back_image_path(PATH_BACKGROUNDS + "office.jpg")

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
                title=get_character_name(character_id=character_id),
                subtitle=self.my_text["talk_subtitle"] if number_dialogs == 1 else
                self.my_text["talk_number"].replace("@", str(number_dialogs)),
                accent_color=COLORS.gold,
                release_function=self.launch_dialog))

        # Shortcuts to the menus where there is something to do
        tasks = get_tasks(GAME=self.GAME)
        for task in tasks:
            scrollview_layout.add_widget(self.create_task_card(task=task))
        if tasks == [] and number_dialogs == 0 and self.next_step == "plan":
            information_card = StackCard(font_ratio=self.font_ratio)
            information_card.add_widget(AutoLabel(
                text=self.my_text["all_good"], font_ratio=self.font_ratio))
            scrollview_layout.add_widget(information_card)

        # Progress of the missions and of the contracts
        list_goals = self.GAME.objectives + self.GAME.contracts
        if list_goals != []:
            goals_card = StackCard(
                font_ratio=self.font_ratio,
                release_function=partial(self.go_to_menu, "objectives"))
            goals_card.add_widget(AutoLabel(
                text=TEXT.objectives["title"],
                font_ratio=self.font_ratio,
                label_font=PATH_TITLE_FONT,
                label_size=FONTS_SIZES.subtitle))
            for goal in list_goals:
                progress = get_goal_progress(GAME=self.GAME, goal=goal)
                goals_card.add_widget(GoalRow(
                    font_ratio=self.font_ratio,
                    text=get_goal_text(goal=goal),
                    progress_text=get_goal_progress_text(GAME=self.GAME, goal=goal),
                    progress=progress / goal["target"],
                    is_done=progress >= goal["target"]))
            scrollview_layout.add_widget(goals_card)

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
            release_function = self.open_dilemma_popup
            image_source = PATH_CHARACTERS_IMAGES + task["character"] + "/neutral.png"
        else:
            release_function = partial(self.go_to_next_screen, task["screen_name"])
            image_source = PATH_ICONS + TASKS_ICONS[task_id] + ".png"

        return TaskCard(
            font_ratio=self.font_ratio,
            image_source=image_source,
            portrait_mode=is_dilemma,
            title=title.replace("@", str(task["number"])),
            subtitle=subtitle.replace("@", str(task["number"])),
            accent_color=COLORS.red if task["is_urgent"] else COLORS.light_blue_olympe,
            release_function=release_function)

    ### Dilemmas ###

    def open_dilemma_popup(self) -> None:
        """
        Display the decision to take, with the consequences of each choice.
        """
        dilemma = DILEMMAS_DICT[self.GAME.dilemma["id"]]
        self.selected_choice = None

        # Character with the question
        introduction = RowLayout(font_ratio=self.font_ratio, spacing=12 * self.font_ratio)
        introduction.add_widget(CharacterButtonWithIcon(
            image_source=PATH_CHARACTERS_IMAGES + dilemma["character"] + "/" + dilemma["image"] + ".png",
            size_hint=(None, None),
            size=(80 * self.font_ratio, 80 * self.font_ratio),
            pos_hint={"top": 1},
            font_ratio=self.font_ratio,
            disable_button=True))
        introduction.add_widget(AutoLabel(
            text=get_dilemma_text(GAME=self.GAME),
            font_ratio=self.font_ratio,
            pos_hint={"top": 1}))

        self.choice_cards = [
            ChoiceCard(
                font_ratio=self.font_ratio,
                title=get_choice_label(GAME=self.GAME, choice_index=index),
                subtitle=get_choice_consequences(GAME=self.GAME, choice=choice),
                is_disabled=not can_afford_choice(GAME=self.GAME, choice=choice),
                release_function=partial(self.select_choice, index))
            for index, choice in enumerate(dilemma["choices"])]

        self.dilemma_popup = self.create_content_popup(
            title=get_character_name(character_id=dilemma["character"]),
            list_widgets=[introduction, *self.choice_cards],
            cancel_button_text=TEXT.general["later"],
            confirm_button_text=TEXT.general["validate"],
            confirm_function=self.validate_dilemma,
            can_confirm=False)

    def select_choice(self, index: int) -> None:
        self.selected_choice = index
        for position, choice_card in enumerate(self.choice_cards):
            choice_card.is_selected = position == index
        self.dilemma_popup.can_confirm = True

    def validate_dilemma(self) -> None:
        text = solve_dilemma(GAME=self.GAME, choice_index=self.selected_choice)
        self.refresh()
        self.create_message_popup(title=TEXT.dilemmas["title"], text=text)

    ### Actions ###

    def launch_main_action(self):
        if self.next_step == "dialog":
            self.launch_dialog()
        elif self.next_step == "dilemma":
            self.open_dilemma_popup()
        elif self.next_step == "plan":
            self.go_to_next_screen(screen_name="planification")
        else:
            self.go_to_next_screen(screen_name="competition_" + self.next_step)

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
