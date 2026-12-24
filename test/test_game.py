"""
Play automatically several years to check the rules of the game.
"""

###############
### Imports ###
###############

### Python imports ###

import json
import random as rd
import unittest

### Local imports ###

import test
from tools.constants import (
    USER_DATA
)
from tools.data_structures import (
    Game
)
from tools.fight import (
    finish_fight,
    simulate_fight
)
from tools.olympe import (
    finish_dialog,
    generate_and_add_first_athlete,
    get_events_dict,
    launch_new_phase
)

#################
### Functions ###
#################


def start_game(difficulty: str) -> Game:
    """
    Start a new game after the introduction.
    """
    USER_DATA.game_1 = None
    USER_DATA.start_new_game(difficulty=difficulty)
    game = USER_DATA.game_1
    finish_dialog(GAME=game, dialog_code="introduction")
    return game


def read_dialogs(game: Game) -> None:
    """
    Read all the dialogs available, as in the game screen.
    """
    while game.notifications_list != []:
        dialog_id = game.notifications_list[0]
        effects = get_events_dict(dialog_code=dialog_id).get("effects", {})
        if "first_athlete" in effects and game.team == []:
            generate_and_add_first_athlete(GAME=game, main_sport=game.first_sport)
        finish_dialog(GAME=game, dialog_code=dialog_id)


def play_trimester(game: Game) -> None:
    """
    Play one trimester, and register all the possible athletes to the FIGHT.
    """
    read_dialogs(game=game)
    if game.get_main_action() == "plan":
        launch_new_phase(GAME=game)
        return
    for sport_id in game.unlocked_sports:
        for athlete in game.team:
            if sport_id in athlete.sports and game.can_select_athlete(
                    athlete=athlete, sport_id=sport_id)["can_select"]:
                game.select_unselect_athlete(
                    athlete_id=athlete.id, sport_id=sport_id)
    simulate_fight(GAME=game)
    finish_fight(GAME=game)

###############
### Classes ###
###############


class TestGame(unittest.TestCase):

    def test_first_fight_gives_a_medal(self):
        for seed, difficulty in enumerate(["easy", "medium", "difficult"]):
            with self.subTest(difficulty=difficulty):
                rd.seed(seed)
                game = start_game(difficulty=difficulty)
                while game.year < 5:
                    play_trimester(game=game)
                self.assertGreaterEqual(len(game.medals), 1)
                self.assertIn("medals", game.unlocked_menus)

    def test_save_and_reload(self):
        rd.seed(0)
        game = start_game(difficulty="easy")
        for _ in range(40):
            play_trimester(game=game)
            exported_game = game.export_dict()
            loaded_game = Game(json.loads(json.dumps(exported_game)))
            self.assertEqual(
                json.dumps(loaded_game.export_dict()), json.dumps(exported_game))

    def test_time_before_fight(self):
        game = start_game(difficulty="easy")
        for year, trimester, expected in [(3, 1, 6), (4, 2, 1), (4, 3, 0), (4, 4, 15), (5, 1, 14)]:
            game.year, game.trimester = year, trimester
            self.assertEqual(game.get_number_trimesters_before_fight(), expected)
            self.assertEqual(game.get_main_action() != "plan", expected == 0)

    def test_official_sports_need_their_room(self):
        game = start_game(difficulty="easy")
        self.assertFalse(game.can_unlock_official_sports())
        game.sports_complex.current_level = 3
        game.buy_sports_complex(room_id="sports_3_room")
        self.assertTrue(game.can_unlock_official_sports())


if __name__ == "__main__":
    unittest.main()
