"""
Check the guides of the first trimesters.
"""

###############
### Imports ###
###############

### Python imports ###

import copy
import os
import re
import unittest
from unittest import mock

### Dependencies ###

from kivy.uix.screenmanager import ScreenManager

### Local imports ###

import test
from lupa_libraries.guide import GuideManager
from lupa_libraries.guide.guide_overlay import (
    get_dark_boxes,
    get_message_y
)
from test.test_features import prepare_game
from tools.basic_tools import load_json_file
from tools.data_structures import EVENTS_DICT, SPORTS, Game, UserData
from tools.guides import (
    EXPLANATIONS,
    FIRST_MEETING,
    MENU_GUIDES,
    PLANNING_GUIDES,
    get_current_guide,
    get_guided_activity,
    get_pending_explanations,
    is_planning_ready
)
from tools.path import PATH_LANGUAGE

#################
### Constants ###
#################

PATH_GUIDE_MANAGER = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "lupa_libraries", "guide", "guide_manager.py")

###############
### Classes ###
###############


class TestGuides(unittest.TestCase):

    def prepare_guide(self, date: tuple[int, int], dialog: str):
        game = prepare_game(number_athletes=1, year=date[0])
        game.trimester = date[1]
        game.notifications_list = []
        game.seen_dialogs.append(dialog)
        return game

    def test_only_the_first_meeting_is_explained(self):
        game = self.prepare_guide(date=(3, 1), dialog="introduction")
        game.notifications_list = [FIRST_MEETING, "hector_sports_activities"]
        self.assertEqual(get_current_guide(GAME=game), "talk")
        game.notifications_list = ["hector_sports_activities"]
        self.assertIsNone(get_current_guide(GAME=game))
        # The planning is explained after the last dialog
        game.notifications_list = []
        game.seen_dialogs.append("hector_sports_activities")
        self.assertEqual(get_current_guide(GAME=game), "training")

    def test_guides_of_each_game(self):
        date, dialog = PLANNING_GUIDES["skills"]["date"], PLANNING_GUIDES["skills"]["dialog"]
        first_game = self.prepare_guide(date=date, dialog=dialog)
        manager = GuideManager()
        manager.GAME, manager.guide_id = first_game, "skills"
        with mock.patch("lupa_libraries.guide.guide_manager.USER_DATA"):
            manager.finish_guide(guide_id="skills")
        first_game = Game(copy.deepcopy(first_game.export_dict()))
        self.assertIsNone(get_current_guide(GAME=first_game))
        # The guides are displayed again in another game
        self.assertEqual(
            get_current_guide(GAME=self.prepare_guide(date=date, dialog=dialog)), "skills")

        # The games already started with an old version do not display them again
        old_game = first_game.export_dict()
        del old_game["finished_guides"]
        data = {
            "settings": {}, "tutorial": {"guides": ["talk", "skills"]}, "game_1": old_game,
            "game_2": {**old_game, "finished_guides": []}}
        with mock.patch("tools.data_structures.load_json_file", return_value=data), \
                mock.patch.object(UserData, "save_changes"):
            user_data = UserData()
        self.assertEqual(user_data.game_1.finished_guides, ["talk", "skills"])
        self.assertEqual(user_data.game_2.finished_guides, [])
        user_data.start_new_game(difficulty="medium")
        self.assertEqual(user_data.game_3.finished_guides, [])

    def test_dates_of_the_dialogs(self):
        self.assertIn(FIRST_MEETING, EVENTS_DICT["story"])
        for guide_id, guide in {**PLANNING_GUIDES, **MENU_GUIDES}.items():
            event = EVENTS_DICT["story"][guide["dialog"]]
            self.assertEqual((event["year"], event["trimester"]), guide["date"], guide_id)

    def test_plannings(self):
        for guide_id, guide in PLANNING_GUIDES.items():
            with self.subTest(guide_id=guide_id):
                game = self.prepare_guide(date=guide["date"], dialog=guide["dialog"])
                self.assertEqual(get_current_guide(GAME=game), guide_id)
                game.finished_guides = [guide_id]
                self.assertIsNone(get_current_guide(GAME=game))
                game.finished_guides = []
                # The characters come first, and an athlete who is hurt cannot follow the guide
                game.notifications_list = ["hector_fatigue"]
                self.assertNotEqual(get_current_guide(GAME=game), guide_id)
                game.notifications_list = []
                game.hurt_athlete(game.team[0], "injury")
                self.assertIsNone(get_current_guide(GAME=game))

    def test_instructions_of_the_plannings(self):
        athlete = prepare_game(number_athletes=1).team[0]
        training = athlete.current_planning[0]
        # The skill advised by Hector in the dialog
        sport_id = next(iter(athlete.sports))
        skill = f"stats_{SPORTS[sport_id].stats[0]}_1"
        self.assertEqual(get_guided_activity(guide_id="skills", athlete=athlete), skill)
        other_skill = next(
            f"stats_{stat}_1" for stat in athlete.stats if stat not in SPORTS[sport_id].stats)
        for guide_id, planning, is_ready in (
                ("training", [training] * 3, True),
                ("skills", [training] * 3, False),
                ("skills", [training, skill, training], False),
                ("skills", [skill] * 3, True),
                ("skills", [other_skill] * 3, False),
                ("job", [training, training, "basic_job"], True),
                ("vacation", ["vacation", training, training], False),
                ("vacation", ["vacation"] * 3, True)):
            athlete.current_planning = planning
            self.assertEqual(
                is_planning_ready(guide_id=guide_id, athlete=athlete), is_ready, planning)

    def test_menus(self):
        for guide_id, guide in MENU_GUIDES.items():
            game = self.prepare_guide(date=guide["date"], dialog=guide["dialog"])
            self.assertEqual(get_current_guide(GAME=game), guide_id)
            # The new menus are shown before the next conversation
            game.notifications_list = ["ariane_reputation"]
            self.assertEqual(
                get_current_guide(GAME=game),
                guide_id if "menu" in guide else None)

    def test_messages_of_all_the_steps(self):
        with open(PATH_GUIDE_MANAGER, encoding="utf-8") as file:
            code = file.read()
        texts = load_json_file(f"{PATH_LANGUAGE}french.json")["guides"]
        self.assertEqual(
            set(texts), set(load_json_file(f"{PATH_LANGUAGE}english.json")["guides"]))
        for message_id in re.findall(r"\], \"(\w+)\"", code):
            self.assertIn(message_id, texts)
        for explanation in EXPLANATIONS.values():
            self.assertLessEqual(set(explanation["steps"]), set(texts))
        for guide_id in ("talk", *PLANNING_GUIDES, "inscription", "sport"):
            self.assertIn(f"{guide_id}_begin", texts)
        for guide_id, guide in PLANNING_GUIDES.items():
            for step in ("end",) if guide["category"] is None else (
                    "end", "month", "category", "confirm"):
                self.assertIn(f"{guide_id}_{step}", texts)
        for guide_id, guide in MENU_GUIDES.items():
            for step in ("menu", "tab") if "tab" in guide else (
                    ("menu",) if "menu" in guide else ("begin", "button")):
                self.assertIn(f"{guide_id}_{step}", texts)


class TestExplanation(unittest.TestCase):

    def prepare_manager(self, screen_name: str, pending_tutorials: list[str]) -> GuideManager:
        """
        Create a manager in a screen of a game whose tutorials have just been unlocked.
        """
        manager = GuideManager()
        manager.GAME = prepare_game()
        manager.GAME.pending_tutorials = list(pending_tutorials)
        manager.screen = mock.Mock(font_ratio=1)
        manager.get_step = lambda: manager.get_step_explanation(screen_name=screen_name)
        patcher = mock.patch("lupa_libraries.guide.guide_manager.USER_DATA")
        patcher.start()
        self.addCleanup(patcher.stop)
        return manager

    def test_touches_during_an_explanation(self):
        manager = self.prepare_manager("schedule", ["fatigue", "injury"])
        manager.overlay = mock.Mock(is_displayed=True)
        manager.overlay.is_allowed.return_value = False
        module = "lupa_libraries.guide.guide_manager."
        with mock.patch(module + "Clock") as clock, \
                mock.patch(module + "Window", mock.Mock(children=[])), \
                mock.patch(module + "get_box", return_value=(0, 0, 1, 1)), \
                mock.patch.object(manager, "find_target", return_value=["box"]):
            clock.get_time.return_value = 10
            manager.update()
            self.assertEqual(manager.message_id, "fatigue_effects")
            # A double touch on the previous button does not hide the explanation
            clock.get_time.return_value = 10.1
            self.assertTrue(manager.filter_touch(None, mock.Mock()))
            self.assertEqual(manager.message_id, "fatigue_effects")
            # The touch closing the explanation does not reach the screen
            clock.get_time.return_value = 11
            self.assertTrue(manager.filter_touch(None, mock.Mock()))
            self.assertEqual(manager.message_id, "fatigue_rest")
            clock.get_time.return_value = 12
            self.assertTrue(manager.filter_touch(None, mock.Mock()))
            # The next explanation waits for the next visit of the screen
            manager.update()
            self.assertEqual(manager.message_id, "")
            self.assertEqual(manager.GAME.pending_tutorials, ["injury"])
            manager.explained_screen = ""
            manager.update()
            self.assertEqual((manager.message_id, manager.character_id), ("injury_risk", "diana"))

    def test_explanations_wait_for_their_target(self):
        manager = self.prepare_manager("schedule", ["competitions"])
        manager.popup = mock.Mock(
            category_buttons={}, all_unlocked_activities=[], selected_category="sports")
        # The competitions are only available in summer
        self.assertEqual(manager.get_step(), ([], ""))
        manager.popup.category_buttons = {"competition": "button"}
        manager.popup.all_unlocked_activities = ["competition_national_cheese-rolling_1"]
        self.assertEqual(manager.get_step(), (["button"], "competitions_category"))
        manager.explained_messages.add("competitions_category")
        self.assertEqual(manager.get_step(), ([], ""))
        manager.popup.selected_category = "competition"
        self.assertEqual(manager.get_step()[1], "competitions_details")
        manager.explained_messages.update(EXPLANATIONS["competitions"]["steps"])
        self.assertEqual(manager.get_step(), ([], ""))
        self.assertEqual(manager.GAME.pending_tutorials, [])

    def test_each_tutorial_is_explained_once(self):
        list_tutorials = [
            tutorial_id for explanation_id, explanation in EXPLANATIONS.items()
            for tutorial_id in explanation.get("tutorials", [explanation_id])]
        self.assertEqual(len(list_tutorials), len(set(list_tutorials)))
        texts = load_json_file(f"{PATH_LANGUAGE}french.json")
        self.assertLessEqual(set(list_tutorials), set(texts["tutorial"]))
        for explanation in EXPLANATIONS.values():
            self.assertLessEqual(len(explanation["steps"]), 4)
            for message_id in explanation["steps"]:
                self.assertLessEqual(len(texts["guides"][message_id].split()), 30, message_id)
        game = prepare_game()
        game.pending_tutorials = ["traits", "recruit"]
        self.assertEqual(get_pending_explanations(GAME=game, place="recruit"), ["recruit"])
        self.assertEqual(get_pending_explanations(GAME=game, place="schedule"), [])

    def test_tutorial_can_be_disabled(self):
        manager = GuideManager()
        screen_manager = mock.Mock(spec=ScreenManager, current="schedule")
        with mock.patch("lupa_libraries.guide.guide_manager.Window") as window, \
                mock.patch("lupa_libraries.guide.guide_manager.USER_DATA") as user_data, \
                mock.patch.object(manager, "update_guide") as update_guide:
            window.children = [screen_manager]
            user_data.settings = {"tutorial": False}
            self.assertEqual(manager.get_step(), ([], ""))
            update_guide.assert_not_called()
            user_data.settings["tutorial"] = True
            manager.get_step()
            update_guide.assert_called_once()

    def test_budget_explained_after_the_job(self):
        manager = GuideManager()
        athlete = prepare_game(number_athletes=1).team[0]
        manager.GAME = mock.Mock(team=[athlete])
        manager.guide_id = "job"
        manager.screen = mock.Mock(folded_dict={athlete.id: [False, mock.Mock()]})
        # The job has to be chosen first
        self.assertEqual(manager.get_step_planning(screen_name="planification")[1], "schedule")
        self.assertFalse(manager.is_explanation)
        athlete.current_planning = ["basic_job", *athlete.current_planning[1:]]
        ids = manager.screen.ids
        self.assertEqual(
            manager.get_step_planning(screen_name="planification"),
            ([ids.money_frame], "job_budget"))
        self.assertTrue(manager.is_explanation)
        manager.explained_messages.add("job_budget")
        self.assertEqual(
            manager.get_step_planning(screen_name="planification"),
            ([ids.validate_button], "job_end"))

    def test_steps_to_choose_an_activity(self):
        manager = GuideManager()
        athlete = prepare_game(number_athletes=1).team[0]
        skill = get_guided_activity(guide_id="skills", athlete=athlete)
        other_skill = next(
            f"stats_{stat}_1" for stat in athlete.stats if f"stats_{stat}_1" != skill)
        groups = {
            activity_id: {"name": activity_id, "options": [(activity_id, "")]}
            for activity_id in (skill, other_skill, "basic_job")}
        popup = mock.Mock(
            athlete=athlete, category_buttons={"stats": "stats", "job": "job"},
            activity_groups=list(groups.values()), activity_buttons={
                activity_id: activity_id for activity_id in groups})
        confirm, confirm_all = popup.ids.confirm_button, popup.ids.confirm_all_button
        for guide_id, category, activity_id, step in (
                ("skills", "sports", skill, (["stats"], "skills_category")),
                ("skills", "stats", other_skill, ([skill], "skills_activity")),
                ("skills", "stats", skill, ([confirm_all], "skills_confirm")),
                ("job", "job", "basic_job", (["basic_job", confirm], "job_confirm"))):
            with self.subTest(step=step[1]):
                manager.guide_id, popup.selected_category = guide_id, category
                popup.get_group.return_value = groups[activity_id]
                self.assertEqual(manager.get_step_popup(popup), step)

    def test_rooms_explained_in_their_menu(self):
        manager = self.prepare_manager("sports_complex", ["sports_complex"])
        manager.screen.room_cards = {}
        ids = manager.screen.ids
        ids.scrollview.height, ids.scrollview_layout.height = 100, 50
        # The cards are not created yet
        self.assertEqual(manager.get_step(), ([], ""))
        manager.screen.room_cards = {
            card_id: mock.Mock() for card_id in ("conference_room", "sports_complex")}
        for message_id, card_id in (
                ("sports_complex_room", "conference_room"),
                ("sports_complex_extension", "sports_complex")):
            self.assertEqual(
                manager.get_step(), ([manager.screen.room_cards[card_id]], message_id))
            manager.explained_messages.add(message_id)
        manager.get_step()
        self.assertEqual(manager.GAME.pending_tutorials, [])
        ids.scrollview.scroll_to.assert_not_called()
        ids.scrollview_layout.height = 200
        manager.find_room(card_id="sports_complex")
        ids.scrollview.scroll_to.assert_called_once()

    def test_sponsors_explained_after_the_purchase(self):
        game = prepare_game(number_athletes=1)
        game.notifications_list = ["ariane_reputation"]
        self.assertIsNone(get_current_guide(GAME=game))
        game.pending_guides = ["sponsors"]
        self.assertEqual(get_current_guide(GAME=game), "sponsors")
        game.finished_guides = ["sponsors"]
        self.assertIsNone(get_current_guide(GAME=game))

        manager = GuideManager()
        manager.guide_id = "sponsors"
        offer, title, item, tab = (mock.Mock() for _ in range(4))
        manager.screen = mock.Mock(offer_cards=[offer, mock.Mock()], offers_card=title)
        with mock.patch.object(manager, "find_menu", return_value=[item]), \
                mock.patch.object(manager, "find_tab", return_value=[tab]), \
                mock.patch.object(manager, "scroll_to"), \
                mock.patch.object(manager, "finish_guide") as finish_guide:
            # The guide begins in the menu of the rooms
            for screen_name, expected in (
                    ("sports_complex", ([item], "sponsors_menu")),
                    ("game", ([item], "sponsors_menu")),
                    ("objectives", ([tab], "sponsors_tab")),
                    ("sponsors", ([offer], "sponsors_offer")),
                    ("sponsors", ([title], "sponsors_number"))):
                self.assertEqual(manager.get_step_sponsors(screen_name=screen_name), expected)
                manager.explained_messages.add(expected[1])
            finish_guide.assert_not_called()
            manager.get_step_sponsors(screen_name="sponsors")
            finish_guide.assert_called_once_with(guide_id="sponsors")

    def test_missions_explained_in_their_menu(self):
        manager = GuideManager()
        manager.GAME = prepare_game()
        manager.guide_id = "objectives"
        card, item = mock.Mock(), mock.Mock()
        manager.screen = mock.Mock()
        manager.screen.ids.scrollview_layout.children = [mock.Mock(), card]
        with mock.patch.object(manager, "find_menu", return_value=[item]), \
                mock.patch.object(manager, "finish_guide") as finish_guide:
            self.assertEqual(manager.get_step_game(), ([item], "objectives_menu"))
            for widget, message_id in (
                    (card, "objectives_missions"), (item, "objectives_rewards")):
                self.assertEqual(
                    manager.get_step_menu(screen_name="objectives"), ([widget], message_id))
                self.assertTrue(manager.is_explanation)
                finish_guide.assert_not_called()
                manager.explained_messages.add(message_id)
            self.assertEqual(manager.get_step_menu(screen_name="objectives"), ([], ""))
            finish_guide.assert_called_once_with(guide_id="objectives")


class TestOverlay(unittest.TestCase):

    def test_everything_is_dark_except_the_holes(self):
        holes = [(10, 10, 40, 30), (50, 20, 90, 60)]
        boxes = get_dark_boxes(holes=holes, width=100, height=100)
        for x in range(1, 100, 4):
            for y in range(1, 100, 4):
                number = sum(
                    left < x < right and bottom < y < top for left, bottom, right, top in boxes)
                is_hole = any(
                    left < x < right and bottom < y < top for left, bottom, right, top in holes)
                self.assertEqual(number, 0 if is_hole else 1, (x, y))

    def test_message_does_not_hide_the_button(self):
        for hole in ((0, 0, 100, 60), (0, 300, 100, 340), (0, 740, 100, 800)):
            y = get_message_y(holes=[hole], message_height=100, height=800, gap=10)
            self.assertTrue(y >= hole[3] or y + 100 <= hole[1])
            self.assertTrue(0 <= y <= 700)


if __name__ == "__main__":
    unittest.main()
