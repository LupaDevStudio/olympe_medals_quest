"""
Module to create the home screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    StringProperty,
    ListProperty,
    NumericProperty
)

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    StatBar
)
from tools.path import (
    PATH_BACKGROUNDS
)
from tools.constants import (
    __version__,
    TEXT,
    USER_DATA,
    SHARED_DATA,
    SCREEN_TITLE_ICON,
    SCREEN_BACK_ARROW,
    DICT_LANGUAGE_CODE_TO_NAME,
    DICT_LANGUAGE_NAME_TO_CODE
)
from tools.graphics import (
    COLORS,
    DIALOG_SIZES,
    SKILL_HEIGHT,
    MARGIN
)
from tools import (
    sound_mixer,
    music_mixer
)

#############
### Class ###
#############


class SettingsScreen(OlympeScreen):
    """
    Class to manage the settings screen of the game.
    """

    dict_type_screen = {
        SCREEN_TITLE_ICON : "settings",
        SCREEN_BACK_ARROW : "home"
    }

    ### Language ###

    language_label = StringProperty()
    current_language_label = StringProperty()
    list_languages = ListProperty()

    ### Configuration ###

    configuration_label = StringProperty()
    music_label = StringProperty()
    music_level = NumericProperty(round(USER_DATA.settings["music_volume"]*10))
    sound_effects_label = StringProperty()
    sound_effects_level = NumericProperty(round(USER_DATA.settings["sound_volume"]*10))
    voices_label = StringProperty()
    voices_level = NumericProperty(round(USER_DATA.settings["voice_volume"]*10))
    list_bars = []
    version_label = StringProperty(f"Version {__version__}")
    dev_mode = BooleanProperty(False)

    ### Tutorial ###

    tutorial_label = StringProperty()
    see_tutorial_label = StringProperty()
    # Ids and texts of the options, and current one
    tutorial_options = ListProperty([])
    tutorial_mode = StringProperty("on" if USER_DATA.settings["tutorial"] else "off")

    ### Dialogs ###

    dialogs_label = StringProperty()
    dialog_preview_label = StringProperty()
    dialog_options = ListProperty([])
    dialog_size = StringProperty(USER_DATA.settings["dialog_size"])
    # Multiplier of the size of the preview
    dialog_ratio = NumericProperty(DIALOG_SIZES[USER_DATA.settings["dialog_size"]])

    ### Credits ###

    credits_label = StringProperty()
    see_credits_label = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "office.jpg",
            **kw)
        
        self.dev_mode = SHARED_DATA.dev_mode
        self.list_languages = sorted(list(DICT_LANGUAGE_NAME_TO_CODE.keys()))

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.settings

        self.language_label = my_text["language"]
        self.current_language_label = DICT_LANGUAGE_CODE_TO_NAME[TEXT.language]
        self.configuration_label = my_text["configuration"]
        self.music_label = my_text["music"]
        self.sound_effects_label = my_text["sound_effects"]
        self.voices_label = my_text["voices"]
        self.tutorial_label = my_text["tutorial"]
        self.see_tutorial_label = my_text["see_tutorial"]
        self.tutorial_options = [
            (mode, my_text[f"tutorial_{mode}"]) for mode in ("on", "off")]
        self.dialogs_label = my_text["dialogs"]
        self.dialog_preview_label = my_text["dialog_preview"]
        self.dialog_options = [(size, my_text[f"dialog_{size}"]) for size in DIALOG_SIZES]
        self.credits_label = my_text["credits"]
        self.see_credits_label = my_text["see_credits"]

    def on_enter(self, *args):
        super().on_enter(*args)

        self.build_configuration_bars()

    def build_configuration_bars(self):
        list_content = [
            {
                "y": self.ids.music_minus_button.y,
                "level": self.music_level
            },
            {
                "y": self.ids.sound_effects_minus_button.y,
                "level": self.sound_effects_level
            },
            {
                "y": self.ids.voices_minus_button.y,
                "level": self.voices_level
            }
        ]
        offset_x = self.ids.music_minus_button.x + self.ids.music_minus_button.width
        width = (self.ids.music_plus_button.x - offset_x - 2*MARGIN*self.font_ratio)/10
        small_margin = width / 2
        width = width - small_margin

        for dict_content in list_content:
            y_pos = dict_content["y"]
            level = dict_content["level"]
            for i in range(0, 10):
                if (i+1) <= level:
                    color = COLORS.white
                else:
                    color = COLORS.track
                current_bar = StatBar(
                    y=y_pos,
                    x=offset_x+i*width+self.font_ratio*MARGIN+i*small_margin,
                    size_hint=(None, None),
                    height=SKILL_HEIGHT*self.font_ratio,
                    width=width*4,
                    color=color,
                    font_ratio=self.font_ratio
                )
                self.list_bars.append(current_bar)
                self.add_widget(current_bar)

    def rebuild_configuration_bars(self):
        # Update the volume of the music and sounds effects
        music_mixer.change_volume(USER_DATA.settings["music_volume"])
        music_mixer.default_volume = USER_DATA.settings["music_volume"]
        music_mixer.volume = USER_DATA.settings["music_volume"]
        sound_mixer.volume = USER_DATA.settings["sound_volume"]
        sound_mixer.change_volume(USER_DATA.settings["sound_volume"])

        # Remove the bars
        for widget in self.list_bars:
            self.remove_widget(widget)

        # Build the bars
        self.build_configuration_bars()

    def change_language(self, name_language: str):
        # Get the code of the selected language
        code_language: str = DICT_LANGUAGE_NAME_TO_CODE[name_language]

        # Change the language and save it
        TEXT.change_language(code_language)
        USER_DATA.settings["language"] = code_language
        USER_DATA.save_changes()

        # Update the labels of the screen
        self.reload_language()

    def reduce_music(self):
        self.music_level -= 1
        USER_DATA.settings["music_volume"] = self.music_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()

    def increase_music(self):
        self.music_level += 1
        USER_DATA.settings["music_volume"] = self.music_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()

    def reduce_sound_effects(self):
        self.sound_effects_level -= 1
        USER_DATA.settings["sound_volume"] = self.sound_effects_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()

    def increase_sound_effects(self):
        self.sound_effects_level += 1
        USER_DATA.settings["sound_volume"] = self.sound_effects_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()

    def launch_credits(self):
        self.go_to_next_screen(screen_name="credits", next_dict_kwargs={"mode": "normal"})

    def change_tutorial_mode(self, mode: str) -> None:
        """
        Display or hide the guides and the explanations during all the games.
        """
        self.tutorial_mode = mode
        USER_DATA.settings["tutorial"] = mode == "on"
        USER_DATA.save_changes()

    def change_dialog_size(self, size: str) -> None:
        """
        Change the size of the texts in all the dialogs.
        """
        self.dialog_size = size
        self.dialog_ratio = DIALOG_SIZES[size]
        USER_DATA.settings["dialog_size"] = size
        USER_DATA.save_changes()

    def launch_tutorial(self):
        self.go_to_next_screen(screen_name="tutorial")

    def switch_to_god_mode(self):
        # Only for the developers
        if SHARED_DATA.dev_mode:
            SHARED_DATA.set_god_mode(god_mode=not SHARED_DATA.god_mode)

    def reduce_voices(self):
        self.voices_level -= 1
        USER_DATA.settings["voice_volume"] = self.voices_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()

    def increase_voices(self):
        self.voices_level += 1
        USER_DATA.settings["voice_volume"] = self.voices_level/10
        USER_DATA.save_changes()
        self.rebuild_configuration_bars()
