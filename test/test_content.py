"""
Check that the texts, the dialogs and the assets are consistent.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

### Dependencies ###

from PIL import (
    Image,
    ImageChops,
    ImageStat
)

### Local imports ###

import test
from design.create_room_thumbnails import (
    create_thumbnail,
    get_images
)
from lupa_libraries.dialog_generator.voices import (
    SAMPLE_RATE,
    create_speech,
    get_letter_times,
    has_voice
)
from tools.basic_tools import (
    load_json_file,
    restore_json_file,
    save_json_file
)
from tools.constants import (
    CHARACTERS_DICT,
    DIALOGS_DICT
)
from tools.data_structures import (
    ACTIVITIES,
    MAX_XP,
    REWARD_COMPETITION,
    SPORTS,
    compute_xp_gain,
    convert_points_to_tier_rank
)
from tools.olympe import (
    EVENTS_DICT
)
from tools.path import (
    CLOSEST_BACKGROUNDS,
    PATH_BACKGROUNDS,
    PATH_THUMBNAILS,
    PATH_CHARACTERS_IMAGES,
    PATH_LANGUAGE,
    get_background_path
)

#################
### Constants ###
#################

SET_CODES = {
    "[THE_LAST_SPORT]", "[THE_NEW_SPORT]", "[THE_NEW_SPORT_CAPITALIZE]", "[A_NEW_SPORT]",
    "[SKILL_NEW_SPORT]", "[NAME_ATHLETE]", "[THE_SPORT_LEVEL_2]", "[THE_ORIGIN_1]",
    "[THE_ORIGIN_2]"}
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


class TestSaves(unittest.TestCase):

    def test_damaged_file_is_restored(self):
        with tempfile.TemporaryDirectory() as folder:
            path, backup = f"{folder}/data.json", f"{folder}/data_backup.json"
            # Nothing to restore during the first launch
            self.assertFalse(restore_json_file(file_path=path, backup_path=backup))
            save_json_file(path, {"money": 1})
            self.assertTrue(restore_json_file(file_path=path, backup_path=backup))
            # The application is closed in the middle of a save: the file is still complete
            with mock.patch("tools.basic_tools.json.json.dump", side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                save_json_file(path, {"money": 2})
            self.assertEqual(load_json_file(path), {"money": 1})
            # The backup replaces a file damaged by an older version
            for content in ("", '{"money": '):
                Path(path).write_text(content, encoding="utf-8")
                self.assertTrue(restore_json_file(file_path=path, backup_path=backup))
                self.assertEqual(load_json_file(path), {"money": 1})


class TestContent(unittest.TestCase):

    def test_same_texts_in_all_languages(self):
        french = load_json_file(PATH_LANGUAGE + "french.json")
        english = load_json_file(PATH_LANGUAGE + "english.json")
        # The names of the difficulties are the keys of this dictionary
        del french["difficulty"], english["difficulty"]
        self.assertEqual(get_all_keys(french), get_all_keys(english))

    def test_ranks_and_rewards_written_in_the_texts(self):
        words = {"french": "rang", "english": "rank"}
        dialogs = {"french": "60 000 elys", "english": "60,000 elys"}
        self.assertEqual(max(REWARD_COMPETITION["world"][1].values()), 60000)
        for language, word in words.items():
            activities = load_json_file(PATH_LANGUAGE + language + ".json")["activities"]
            for level in range(1, 5):
                # First rank with an effect, then first rank without any effect
                is_useful = [compute_xp_gain(
                    current_xp=points, fatigue=0, factor=1, learning_rate=1,
                    level_activity=level) > 0 for points in range(MAX_XP)]
                limits = [points for points in range(1, MAX_XP)
                          if is_useful[points] != is_useful[points - 1]]
                ranks = [convert_points_to_tier_rank(points)[0] for points in limits]
                for activity_id in (f"sports_training_{level}", f"stats_strength_{level}"):
                    self.assertEqual(
                        re.findall(word + " ([A-S])", activities[activity_id]["description"]),
                        ranks)
            self.assertIn(dialogs[language], str(DIALOGS_DICT[language]["hector_competitions"]))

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

    def test_characters_enter_at_the_same_time_in_all_languages(self):
        for dialog_id, list_frames in DIALOGS_DICT["french"].items():
            with self.subTest(dialog_id=dialog_id):
                entrances = [frame.get("enters", False) for frame in list_frames]
                self.assertEqual(entrances, [
                    frame.get("enters", False) for frame in DIALOGS_DICT["english"][dialog_id]])
                # Phil is always already here
                for frame in list_frames:
                    if frame.get("enters", False):
                        self.assertNotIn(frame["character"], ("phil", "phil_coach"))

    def test_all_events_have_a_dialog(self):
        for category, events in EVENTS_DICT.items():
            for event_id in events:
                with self.subTest(category=category, event_id=event_id):
                    self.assertIn(event_id, DIALOGS_DICT["french"])

    def test_new_job_of_ariane_is_a_surprise(self):
        for dialogs in DIALOGS_DICT.values():
            lines = [
                frame for frame in dialogs["ariane_interviews"]
                if frame["character"] == "ariane"]
            index = next(
                index for index, frame in enumerate(lines) if "Elysia News" in frame["text"])
            for position, frame in enumerate(lines):
                self.assertEqual(
                    frame.get("mystery", [False, False]), [False, position <= index])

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

    def test_thumbnails_of_rooms(self):
        """
        Launch design/create_room_thumbnails.py if a background has changed.
        """
        for name, path in get_images().items():
            path_thumbnail = PATH_THUMBNAILS + name + ".jpg"
            self.assertTrue(os.path.exists(path_thumbnail), name)
            with Image.open(path_thumbnail) as image:
                difference = ImageChops.difference(image, create_thumbnail(path=path))
            self.assertLess(max(ImageStat.Stat(difference).mean), 10, name)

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
