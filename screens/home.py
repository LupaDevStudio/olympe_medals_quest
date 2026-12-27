"""
Module to create the home screen.
"""

###############
### Imports ###
###############

### Python imports ###

import os

### Kivy imports ###

from kivy.animation import Animation
from kivy.properties import (
    NumericProperty,
    StringProperty
)

### Local imports ###

from lupa_libraries import (
    OlympeScreen
)
from tools.path import (
    PATH_TITLE_ILLUSTRATION,
    get_background_path
)
from tools.constants import (
    TEXT,
    USER_DATA,
    DICT_LANGUAGE_NAME_TO_CODE,
    DICT_LANGUAGE_CODE_TO_NAME
)
from tools import (
    music_mixer
)

#############
### Class ###
#############


class HomeScreen(OlympeScreen):
    """
    Class to manage the home screen of the game.
    """

    # The illustration is generated with ComfyUI, see design/image_generation
    has_illustration = False
    play_label = StringProperty()
    logo_scale = NumericProperty(1)

    def __init__(self, **kw):
        self.has_illustration = os.path.exists(PATH_TITLE_ILLUSTRATION)
        super().__init__(
            back_image_path=PATH_TITLE_ILLUSTRATION if self.has_illustration else
            get_background_path("elysia_island"),
            **kw)

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)

        # The logo appears with a small bounce
        Animation.cancel_all(self, "logo_scale")
        self.logo_scale = 0.6
        Animation(logo_scale=1, duration=0.7, transition="out_back").start(self)

        # Launch automatically the game the first time
        if USER_DATA.game_1 is None and USER_DATA.game_2 is None and USER_DATA.game_3 is None:
            # Choose the language
            self.create_spinner_popup(
                code="choose_language",
                default_value=DICT_LANGUAGE_CODE_TO_NAME[TEXT.language],
                values=list(DICT_LANGUAGE_NAME_TO_CODE.keys()),
                confirm_function=self.change_language_and_go_to_save)

        # Launch the music of the game title
        elif not music_mixer.is_playing("game_title"):
            music_mixer.play("game_title", loop=True)

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.home
        self.play_label = my_text["play"]

    def change_language_and_go_to_save(self, name_language: str, *args):
        # Get the code of the selected language
        code_language: str = DICT_LANGUAGE_NAME_TO_CODE[name_language]

        # Change the language and save it
        TEXT.change_language(code_language)
        USER_DATA.settings["language"] = code_language
        USER_DATA.save_changes()
        self.go_to_save()

    def go_to_save(self):
        self.go_to_next_screen(
            screen_name="save"
        )

    def go_to_settings(self):
        self.go_to_next_screen(screen_name="settings")

    def go_to_achievements(self):
        self.go_to_next_screen(screen_name="achievements")

    def press_back(self) -> bool:
        # The application is closed from the title screen
        return False
