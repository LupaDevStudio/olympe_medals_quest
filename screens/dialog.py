"""
Module to create the dialog screen.
"""

###############
### Imports ###
###############

### Python imports ###

import copy
import os
from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty
)

### Local imports ###

from lupa_libraries import (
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
    PATH_BACKGROUNDS,
    PATH_CHARACTERS_IMAGES
)
from tools.graphics import (
    COLOR_THOUGHT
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
from tools.olympe import (
    finish_dialog,
    get_events_dict
)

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

    def reload_kwargs(self, dict_kwargs):
        self.dialog_code = dict_kwargs["dialog_code"]
        next_screen = dict_kwargs["next_screen"]
        next_dict_kwargs = dict_kwargs["next_dict_kwargs"]
        self.name_athlete = dict_kwargs.get("name_athlete", "")

        self.on_dialog_end = partial(
            self.dialog_end_function,
            self.dialog_code,
            next_screen,
            next_dict_kwargs
        )

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        # The dialogs already seen during another game can be skipped
        self.can_skip = SHARED_DATA.dev_mode or \
            self.dialog_code in USER_DATA.seen_dialogs

        # Reset the variables and start the dialog
        self.dialog_frame_counter = -1
        # The original content must not be modified, since it depends on the game
        self.dialog_content_list = copy.deepcopy(
            DIALOGS_DICT[TEXT.language][self.dialog_code])
        self.post_treat_dialog_text()

        dialog_layout: DialogLayout = self.ids.dialog_layout
        dialog_layout.reload(
            talking_speed=TALKING_SPEED,
            on_dialog_end=self.on_dialog_end,
            color_thought=COLOR_THOUGHT,
            path_character_images=PATH_CHARACTERS_IMAGES,
            character_dict=CHARACTERS_DICT[TEXT.language],
            dialog_content_list=self.dialog_content_list,
            talking_speed_dict=TALKING_SPEED_DICT,
            sound_mixer=sound_mixer,
            music_mixer=music_mixer
        )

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
            "[NAME_ATHLETE]": self.name_athlete
        }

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
            path_background = PATH_BACKGROUNDS + f"{background}.jpg"
            if not os.path.exists(path_background):
                path_background = PATH_BACKGROUNDS + f"{background}.png"

        self.set_back_image_path(path_background)

    def skip_dialog(self):
        self.ids.dialog_layout.stop_scrolling()
        sound_mixer.stop()
        music_mixer.change_volume(music_mixer.default_volume)
        self.ids.dialog_layout.on_dialog_end()

    def create_first_athlete_popup(self):
        first_athlete: Athlete = self.GAME.team[0]
        popup = OlympeAthletePopup(
            font_ratio=self.font_ratio,
            title=first_athlete.full_name,
            path_background=self.back_image_path,
            image=first_athlete.image,
            age=TEXT.general["age"].replace("@", str(first_athlete.age)),
            salary=first_athlete.salary,
            title_skills=TEXT.general["skills"],
            skills_dict=first_athlete.get_skills(),
            confirm_function=self.ids.dialog_layout.go_to_next_frame
        )
        popup.open()
