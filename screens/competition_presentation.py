"""
Module to create the competition presentation screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    StringProperty
)
from kivy.clock import Clock

### Local imports ###

from lupa_libraries import (
    OlympeScreen
)
from lupa_libraries.dialog_generator.voices import (
    TalkingText
)
from tools.constants import (
    TEXT,
    SHARED_DATA,
    TALKING_SPEED,
    USER_DATA
)
from tools.path import (
    PATH_BACKGROUNDS
)
from tools.fight import (
    simulate_fight,
    start_fight
)
from tools.sounds import play_effect
from tools import (
    music_mixer
)

#################
### Constants ###
#################

NARRATOR_VOICE = "atlas"

#############
### Class ###
#############


class CompetitionPresentationScreen(OlympeScreen):
    """
    Class to manage the screen of the results presentation of the game.
    """

    can_skip = BooleanProperty(False)
    text = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "stadium.jpg",
            **kw)
        self.talking_text = TalkingText(
            on_update=self.update_label, on_end=self.wait_next_frame)

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        # The presentation can be skipped after the first FIGHT
        self.can_skip = SHARED_DATA.dev_mode or self.GAME.current_edition > 1
        self.is_finished = False

        # Pay the inscriptions and prepare the events
        start_fight(GAME=self.GAME)

        self.dialog_frame_counter = -1
        self.dialog_content_list = TEXT.fight
        self.go_to_next_frame()

    def on_enter(self, *args):
        super().on_enter(*args)

        # Launch the music of the FIGHT
        music_mixer.play("fight", loop=True)
        play_effect("fight_start")

    def go_to_next_frame(self, *args):
        self.dialog_frame_counter += 1

        # End of the presentation
        if self.dialog_frame_counter >= len(self.dialog_content_list):
            self.finish_presentation()
            return
        
        self.frame_text = self.dialog_content_list[self.dialog_frame_counter]

        self.talking_text.start(
            text=self.frame_text,
            voice_id=NARRATOR_VOICE,
            delay=1 / TALKING_SPEED,
            volume=USER_DATA.settings["voice_volume"])

    def update_label(self, number_letters: int):
        self.text = self.frame_text[:number_letters]

    def wait_next_frame(self):
        Clock.schedule_once(self.go_to_next_frame, 0.8)

    def finish_presentation(self):
        # The presentation can be skipped only once
        if self.is_finished:
            return
        self.is_finished = True

        # Stop the text and the voice
        self.talking_text.stop()
        Clock.unschedule(self.go_to_next_frame)

        # Nobody to manage
        if not any(self.GAME.selected_athletes_summer.values()):
            simulate_fight(GAME=self.GAME)

        self.go_to_next_screen(
            screen_name="competition_event" if any(
                self.GAME.selected_athletes_summer.values()) else "competition_results"
        )
