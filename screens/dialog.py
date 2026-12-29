"""
Module to create the dialog screen.
"""

###############
### Imports ###
###############

### Python imports ###

import copy
from collections.abc import Callable
from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty
)

### Local imports ###

from lupa_libraries import (
    ChoiceCard,
    OlympeScreen,
    OlympeAthletePopup
)
from tools.constants import (
    DIALOGS_DICT,
    CHARACTERS_DICT,
    TEXT,
    TALKING_SPEED_DICT,
    SHARED_DATA,
    USER_DATA,
    TALKING_SPEED
)
from tools.path import (
    PATH_CHARACTERS_IMAGES,
    get_background_path
)
from tools.graphics import (
    COLOR_THOUGHT,
    DIALOG_SIZES
)
from lupa_libraries.dialog_generator.dialog_layout import (
    DialogLayout
)
from tools import (
    sound_mixer,
    music_mixer
)
from tools.data_structures import (
    Athlete,
    Sport,
    SPORTS
)
from tools.dilemmas import (
    DILEMMAS_DICT,
    can_afford_choice,
    get_choice_help,
    get_choice_label,
    solve_dilemma
)
from tools.olympe import (
    finish_dialog,
    get_events_dict
)

#################
### Constants ###
#################

# The instructions are only displayed during this dialog
FIRST_DIALOG = "introduction"

#############
### Class ###
#############


class DialogScreen(OlympeScreen):
    """
    Class to manage the screen of dialogs of the game.
    """

    dialog_code = ""
    name_athlete = ""
    can_skip = BooleanProperty(False)
    # Whether the user has to take a decision at the end of the dialog
    is_dilemma = False

    def reload_kwargs(self, dict_kwargs):
        self.dialog_code = dict_kwargs["dialog_code"]
        next_screen = dict_kwargs["next_screen"]
        next_dict_kwargs = dict_kwargs["next_dict_kwargs"]
        self.name_athlete = dict_kwargs.get("name_athlete", "")
        self.is_dilemma = dict_kwargs.get("is_dilemma", False)

        if self.is_dilemma:
            self.on_dialog_end = self.open_dilemma_popup
        else:
            self.on_dialog_end = partial(
                self.dialog_end_function,
                self.dialog_code,
                next_screen,
                next_dict_kwargs
            )

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        self.start_dialog()

    def start_dialog(self) -> None:
        """
        Load the current dialog and display its first frame.
        """
        # The dialogs already seen during another game can be skipped
        self.can_skip = SHARED_DATA.dev_mode or \
            self.dialog_code in USER_DATA.seen_dialogs

        # Reset the variables and start the dialog
        self.dialog_frame_counter = -1
        # The original content must not be modified, since it depends on the game
        self.dialog_content_list = copy.deepcopy(
            DIALOGS_DICT[TEXT.language][self.dialog_code])
        # Some frames comment the progress of the first athlete
        if self.GAME.get_first_athlete_progress() == {}:
            self.dialog_content_list = [
                frame for frame in self.dialog_content_list
                if not frame.get("requires_progress", False)]
        self.post_treat_dialog_text()

        dialog_layout: DialogLayout = self.ids.dialog_layout
        dialog_layout.text_ratio = DIALOG_SIZES[USER_DATA.settings["dialog_size"]]
        dialog_layout.reload(
            talking_speed=TALKING_SPEED,
            on_dialog_end=self.on_dialog_end,
            color_thought=COLOR_THOUGHT,
            path_character_images=PATH_CHARACTERS_IMAGES,
            character_dict=CHARACTERS_DICT[TEXT.language],
            dialog_content_list=self.dialog_content_list,
            talking_speed_dict=TALKING_SPEED_DICT,
            sound_mixer=sound_mixer,
            music_mixer=music_mixer,
            voice_volume=USER_DATA.settings["voice_volume"],
            hint_text=TEXT.general["touch_to_continue"]
            if self.dialog_code == FIRST_DIALOG else ""
        )

    def on_touch_down(self, touch) -> bool:
        """
        Continue the dialog with a touch anywhere on the screen.
        """
        if self.can_skip and self.ids.skip_dialog_button.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        if not touch.is_mouse_scrolling:
            self.ids.dialog_layout.pass_current_frame()
        return True

    def on_leave(self, *args):
        super().on_leave(*args)
        self.ids.dialog_layout.stop_scrolling()
        self.ids.dialog_layout.hide_end_of_text()
        music_mixer.fade_volume(music_mixer.default_volume)

    def post_treat_dialog_text(self):
        """
        Replace the codes between brackets by their true value in all the frames.
        """
        first_sport_text = TEXT.sports[self.GAME.first_sport]
        the_name: str = first_sport_text["the_name"]
        first_sport: Sport = SPORTS[self.GAME.first_sport]
        dict_codes = {
            "[THE_NEW_SPORT]": the_name,
            "[THE_NEW_SPORT_CAPITALIZE]": the_name[0].upper() + the_name[1:],
            "[A_NEW_SPORT]": first_sport_text["a_name"],
            "[SKILL_NEW_SPORT]": TEXT.stats[first_sport.stats[0]].lower(),
            "[THE_LAST_SPORT]": TEXT.sports[self.GAME.unlocked_sports[-1]]["the_name"],
            "[NAME_ATHLETE]": self.name_athlete
        }

        # First sport of the second level, and the two sports it is made of
        for sport_id in self.GAME.unlocked_sports:
            sport: Sport = SPORTS[sport_id]
            if sport.category == 2:
                dict_codes["[THE_SPORT_LEVEL_2]"] = TEXT.sports[sport_id]["the_name"]
                for index, origin_id in enumerate(sport.requirements, start=1):
                    dict_codes[f"[THE_ORIGIN_{index}]"] = TEXT.sports[origin_id]["the_name"]
                break

        for frame in self.dialog_content_list:
            if "text" in frame:
                for code, value in dict_codes.items():
                    frame["text"] = frame["text"].replace(code, value)

    def dialog_end_function(self, dialog_code, next_screen, next_dict_kwargs):

        finish_dialog(GAME=self.GAME, dialog_code=dialog_code)

        # Launch the credits after the last dialog of the story
        ending = get_events_dict(
            dialog_code=dialog_code).get("effects", {}).get("ending")
        if ending is not None:
            next_screen = "credits"
            next_dict_kwargs = {"mode": ending}

        self.go_to_next_screen(
            screen_name=next_screen,
            current_dict_kwargs={
                "dialog_code": dialog_code,
                "next_screen": next_screen,
                "next_dict_kwargs": next_dict_kwargs},
            next_dict_kwargs=next_dict_kwargs
        )

    ### Dilemmas ###

    def open_dilemma_popup(self) -> None:
        """
        Display the choices of the dilemma, whose consequences are revealed later.
        """
        self.selected_choice = None
        self.choice_cards = [
            ChoiceCard(
                font_ratio=self.font_ratio,
                title=get_choice_label(GAME=self.GAME, choice_index=index),
                subtitle=get_choice_help(GAME=self.GAME, choice=choice),
                is_disabled=not can_afford_choice(GAME=self.GAME, choice=choice),
                release_function=partial(self.select_choice, index))
            for index, choice in enumerate(DILEMMAS_DICT[self.GAME.dilemma["id"]]["choices"])]

        self.dilemma_popup = self.create_content_popup(
            title=TEXT.dilemmas["choose"],
            list_widgets=self.choice_cards,
            popup_height=0.45,
            cancel_button_text=TEXT.general["later"],
            cancel_function=partial(self.go_to_next_screen, "game"),
            confirm_button_text=TEXT.general["validate"],
            confirm_function=self.validate_dilemma,
            can_confirm=False)

    def select_choice(self, index: int) -> None:
        self.selected_choice = index
        for position, choice_card in enumerate(self.choice_cards):
            choice_card.is_selected = position == index
        self.dilemma_popup.can_confirm = True

    def validate_dilemma(self) -> None:
        """
        Apply the choice and play the dialog telling its consequences.
        """
        previous_team = list(self.GAME.team)
        self.dialog_code, effects_text = solve_dilemma(
            GAME=self.GAME, choice_index=self.selected_choice)
        self.is_dilemma = False
        self.on_dialog_end = partial(self.finish_dilemma, effects_text)
        # Show the profile of the athlete who has just joined the team, once the dialog is finished
        new_athlete = next(
            (athlete for athlete in self.GAME.team if athlete not in previous_team), None)
        if new_athlete is not None:
            self.on_dialog_end = partial(
                self.create_athlete_popup, new_athlete, self.on_dialog_end)
        self.start_dialog()

    def finish_dilemma(self, effects_text: str) -> None:
        self.go_to_next_screen(
            screen_name="game", next_dict_kwargs={"dilemma_effects": effects_text})

    def set_background(self, background: str):
        """
        Set the background of the screen to the given image.

        Parameters
        ----------
        background : str
            Name of the background to set.

        Returns
        -------
        """

        if background == "sports_complex":
            path_background = self.GAME.get_background_image()
        else:
            path_background = get_background_path(background)

        self.set_back_image_path(path_background)

    def skip_dialog(self):
        self.ids.dialog_layout.stop_scrolling()
        sound_mixer.stop()
        self.ids.dialog_layout.on_dialog_end()

    def create_first_athlete_popup(self):
        self.create_athlete_popup(
            athlete=self.GAME.team[0], confirm_function=self.ids.dialog_layout.go_to_next_frame)

    def create_progress_popup(self):
        """
        Display the profile of the first athlete, with the points won during the last trimester.
        """
        athlete = self.GAME.get_first_athlete()
        gains = self.GAME.get_first_athlete_progress()
        # The new points are added to the previous ones by the widgets
        skills_dict = {
            skill_id: {**skill, "points": skill["points"] - gains.get(skill_id, 0)}
            for skill_id, skill in athlete.get_skills(
                main_sport=athlete.get_main_sport(
                    list_sports=self.GAME.unlocked_sports)).items()}
        self.create_athlete_popup(
            athlete=athlete, confirm_function=self.ids.dialog_layout.go_to_next_frame,
            title_skills=TEXT.general["trimester_progress"], skills_dict=skills_dict,
            gain_skills_dict=gains)

    def create_athlete_popup(
            self, athlete: Athlete, confirm_function: Callable, **kwargs) -> None:
        """
        Display the profile of a new athlete of the team.

        Parameters
        ----------
        athlete : Athlete
            Athlete to display.
        confirm_function : Callable
            Function called once the popup is closed.
        **kwargs
            Properties of the popup to replace.
        """
        popup = OlympeAthletePopup(**{
            "font_ratio": self.font_ratio,
            "title": athlete.full_name,
            "image": athlete.image,
            "age": TEXT.general["age"].replace("@", str(athlete.age)),
            "salary": athlete.salary,
            "title_skills": TEXT.general["skills"],
            "skills_dict": athlete.get_skills(
                main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports)),
            "confirm_function": confirm_function,
            **kwargs
        })
        popup.open()
