"""
Check that the texts, the dialogs and the assets are consistent.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import re
import unittest

### Local imports ###

import test
from lupa_libraries.dialog_generator.voices import (
    SAMPLE_RATE,
    create_speech,
    get_letter_times,
    has_voice
)
from tools.basic_tools import (
    load_json_file
)
from tools.constants import (
    CHARACTERS_DICT,
    DIALOGS_DICT
)
from tools.data_structures import (
    ACTIVITIES,
    SPORTS
)
from tools.olympe import (
    EVENTS_DICT
)
from tools.path import (
    PATH_TITLE_IMAGES,
    CLOSEST_BACKGROUNDS,
    PATH_BACKGROUNDS,
    PATH_CHARACTERS_IMAGES,
    PATH_LANGUAGE,
    get_background_path
)

#################
### Constants ###
#################

SET_CODES = {
    "[THE_NEW_SPORT]", "[THE_NEW_SPORT_CAPITALIZE]", "[A_NEW_SPORT]",
    "[SKILL_NEW_SPORT]", "[NAME_ATHLETE]"}
DICT_IMAGES = {"journalist": "ariane", "phil_coach": "phil"}

#################
### Functions ###
#################


def get_all_keys(content: dict, prefix: str = "") -> set[str]:
    """
    List recursively the keys of a dictionary.
    """
    set_keys = set()
    for key, value in content.items():
        set_keys.add(prefix + key)
        if isinstance(value, dict):
            set_keys |= get_all_keys(value, prefix=f"{prefix}{key}/")
    return set_keys

###############
### Classes ###
###############


class TestContent(unittest.TestCase):

    def test_same_texts_in_all_languages(self):
        french = load_json_file(PATH_LANGUAGE + "french.json")
        english = load_json_file(PATH_LANGUAGE + "english.json")
        # The names of the difficulties are the keys of this dictionary
        del french["difficulty"], english["difficulty"]
        self.assertEqual(get_all_keys(french), get_all_keys(english))

    def test_same_dialogs_in_all_languages(self):
        french, english = DIALOGS_DICT["french"], DIALOGS_DICT["english"]
        self.assertEqual(set(french), set(english))
        for dialog_id in french:
            with self.subTest(dialog_id=dialog_id):
                self.assertEqual(len(french[dialog_id]), len(english[dialog_id]))
                for frame_fr, frame_en in zip(french[dialog_id], english[dialog_id]):
                    for text in [frame_fr.get("text", ""), frame_en.get("text", "")]:
                        self.assertLessEqual(
                            set(re.findall(r"\[\w+\]", text)), SET_CODES)

    def test_layers_of_the_title_screen_exist(self):
        for name in ("background.jpg", "rays.png", "medal.png", "team.png", "logo.png"):
            self.assertTrue(os.path.exists(PATH_TITLE_IMAGES + name), name)

    def test_all_events_have_a_dialog(self):
        for category, events in EVENTS_DICT.items():
            for event_id in events:
                with self.subTest(category=category, event_id=event_id):
                    self.assertIn(event_id, DIALOGS_DICT["french"])

    def test_assets_of_dialogs_exist(self):
        for dialog_id, list_frames in DIALOGS_DICT["french"].items():
            for frame in list_frames:
                with self.subTest(dialog_id=dialog_id, text=frame.get("text")):
                    background = frame["background"]
                    if background != "sports_complex":
                        name = CLOSEST_BACKGROUNDS.get(background, background)
                        self.assertTrue(
                            os.path.exists(PATH_BACKGROUNDS + name + ".jpg"), background)
                        self.assertTrue(os.path.exists(get_background_path(background)))
                    if "character" in frame:
                        character = frame["character"]
                        self.assertIn(character, CHARACTERS_DICT["french"])
                        folder = DICT_IMAGES.get(character, character)
                        self.assertTrue(os.path.exists(
                            f"{PATH_CHARACTERS_IMAGES}{folder}/neutral.png"))

    def test_voices_of_all_characters(self):
        for characters in CHARACTERS_DICT.values():
            for character_id, character in characters.items():
                self.assertTrue(has_voice(character["voice"]), character_id)
                self.assertEqual(
                    character["voice"], CHARACTERS_DICT["french"][character_id]["voice"])

    def test_only_phil_is_thinking(self):
        for language, dialogs in DIALOGS_DICT.items():
            for dialog_id, list_frames in dialogs.items():
                for frame in list_frames:
                    if "(" in frame.get("text", ""):
                        with self.subTest(language=language, dialog_id=dialog_id):
                            self.assertIn(frame["character"], ["phil", "phil_coach"])
                            self.assertEqual(
                                frame["text"].count("("), frame["text"].count(")"))

    def test_speeches(self):
        # All the dialogs can be said, and the voice does not last longer than the text
        for dialogs in DIALOGS_DICT.values():
            for list_frames in list(dialogs.values())[::8]:
                for frame in list_frames:
                    if "text" not in frame:
                        continue
                    text, delay = frame["text"], 0.03
                    speech = create_speech(
                        text=text, voice_id="phil", expression=frame.get("expression", ""),
                        delay=delay)
                    self.assertEqual(
                        len(speech) > 0, any(letter.isalnum() for letter in text), text)
                    self.assertLess(
                        len(speech) / SAMPLE_RATE, get_letter_times(text, delay)[-1] + 0.4, text)

    def test_sports_and_activities(self):
        texts = load_json_file(PATH_LANGUAGE + "french.json")
        self.assertEqual(set(SPORTS), set(texts["sports"]))
        for sport in SPORTS.values():
            self.assertTrue(os.path.exists(sport.icon))
        for activity in ACTIVITIES.values():
            self.assertIn(activity.category, texts["activity_categories"])


if __name__ == "__main__":
    unittest.main()
