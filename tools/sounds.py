"""
Module to play the sound effects of the interface and of the FIGHT.
"""

###############
### Imports ###
###############

### Python imports ###

import os

### Kivy imports ###

from kivy.core.audio import (
    Sound,
    SoundLoader
)

### Local imports ###

from tools.path import (
    PATH_SOUND_EFFECTS
)

#################
### Constants ###
#################

# The phones can only keep a few sounds ready at the same time
MAX_LOADED_EFFECTS = 8

# Sound of each event of the report of the trimester, from the most to the least important
REPORT_EFFECTS = {
    "achievement": "achievement",
    "objectives_all_done": "objective",
    "objective_done": "objective",
    "contract_done": "objective",
    "sport_unlocked": "objective",
    "first_sport_unlocked": "objective"
}

#################
### Functions ###
#################

# Sounds already loaded, the last ones being the most recently played
loaded_effects: dict[str, Sound] = {}


def play_effect(name: str) -> None:
    """
    Play a sound effect with the volume chosen in the settings.

    Parameters
    ----------
    name : str
        Name of the file, without its extension. Nothing is played if it is empty.
    """
    # The user data need the widgets, which need this module
    from tools.constants import USER_DATA
    volume = USER_DATA.settings["sound_volume"]
    if name == "" or volume == 0:
        return

    sound = loaded_effects.pop(name, None)
    if sound is None:
        sound = SoundLoader.load(os.path.join(PATH_SOUND_EFFECTS, name + ".wav"))
        if sound is None:
            return
    loaded_effects[name] = sound
    if len(loaded_effects) > MAX_LOADED_EFFECTS:
        oldest_sound = loaded_effects.pop(next(iter(loaded_effects)))
        oldest_sound.stop()
        oldest_sound.unload()

    if sound.state == "play":
        sound.stop()
    sound.volume = volume
    sound.play()


def play_report_effect(report: list[dict]) -> None:
    """
    Play the sound of the most important event of a report, if there is one.
    """
    codes = [event["code"] for event in report]
    for code, name in REPORT_EFFECTS.items():
        if code in codes:
            play_effect(name)
            return
