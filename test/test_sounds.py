"""
Check the sound effects, the musics and their transitions.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import unittest
from unittest.mock import patch

### Local imports ###

import test
from lupa_libraries.sound_manager import CrossfadeMusicMixer
from tools import sounds
from tools.basic_tools import load_json_file
from tools.path import (
    CLOSEST_MUSICS,
    PATH_LANGUAGE,
    PATH_MUSICS,
    PATH_SOUND_EFFECTS,
    PATH_SOUNDS
)

#################
### Constants ###
#################

PATH_NEW_MUSICS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "design", "sounds", "musics.json")

###############
### Classes ###
###############


class FakeSound:
    """
    Sound which does not need any loudspeaker.
    """

    def __init__(self, path: str = ""):
        self.path = path
        self.state = "stop"
        self.volume = 1
        self.loop = False
        self.is_loaded = True
        self.number_plays = 0

    def play(self) -> None:
        self.state = "play"
        self.number_plays += 1

    def stop(self) -> None:
        self.state = "stop"

    def unload(self) -> None:
        self.is_loaded = False


class TestMusics(unittest.TestCase):

    def setUp(self):
        self.musics = {name: FakeSound() for name in ("game", "olympe", "fight")}
        self.mixer = CrossfadeMusicMixer(self.musics, volume=0.5, duration=1)

    def test_transition(self):
        self.mixer.play("game", loop=True)
        self.assertEqual(self.musics["game"].volume, 0.5)
        self.mixer.play("olympe", loop=True)
        self.assertFalse(self.mixer.is_playing("game"))
        self.assertTrue(self.mixer.is_playing("olympe"))
        for _ in range(5):
            self.mixer.update_transition(0.1)
        self.assertAlmostEqual(self.musics["game"].volume, 0.25)
        self.assertAlmostEqual(self.musics["olympe"].volume, 0.25)
        for _ in range(6):
            self.mixer.update_transition(0.1)
        self.assertEqual(self.musics["game"].state, "stop")
        self.assertEqual(self.musics["olympe"].volume, 0.5)

    def test_return_during_the_transition(self):
        self.mixer.play("game")
        self.mixer.play("olympe")
        self.mixer.update_transition(0.1)
        self.mixer.play("game")
        for _ in range(12):
            self.mixer.update_transition(0.1)
        # The music has continued instead of beginning again
        self.assertEqual(self.musics["game"].number_plays, 1)
        self.assertEqual(self.musics["game"].volume, 0.5)
        self.assertEqual(self.musics["olympe"].state, "stop")

    def test_volume_and_missing_music(self):
        self.mixer.play("game")
        self.mixer.play("unknown")
        self.assertTrue(self.mixer.is_playing("game"))
        self.mixer.change_volume(0.2)
        self.assertEqual(self.musics["game"].volume, 0.2)
        self.mixer.stop()
        self.assertFalse(self.mixer.is_playing("game"))

    def test_fade_of_the_volume(self):
        self.mixer.play("game")
        self.mixer.fade_volume(0.2)
        self.mixer.update_transition(0.1)
        self.assertAlmostEqual(self.musics["game"].volume, 0.4)
        for _ in range(5):
            self.mixer.update_transition(0.1)
        self.assertAlmostEqual(self.musics["game"].volume, 0.2)
        self.assertFalse(self.mixer.update_transition(0.1))

    def test_musics_of_the_dialogs(self):
        existing = {name.split(".")[0] for name in os.listdir(PATH_MUSICS)}
        new_musics = load_json_file(PATH_NEW_MUSICS)
        self.assertLessEqual(set(CLOSEST_MUSICS.values()), existing)
        used = {"tension"}
        for language in ("french", "english"):
            for dialog_id, frames in load_json_file(
                    f"{PATH_LANGUAGE}dialogs_{language}.json").items():
                for frame in frames:
                    if "music" in frame:
                        used.add(frame["music"])
                        self.assertIn(frame["music"], existing | set(new_musics), dialog_id)
                    if "sound" in frame:
                        self.assertTrue(any(
                            name.startswith(frame["sound"] + ".")
                            for name in os.listdir(PATH_SOUNDS)), dialog_id)
        # All the musics to generate have a place in the game
        self.assertLessEqual(set(new_musics), used)
        self.assertIn("catch_it", used)


class TestEffects(unittest.TestCase):

    def setUp(self):
        sounds.loaded_effects.clear()
        patcher = patch.object(sounds.SoundLoader, "load", side_effect=FakeSound)
        self.load = patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(sounds.loaded_effects.clear)

    def test_files_exist(self):
        names = [name.split(".")[0] for name in os.listdir(PATH_SOUND_EFFECTS)]
        for name in ["click", "back", "popup", "refused", "fight_start", "crowd", "score",
                     "injury", "victory", "defeat", "medal_gold", "medal_silver", "medal_bronze",
                     *sounds.REPORT_EFFECTS.values()]:
            self.assertIn(name, names)

    def test_old_effects_are_unloaded(self):
        list_sounds = []
        for name in map(str, range(sounds.MAX_LOADED_EFFECTS + 1)):
            sounds.play_effect(name)
            list_sounds.append(sounds.loaded_effects[name])
        self.assertEqual(len(sounds.loaded_effects), sounds.MAX_LOADED_EFFECTS)
        self.assertFalse(list_sounds[0].is_loaded)
        self.assertTrue(list_sounds[1].is_loaded)
        sounds.play_effect("1")
        self.assertEqual(list_sounds[1].number_plays, 2)

    def test_report(self):
        sounds.play_report_effect([{"code": "sport_unlocked"}, {"code": "achievement"}])
        self.assertEqual(list(sounds.loaded_effects), ["achievement"])
        sounds.play_report_effect([{"code": "subsidy"}])
        self.assertEqual(len(sounds.loaded_effects), 1)


if __name__ == "__main__":
    unittest.main()
