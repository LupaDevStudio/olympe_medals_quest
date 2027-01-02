"""
Check the rules of the events of the FIGHT, the goals, the dilemmas and the plannings.
"""

###############
### Imports ###
###############

### Python imports ###

import copy
import json
import os
import random as rd
import re
import unittest
from collections.abc import Callable
from functools import partial
from unittest import mock

### Local imports ###

import test
from lupa_libraries import OlympeScreen
from screens.athlete import AthleteScreen
from screens.planification import PlanificationScreen
from screens.schedule import ScheduleScreen
from tools.competitions import (
    estimate_competition,
    get_competition_ranking,
    get_displayed_ranking,
    get_competition_text,
    get_favourite
)
from tools.constants import (
    DIALOGS_DICT,
    TEXT,
    USER_DATA
)
from tools.data_structures import (
    LEARNING_RATE_DOUBLE_FLAME,
    LEARNING_RATE_FLAME,
    MAX_TITLES,
    MAX_XP,
    RANKS_TRAININGS,
    get_rank_limits,
    PRICE_FIGHT_SELECTION,
    Athlete,
    COUNTRIES_STRENGTH,
    COUNTRY_NAME,
    MAX_PRESTIGE,
    PRESTIGE_MEDALS,
    RATIO_FAVOURITE,
    CompetitionActivity,
    Game,
    Medal,
    Room,
    ACTIVITIES,
    EVENTS_DICT,
    OLD_MAX_XP,
    RANKS,
    compute_xp_gain,
    convert_points_to_tier_rank,
    REWARD_FIGHT,
    START_LOBBYING,
    ROOMS_EVOLUTION_DICT,
    TRIMESTER_COMPETITIONS,
    SPORTS,
    WEIGHT_SPORT_PERFORMANCE,
    WEIGHT_STATS_PERFORMANCE,
    generate_learning_rates,
    TRAITS
)
from tools.dilemmas import (
    DILEMMAS_DICT,
    add_talented_recruit,
    begin_dilemma,
    choose_dilemma,
    check_dilemma_conditions,
    get_choice_help,
    get_choice_label,
    get_dilemma_dialog,
    get_probability_dilemma,
    solve_dilemma
)
from tools.fight import (
    PRICE_SCOUTING,
    NUMBER_ROUNDS,
    RISKY,
    count_special_results,
    estimate_probabilities,
    finish_fight,
    get_next_event,
    get_ranking,
    get_rivals,
    is_fight_finished,
    play_round,
    prepare_rivals,
    scout_sport,
    select_best_athletes,
    simulate_fight,
    start_fight
)
from tools.goals import (
    SPONSORS_DICT,
    SPONSORS_DICT,
    add_reward,
    begin_sponsors,
    check_goals,
    claim_rewards,
    generate_goal,
    get_contracts_warnings,
    get_reward_text,
    get_goal_text,
    get_goal_value,
    generate_sponsor_offers,
    sign_contract,
    update_contracts,
    update_objectives,
    update_podium_goals,
    is_goal_available
)
from tools.navigation import (
    get_navigation_menus,
    get_tab_badges,
    get_waiting_character,
    get_waiting_character_name,
    is_menu_unlocked,
    must_choose_sport,
    get_tasks
)
from tools.olympe import (
    DIALOGS_DILEMMAS,
    add_immediate_notifications,
    delete_portrait,
    finish_dialog,
    get_known_tutorials,
    generate_and_add_first_athlete,
    get_activity_effects_text,
    get_injury_label,
    is_story_event_possible,
    generate_rival,
    generate_age,
    generate_athlete,
    get_potential_text,
    get_trait_description,
    get_report_text,
    get_activity_name_or_description,
    get_achievements_progress,
    get_unlocked_achievements,
    get_default_group,
    get_default_option,
    group_activities,
    get_rewards_text,
    launch_new_phase,
    raise_salaries,
    update_achievements,
    update_notifications
)
from tools.plannings import (
    MAX_PLANNING_TEMPLATES,
    get_care_planning,
    TEMPLATES_DICT,
    apply_template,
    delete_template,
    get_athletes_from_group,
    get_available_activities,
    get_group_templates,
    get_groups,
    get_planning_from_template,
    get_unlocked_templates,
    save_template
)
from tools.sorting import (
    filter_athletes,
    get_sports_of_athletes,
    sort_athletes
)
from test.test_game import (
    start_game
)

#################
### Constants ###
#################

LEARNING_RATES = [1, LEARNING_RATE_FLAME, LEARNING_RATE_DOUBLE_FLAME]

#################
### Functions ###
#################


def prepare_game(number_athletes: int = 4, year: int = 7) -> Game:
    """
    Create a game with a full team, after the beginning of the story.
    """
    game = start_game(difficulty="medium")
    game.team = [
        generate_athlete(GAME=game, main_sport=game.first_sport, max_level=0.4)
        for _ in range(number_athletes)]
    game.year, game.trimester = year, 2
    game.money = 200000
    game.unlocked_menus = ["team", "recruit", "sports_complex", "sports_menu"]
    game.unlocked_characters += ["narcisse", "ariane", "diana", "theresa"]
    game.unlocked_modes += ["reputation"]
    game.unlocked_activities = [
        "sports_1_training_1", "sports_1_training_2", "stats_strength_1", "stats_speed_1",
        "stats_technique_1", "stats_precision_1", "stats_charm_1", "vacation", "basic_job",
        "interview", "competition_national_1"]
    return game

###############
### Classes ###
###############


class TestFight(unittest.TestCase):

    def test_event_can_be_resumed(self):
        rd.seed(1)
        game = prepare_game(year=8)
        game.trimester = 3
        sport_id = game.first_sport
        game.selected_athletes_summer[sport_id] = [athlete.id for athlete in game.team[:2]]
        start_fight(GAME=game)
        self.assertEqual(game.money, 180000)
        for number_round in range(NUMBER_ROUNDS):
            self.assertEqual(get_next_event(GAME=game), sport_id)
            play_round(GAME=game, sport_id=sport_id, tactics={game.team[0].id: RISKY})
            ranking = get_ranking(GAME=game, sport_id=sport_id)
            self.assertEqual(len(ranking), 10)
            # The application is closed and opened between two rounds
            game = Game(json.loads(json.dumps(game.export_dict())))
            self.assertEqual(
                [athlete.id for athlete, _ in get_ranking(GAME=game, sport_id=sport_id)],
                [athlete.id for athlete, _ in ranking])
            self.assertEqual(is_fight_finished(GAME=game), number_round == NUMBER_ROUNDS - 1)
        # Starting again must not make the user pay twice
        start_fight(GAME=game)
        self.assertEqual(game.money, 180000)
        finish_fight(GAME=game)
        self.assertEqual((game.fight_state, game.fight_results, game.countries), ({}, {}, {}))
        self.assertEqual((game.year, game.trimester), (8, 4))

    def test_money_of_the_medals_is_announced(self):
        rd.seed(1)
        game = prepare_game(year=8)
        game.trimester = 3
        sport_id, athlete = game.first_sport, game.team[0]
        game.selected_athletes_summer[sport_id] = [athlete.id]
        simulate_fight(GAME=game)
        game.fight_results[sport_id].remove(athlete.id)
        game.fight_results[sport_id].insert(0, athlete.id)
        finish_fight(GAME=game)
        self.assertEqual(game.trimester_report[0], {
            "code": "fight_rewards",
            "parameters": {"NUMBER": 1, "MONEY": REWARD_FIGHT[1]["gold"]}})
        self.assertIn(
            TEXT.format_number(REWARD_FIGHT[1]["gold"]), get_rewards_text(category_sport=1))

    def test_other_athletes_are_supporters_during_the_fight(self):
        rd.seed(2)
        game = prepare_game(year=8)
        game.trimester = 3
        game.money = 100000
        for athlete, activity_id in zip(game.team, ["basic_job", "massage", "massage"]):
            athlete.current_planning = [activity_id] * 3
        plannings = [athlete.current_planning for athlete in game.team]
        list_states = [
            (athlete.fatigue, athlete.injury_risk, str(athlete.stats)) for athlete in game.team]
        expected_money = game.money - game.total_salaries
        game.go_to_next_trimester(is_fight=True)
        self.assertEqual((game.year, game.trimester), (8, 4))

        # Neither progress nor expense, except the salaries
        self.assertEqual(game.money, expected_money)
        self.assertEqual(game.first_performers, {})
        for athlete, planning, state in zip(game.team, plannings, list_states):
            if not athlete.is_hurt:
                self.assertEqual(
                    (athlete.fatigue, athlete.injury_risk, str(athlete.stats)), state)
                # They find their planning again
                self.assertEqual(athlete.current_planning, planning)

    def test_medals_attract_better_rivals(self):
        game = prepare_game(year=8)
        sport_id, other_sport_id = list(SPORTS)[:2]
        game.medals = []
        self.assertEqual(game.get_prestige_factor(sport_id=sport_id), 1)

        # Every medal counts, but only the best one of each edition
        factors = []
        for type_medal in ("bronze", "silver", "gold"):
            game.win_medal(sport_id=sport_id, edition=1, type=type_medal, athlete_id="")
            factors.append(game.get_prestige_factor(sport_id=sport_id))
        self.assertEqual(
            factors, [1 + PRESTIGE_MEDALS[medal] for medal in ("bronze", "silver", "gold")])
        self.assertEqual(game.get_prestige_factor(sport_id=other_sport_id), 1)

        # The level of the rivals is limited, then goes down when Elysia stops winning
        for edition in range(2, 9):
            game.win_medal(sport_id=sport_id, edition=edition, type="gold", athlete_id="")
        game.year = 36
        self.assertAlmostEqual(game.get_prestige_factor(sport_id=sport_id), 1 + MAX_PRESTIGE)
        game.year += 8
        self.assertLess(game.get_prestige_factor(sport_id=sport_id), 1 + MAX_PRESTIGE)
        game.year += 40
        self.assertEqual(game.get_prestige_factor(sport_id=sport_id), 1)

    def test_first_fight_is_believable(self):
        """
        The first FIGHT always gives a medal, without any sudden change in the ranking.
        """
        for seed in range(40):
            rd.seed(seed)
            game = prepare_game(number_athletes=1, year=4)
            game.trimester = 3
            sport_id = game.first_sport
            athlete = game.team[0]
            # Even an athlete who has almost never been trained
            if seed % 2 == 0:
                athlete.sports[sport_id]["points"] = 5
            if game.selected_athletes_summer[sport_id] == []:
                game.select_unselect_athlete(athlete_id=athlete.id, sport_id=sport_id)
            start_fight(GAME=game)
            positions = []
            for _ in range(3):
                play_round(
                    GAME=game, sport_id=sport_id,
                    tactics={athlete.id: rd.choice(["careful", "balanced", "risky"])})
                ranking = get_ranking(GAME=game, sport_id=sport_id)
                positions.append(1 + [rival.id for rival, _ in ranking].index(athlete.id))
            self.assertLessEqual(positions[0], 5)
            self.assertLessEqual(positions[1], 4)
            self.assertLessEqual(positions[2], 3)

    def test_champions_come_back(self):
        rd.seed(2)
        game = prepare_game(year=8)
        sport_id = game.first_sport
        game.trimester = 3
        simulate_fight(GAME=game)
        finish_fight(GAME=game)
        champions = game.champions[sport_id]
        self.assertGreaterEqual(len(champions), 1)
        self.assertEqual(champions[0]["medals"][0]["edition"], 2)
        game.year, game.trimester = 12, 3
        prepare_rivals(GAME=game)
        rivals_ids = [rival.id for rival in get_rivals(GAME=game, sport_id=sport_id)]
        for champion in champions:
            self.assertIn(champion["athlete"]["id"], rivals_ids)

    def test_champions_of_the_first_fight_can_be_beaten(self):
        rd.seed(2)
        list_gold = []
        for _ in range(10):
            game = prepare_game(year=4)
            sport_id = game.first_sport
            game.trimester = 3
            simulate_fight(GAME=game)
            finish_fight(GAME=game)
            game.year, game.trimester = 8, 3
            prepare_rivals(GAME=game)
            # Best level that can be reached in the first sports complex
            athlete = game.team[0]
            athlete.trait, athlete.fatigue = "", 0
            max_points = get_rank_limits(*RANKS_TRAININGS[1])[1]
            athlete.sports[sport_id]["points"] = max_points
            for stat in SPORTS[sport_id].stats:
                athlete.stats[stat]["points"] = max_points
            list_gold.append(estimate_probabilities(
                GAME=game, sport_id=sport_id, athlete=athlete)[1])
        self.assertGreater(sum(list_gold) / len(list_gold), 0.6)

    def test_scouting(self):
        game = prepare_game(year=8)
        game.trimester = 3
        prepare_rivals(GAME=game)
        # Narcisse studies the rivals
        game.seen_dialogs = []
        scout_sport(GAME=game, sport_id=game.first_sport)
        self.assertEqual(game.scouted_sports, [])
        finish_dialog(GAME=game, dialog_code="narcisse_scouting")
        self.assertIn("scouting", game.pending_tutorials)
        for price in PRICE_SCOUTING.values():
            self.assertIn(TEXT.format_number(price), TEXT.tutorial["scouting"]["text"])
        scout_sport(GAME=game, sport_id=game.first_sport)
        scout_sport(GAME=game, sport_id=game.first_sport)
        self.assertEqual(game.money, 197000)
        medal, gold = estimate_probabilities(
            GAME=game, sport_id=game.first_sport, athlete=game.team[0])
        self.assertTrue(0 <= gold <= medal <= 1)

    def test_no_tactic_is_always_the_best(self):
        """
        The risky tactic must not be much better than the others on average.
        """
        rd.seed(3)
        totals = {"careful": 0, "balanced": 0, "risky": 0}
        for tactic in totals:
            for _ in range(150):
                game = prepare_game(number_athletes=1, year=8)
                athlete: Athlete = game.team[0]
                athlete.trait = ""
                for skill in list(athlete.stats.values()) + list(athlete.sports.values()):
                    skill["points"] = 35
                sport_id = game.first_sport
                game.selected_athletes_summer[sport_id] = [athlete.id]
                start_fight(GAME=game)
                for _ in range(NUMBER_ROUNDS):
                    play_round(GAME=game, sport_id=sport_id, tactics={athlete.id: tactic})
                totals[tactic] += dict(
                    (other.id, points) for other, points in
                    get_ranking(GAME=game, sport_id=sport_id))[athlete.id]
        self.assertLess(max(totals.values()) / min(totals.values()), 1.06)


class TestGoals(unittest.TestCase):

    def test_all_the_athletes_are_adults(self):
        rd.seed(8)
        self.assertGreaterEqual(min(generate_age() for _ in range(2000)), 18)
        game = prepare_game()
        for _ in range(20):
            generate_and_add_first_athlete(GAME=game, main_sport=game.first_sport)
        self.assertGreaterEqual(min(athlete.age for athlete in game.team), 18)
        # The candidates of the old saves
        athlete = generate_athlete(GAME=game)
        athlete.age = 16
        game.recrutable_athletes = [athlete]
        game = Game(json.loads(json.dumps(game.export_dict())))
        self.assertEqual(game.recrutable_athletes[0].age, 18)

    def test_sorts_and_filters_of_the_athletes(self):
        rd.seed(12)
        game = prepare_game(number_athletes=5)
        candidates = [generate_athlete(GAME=game) for _ in range(12)]
        list_sports = game.unlocked_sports
        for language in ("french", "english"):
            TEXT.change_language(language)
            for texts in (TEXT.team["sort"], TEXT.recruit["sort"]):
                self.assertEqual(len(set(texts.values())), len(texts))
                for order in texts:
                    result = sort_athletes(
                        list_athletes=candidates, order=order, list_sports=list_sports)
                    self.assertCountEqual(result, candidates)

        def get_values(order: str, function: Callable) -> list:
            return [function(athlete) for athlete in sort_athletes(
                list_athletes=candidates, order=order, list_sports=list_sports)]

        prices = get_values("price", lambda athlete: athlete.recruit_price)
        self.assertEqual(prices, sorted(prices))
        salaries = get_values("salary", lambda athlete: athlete.salary)
        self.assertEqual(salaries, sorted(salaries, reverse=True))
        reputations = get_values("reputation", lambda athlete: athlete.reputation)
        self.assertEqual(reputations, sorted(reputations, reverse=True))
        # Each sport is in one block
        sports = get_values(
            "sport", lambda athlete: athlete.get_main_sport(list_sports=list_sports))
        self.assertEqual(
            sum(a != b for a, b in zip(sports, sports[1:])), len(set(sports)) - 1)

        for sport_id in get_sports_of_athletes(list_athletes=candidates):
            athletes = filter_athletes(list_athletes=candidates, sport_id=sport_id)
            self.assertNotEqual(athletes, [])
            self.assertTrue(all(sport_id in athlete.sports for athlete in athletes))
        self.assertEqual(filter_athletes(list_athletes=candidates, sport_id=""), candidates)

    def test_portrait_of_the_medals_is_never_hurt(self):
        athlete = prepare_game().team[0]
        portrait = athlete.get_image()
        self.addCleanup(delete_portrait, athlete)
        self.assertIn("normal", portrait)
        athlete.make_unavailable(type_injury="injury_sprain", time_absent=2)
        self.assertIn("hurt", athlete.image)
        self.assertEqual(athlete.get_image(), portrait)

    def test_objectives(self):
        rd.seed(4)
        game = prepare_game()
        finish_dialog(GAME=game, dialog_code="olympe_missions")
        self.assertEqual(len(game.objectives), 3)
        self.assertEqual(game.objectives[0]["type"], "medals")
        game.objectives[0]["baseline"] = -10
        money = game.money
        update_objectives(GAME=game)
        update_objectives(GAME=game)
        self.assertTrue(game.objectives[0]["done"])
        # The reward waits for the user, even if the game is closed
        self.assertEqual(game.money, money)
        self.assertEqual(game.trimester_report, [])
        game = Game(json.loads(json.dumps(game.export_dict())))
        self.assertEqual(len(game.pending_rewards), 1)
        self.assertEqual(
            get_reward_text(reward=game.pending_rewards[0]),
            get_goal_text(goal=game.objectives[0]))
        self.assertIn("rewards", [task["id"] for task in get_tasks(GAME=game)])
        # It is given only once
        self.assertEqual(claim_rewards(GAME=game), 15000)
        self.assertEqual(claim_rewards(GAME=game), 0)
        check_goals(GAME=game)
        self.assertEqual((game.money, game.pending_rewards), (money + 15000, []))
        # There is a bonus when all of them are accomplished
        for objective in game.objectives:
            objective["target"] = -1
            objective["baseline"] = 0
        check_goals(GAME=game)
        self.assertEqual(len(game.pending_rewards), 3)
        tasks = {task["id"]: task for task in get_tasks(GAME=game)}
        self.assertEqual(tasks["rewards"]["number"], 2)
        self.assertEqual(
            get_reward_text(reward=game.pending_rewards[-1]), TEXT.objectives["all_missions"])
        # New missions are given after the FIGHT
        previous_objectives = game.objectives
        game.year, game.trimester = 8, 4
        update_objectives(GAME=game)
        self.assertIsNot(game.objectives, previous_objectives)
        self.assertEqual(game.objectives_edition, 3)
        # The rewards which have not been taken are not lost
        self.assertEqual(claim_rewards(GAME=game), 60000)

    def test_contracts(self):
        rd.seed(5)
        game = prepare_game()
        game.sports_complex.rooms_bought["conference_room"] = Room(
            {"id": "conference_room", "current_level": 2})
        begin_sponsors(GAME=game)
        self.assertGreaterEqual(len(game.sponsor_offers), 2)
        first_offer, second_offer = game.sponsor_offers[:2]
        sign_contract(GAME=game, offer=first_offer)
        sign_contract(GAME=game, offer=second_offer)
        money = game.money
        self.assertEqual(money, 200000 + first_offer["advance"] + second_offer["advance"])
        first_offer["baseline"] = -10**6
        second_offer["target"] = 10**6
        second_offer["deadline"] = game.date
        update_contracts(GAME=game)
        self.assertEqual(game.contracts, [])
        self.assertEqual(
            game.money, money - second_offer["penalty"])
        self.assertIn(
            SPONSORS_DICT[first_offer["sponsor"]]["name"],
            get_reward_text(reward=game.pending_rewards[0]))
        self.assertEqual(claim_rewards(GAME=game), first_offer["bonus"])

    def test_sponsors_come_after_the_extension_of_their_room(self):
        game = prepare_game(year=10)
        game.sports_complex.current_level = 2
        room = Room({"id": "conference_room", "current_level": 1})
        game.sports_complex.rooms_bought["conference_room"] = room
        game.sponsor_offers, game.pending_tutorials = [], []
        finish_dialog(GAME=game, dialog_code="narcisse_sponsors")
        game.trimester = 1
        update_contracts(GAME=game)
        self.assertEqual((game.sponsor_offers, game.pending_tutorials), ([], []))
        self.assertFalse(is_menu_unlocked(GAME=game, screen_name="sponsors"))

        game.money = 10**6
        game.buy_sports_complex(room_id="conference_room")
        begin_sponsors(GAME=game)
        self.assertNotEqual(game.sponsor_offers, [])
        # They are presented by a guide, instead of a popup
        self.assertEqual((game.pending_guides, game.pending_tutorials), (["sponsors"], []))
        self.assertEqual(Game(game.export_dict()).pending_guides, ["sponsors"])
        self.assertTrue(is_menu_unlocked(GAME=game, screen_name="sponsors"))

        # The contracts signed too early in the old saves can still be fulfilled
        sign_contract(GAME=game, offer=game.sponsor_offers[0])
        room.current_level = 1
        game = Game(game.export_dict())
        self.assertEqual((len(game.contracts), game.sponsor_offers), (1, []))
        self.assertTrue(is_menu_unlocked(GAME=game, screen_name="sponsors"))
        game.contracts = []
        self.assertFalse(is_menu_unlocked(GAME=game, screen_name="sponsors"))
        # The offers begin again with the extension
        game.buy_sports_complex(room_id="conference_room")
        begin_sponsors(GAME=game)
        self.assertNotEqual(game.sponsor_offers, [])

    def test_missions_and_sponsors_are_separated(self):
        rd.seed(5)
        game = prepare_game()
        game.pending_tutorials, game.sponsor_offers = [], []
        self.assertFalse(is_menu_unlocked(GAME=game, screen_name="sponsors"))
        game.sports_complex.rooms_bought["conference_room"] = Room(
            {"id": "conference_room", "current_level": 2})
        self.assertTrue(is_menu_unlocked(GAME=game, screen_name="sponsors"))

        goal = {"type": "podiums", "target": 1}
        add_reward(GAME=game, money=10, goal=goal, sponsor="mcduck")
        # The shortcut opens the tab with the rewards
        self.assertEqual(get_tab_badges(GAME=game), {"objectives": 0, "sponsors": 1})
        tasks = {task["id"]: task for task in get_tasks(GAME=game)}
        self.assertEqual(tasks["rewards"]["screen_name"], "sponsors")
        add_reward(GAME=game, money=5, goal=goal)
        add_reward(GAME=game, money=2)
        self.assertEqual(get_tab_badges(GAME=game), {"objectives": 1, "sponsors": 1})
        tasks = {task["id"]: task for task in get_tasks(GAME=game)}
        self.assertEqual(tasks["rewards"]["screen_name"], "objectives")
        self.assertEqual(get_navigation_menus(GAME=game).get("objectives", 2), 2)

        # Each tab only gives its own rewards
        self.assertEqual(claim_rewards(GAME=game, from_sponsors=False), 7)
        self.assertEqual(get_tab_badges(GAME=game), {"objectives": 0, "sponsors": 1})
        self.assertEqual(claim_rewards(GAME=game, from_sponsors=True), 10)
        self.assertEqual(game.pending_rewards, [])

    def test_goals_are_not_already_reached(self):
        rd.seed(6)
        for _ in range(30):
            game = prepare_game(number_athletes=rd.randint(1, 5))
            update_objectives(GAME=game)
            generate_sponsor_offers(GAME=game)
            for goal in game.objectives + game.sponsor_offers:
                self.assertLess(
                    get_goal_value(GAME=game, type_goal=goal["type"]) - goal["baseline"],
                    goal["target"], goal)

    def test_goal_of_the_sports_complex(self):
        game = prepare_game(year=12)
        game.seen_dialogs = []
        self.assertFalse(is_goal_available(GAME=game, type_goal="complex_level"))
        game.seen_dialogs = ["simon_sports_complex"]
        game.sports_complex.current_level = 2
        self.assertTrue(is_goal_available(GAME=game, type_goal="complex_level"))

        # The missions of the old saves, which could be impossible, are replaced
        game.objectives = [{"type": "rooms", "target": 6, "baseline": 3, "done": False}]
        game.objectives_edition = game.current_edition
        update_objectives(GAME=game)
        objective = game.objectives[0]
        self.assertEqual((objective["type"], objective["target"]), ("complex_level", 3))
        self.assertIn("3", get_goal_text(goal=objective))
        game.sports_complex.current_level = 3
        update_objectives(GAME=game)
        self.assertTrue(objective["done"])

        # Nothing is asked once the complex or the reputation is at its maximum
        game.sports_complex.current_level = 5
        self.assertFalse(is_goal_available(GAME=game, type_goal="complex_level"))
        game.unlocked_activities.append("interview")
        game.team[0].reputation = 940
        self.assertFalse(is_goal_available(GAME=game, type_goal="reputation"))

    def test_main_sport_and_useful_skills(self):
        game = prepare_game()
        athlete = game.team[0]
        first, second = [
            sport_id for sport_id, sport in SPORTS.items() if len(sport.stats) == 2][:2]
        athlete.sports = {
            first: {"points": 20, "learning_rate": 1}, second: {"points": 60, "learning_rate": 1}}
        self.assertEqual(athlete.get_main_sport(list_sports=[first, second]), second)
        # The sports which are not accepted at the FIGHT are only used if there is nothing else
        self.assertEqual(athlete.get_main_sport(list_sports=[first]), first)
        self.assertEqual(athlete.get_main_sport(list_sports=[]), second)

        # The widgets display the last skill at the top
        skills = list(athlete.get_skills(main_sport=second))[::-1]
        self.assertEqual(skills[:3], [second, *SPORTS[second].stats])
        self.assertEqual(sorted(skills), sorted(athlete.get_skills()))
        athlete.sports = {}
        self.assertEqual(athlete.get_main_sport(list_sports=[first]), "")

    def test_warning_depends_on_the_displayed_probability(self):
        athlete = prepare_game().team[0]
        athlete.trait = ""
        # A tired athlete is more likely to be injured than a rested one with a higher risk
        self.assertFalse(athlete.is_injury_likely(injury_risk=0.5, fatigue=0))
        self.assertTrue(athlete.is_injury_likely(injury_risk=0.45, fatigue=0.9))

    def test_tutorials_do_not_reveal_the_story(self):
        game = prepare_game()
        game.seen_dialogs = ["introduction", "hector_sports_activities", "hector_fatigue"]
        game.objectives, game.counters, game.ending = [], {}, ""
        self.assertEqual(get_known_tutorials(list_games=[game]), ["planning", "fatigue"])
        self.assertEqual(get_known_tutorials(list_games=[]), [])

        # All of them can be read at the end
        game.seen_dialogs = [
            dialog_id for events in EVENTS_DICT.values() for dialog_id in events]
        game.objectives, game.counters = [{}], {"sponsors": 1, "event": 1}
        game.ending = "olympe"
        self.assertEqual(get_known_tutorials(list_games=[game]), list(TEXT.tutorial))

    def test_explanations_of_the_skills(self):
        # The numbers written in the explanations are the real ones
        text = TEXT.guides["skills_performance"] + TEXT.guides["skills_flames"]
        self.assertTrue(all(
            word in TEXT.tutorial["skills"]["text"] for word in re.findall(r"[\d.,]*\d", text)))
        for ratio in (WEIGHT_SPORT_PERFORMANCE, WEIGHT_STATS_PERFORMANCE):
            self.assertIn(f"{round(100 * ratio)}{TEXT.percent_unit}", text)
        self.assertEqual({generate_learning_rates() for _ in range(500)}, set(LEARNING_RATES))
        for learning_rate in LEARNING_RATES[1:]:
            self.assertRegex(text, str(learning_rate).replace(".", "[.,]") + " ")

        # No point below the rank D in the skills of the new sport
        athlete = prepare_game().team[0]
        activity = next(
            activity for activity_id, activity in ACTIVITIES.items()
            if activity_id.startswith("start_new_sport_"))
        for points, expected_points in ((39, 0), (40, 8)):
            for stat in athlete.stats:
                athlete.stats[stat]["points"] = points
            self.assertEqual(
                activity.get_dict_new_sport(athlete=athlete)["points"], expected_points)

    def test_texts_of_goals(self):
        for sponsor in SPONSORS_DICT.values():
            for type_goal in sponsor["goals"]:
                self.assertIn(type_goal, TEXT.goals)


class TestDilemmas(unittest.TestCase):

    def test_all_choices(self):
        rd.seed(7)
        for dilemma_id, dilemma in DILEMMAS_DICT.items():
            self.assertEqual(
                len(dilemma["choices"]), len(TEXT.dilemmas[dilemma_id]["choices"]))
            self.assertIn(get_dilemma_dialog(dilemma_id=dilemma_id), DIALOGS_DICT["french"])
            for index, choice in enumerate(dilemma["choices"]):
                has_failure = get_dilemma_dialog(
                    dilemma_id=dilemma_id, choice_index=index, is_success=False
                ) in DIALOGS_DICT["french"]
                self.assertEqual("probability" in choice, has_failure)
                # Obtain both the success and the failure
                for _ in range(8):
                    game = prepare_game()
                    game.team[0].gender = "male"
                    begin_dilemma(GAME=game, dilemma_id=dilemma_id)
                    # Only the price is known before the decision, but everything is told after
                    help_text = get_choice_help(GAME=game, choice=choice)
                    is_paid = "probability" not in choice and \
                        choice["effects"].get("money", 0) < 0
                    self.assertEqual(help_text.startswith(
                        TEXT.dilemmas["price"].split("@")[0]) and help_text != "", is_paid)
                    dialog_code, text = solve_dilemma(GAME=game, choice_index=index)
                    self.assertIn(dialog_code, DIALOGS_DICT["french"])
                    self.assertNotEqual(text, "")
                    self.assertNotIn("[", text)
                    self.assertNotIn("@", text)
                    self.assertEqual(game.dilemma, {})

    def test_no_long_silence(self):
        game = prepare_game(year=20)
        game.dilemmas_dates = {"talent_scout": game.date - 1}
        self.assertLess(get_probability_dilemma(GAME=game), 0.5)
        game.dilemmas_dates = {"talent_scout": game.date - 4}
        self.assertGreaterEqual(get_probability_dilemma(GAME=game), 1)

    def test_characters_are_already_met(self):
        for dilemma_id, dilemma in DILEMMAS_DICT.items():
            conditions = dilemma["conditions"]
            list_met = ["phil_coach", "olympe", "hector", "atlas"]
            list_met += conditions.get("unlocked_characters", [])
            if conditions.get("seen_dialog") == "hector_hesperia":
                list_met += ["midas", "daphne"]
            for dialog_code, frames in DIALOGS_DICT["french"].items():
                if dialog_code.startswith(f"dilemma_{dilemma_id}"):
                    for frame in frames:
                        self.assertIn(frame["character"], list_met, dialog_code)


class TestStory(unittest.TestCase):

    def test_arc_of_hesperia(self):
        rd.seed(9)
        game = prepare_game(year=8)
        game.unlocked_characters += ["simon", "theresa"]
        list_seen = []
        for year in range(8, 18):
            for trimester in range(1, 5):
                game.year, game.trimester = year, trimester
                update_notifications(GAME=game)
                for dialog_code in list(game.notifications_list):
                    list_seen.append((dialog_code, year, trimester))
                    finish_dialog(GAME=game, dialog_code=dialog_code)
        for expected in [
                ("hector_hesperia", 8, 3), ("olympe_contract", 11, 2),
                ("diana_birthday", 13, 2), ("hector_inspector", 14, 4),
                ("midas_hotel", 16, 3), ("narcisse_offer", 17, 2)]:
            self.assertIn(expected, list_seen)
        # The desk is only discovered during the first FIGHT
        self.assertNotIn("clerk_inscription", game.seen_dialogs)

    def play_story(self, game: Game, first_year: int, last_year: int) -> list[tuple[str, int, int]]:
        list_seen = []
        for year in range(first_year, last_year + 1):
            for trimester in range(1, 5):
                game.year, game.trimester = year, trimester
                update_notifications(GAME=game)
                for dialog_code in list(game.notifications_list):
                    list_seen.append((dialog_code, year, trimester))
                    finish_dialog(GAME=game, dialog_code=dialog_code)
        return list_seen

    def test_trainee_comes_back(self):
        game = prepare_game(year=6)
        game.unlocked_characters += ["simon"]
        list_seen = self.play_story(game=game, first_year=6, last_year=21)
        self.assertEqual(
            [event for event in list_seen if event[0].startswith("icarus_")], [
                ("icarus_lawyer", 9, 4), ("icarus_cook", 12, 4), ("icarus_journalist", 15, 3),
                ("icarus_carpenter", 18, 2), ("icarus_coach", 21, 2)])
        # He does not become a cook without any canteen
        game = prepare_game(year=6)
        game.unlocked_characters.remove("theresa")
        list_seen = self.play_story(game=game, first_year=6, last_year=21)
        list_ids = [event[0] for event in list_seen]
        self.assertNotIn("icarus_cook", list_ids)
        self.assertIn("icarus_coach", list_ids)

    def test_late_scenes(self):
        game = prepare_game(year=14)
        game.unlocked_characters += ["simon"]
        list_seen = self.play_story(game=game, first_year=14, last_year=24)
        for expected in [
                ("olympe_stygia", 19, 2), ("theresa_blackout", 20, 3), ("ariane_pottery", 22, 2)]:
            self.assertIn(expected, list_seen)

    def test_story_stops_after_the_ending(self):
        game = prepare_game(year=14)
        game.unlocked_characters += ["simon"]
        game.ending, game.ending_edition = "olympe", 3
        list_seen = [event[0] for event in self.play_story(game=game, first_year=14, last_year=24)]
        self.assertNotIn("olympe_stygia", list_seen)
        self.assertNotIn("ariane_pottery", list_seen)

    def test_fights_continue_after_the_ending(self):
        game = prepare_game(year=36)
        game.trimester = 3
        game.ending, game.ending_edition = "ariane", 8
        sport_id = game.first_sport
        game.selected_athletes_summer[sport_id] = [game.team[0].id]
        for stat in SPORTS[sport_id].stats:
            game.team[0].stats[stat]["points"] = 10**6
        game.team[0].sports[sport_id]["points"] = 10**6
        start_fight(GAME=game)
        simulate_fight(GAME=game)
        finish_fight(GAME=game)
        self.assertEqual((game.year, game.trimester), (36, 4))
        self.assertEqual(len(game.get_medals_from_edition(edition=9)), 1)
        self.assertNotIn("ariane_ending", game.notifications_list)

    def test_fight_without_medal(self):
        game = prepare_game(year=8)
        game.trimester = 4
        game.unlocked_characters += ["simon"]
        # Nobody took part in the FIGHT
        update_notifications(GAME=game)
        self.assertNotIn("olympe_no_medal", game.notifications_list)
        game.number_fight_participants = 2
        update_notifications(GAME=game)
        self.assertEqual(game.notifications_list[0], "olympe_no_medal")
        game.medals.append(Medal({
            "type_medal": "bronze", "edition": 2, "sport_id": game.first_sport}))
        update_notifications(GAME=game)
        self.assertNotIn("olympe_no_medal", game.notifications_list)

    def test_medals_of_a_sport(self):
        game = prepare_game()
        sport_id = game.first_sport
        self.assertIsNone(game.get_best_medal_from_sport(sport_id=sport_id))
        for type_medal, edition in (("bronze", 1), ("gold", 1), ("silver", 2), ("gold", 2)):
            game.win_medal(sport_id=sport_id, athlete_id="", type=type_medal, edition=edition)
        self.assertEqual(
            [(medal.edition, medal.type_medal)
             for medal in game.get_medals_from_sport(sport_id=sport_id)],
            [(2, "gold"), (2, "silver"), (1, "gold"), (1, "bronze")])
        best_medal = game.get_best_medal_from_sport(sport_id=sport_id)
        self.assertEqual((best_medal.type_medal, best_medal.edition), ("gold", 2))

    def test_former_athletes_are_kept_with_their_medals(self):
        game = prepare_game()
        fired, retired, without_medal, _ = game.team
        for athlete in (fired, retired):
            game.win_medal(
                sport_id=game.first_sport, athlete_id=athlete.id, type="gold", edition=1)
        game.hurt_athlete(athlete=fired, health_type="injury", time_absent=3)
        game.fire_athlete(athlete_id=fired.id)
        game.remove_from_team(athlete=retired, new_team=game.retired_team)
        game.fire_athlete(athlete_id=without_medal.id)

        # Even after the game has been saved
        game = Game(game.export_dict())
        for athlete in (fired, retired):
            former_athlete = game.get_athlete_from_id(athlete_id=athlete.id)
            self.assertNotIn(former_athlete, game.team)
            self.assertEqual(former_athlete.full_name, athlete.full_name)
            self.assertEqual(former_athlete.mood, "normal")
            self.assertTrue(os.path.exists(former_athlete.image))
        self.assertIsNone(game.get_athlete_from_id(athlete_id=without_medal.id))

    def test_gold_in_all_the_sports(self):
        game = prepare_game(year=28)
        game.trimester = 4
        for sport_id in list(SPORTS)[1:]:
            game.win_medal(sport_id=sport_id, athlete_id="", type="gold", edition=7)
        game.win_medal(sport_id=list(SPORTS)[0], athlete_id="", type="silver", edition=7)
        game.ending = "olympe"
        update_notifications(GAME=game)
        self.assertNotIn("olympe_all_gold", game.notifications_list)

        # The scene waits for the end of the story, then it is played only once
        game.win_medal(sport_id=list(SPORTS)[0], athlete_id="", type="gold", edition=7)
        game.ending = ""
        update_notifications(GAME=game)
        self.assertNotIn("olympe_all_gold", game.notifications_list)
        game.ending = "ariane"
        update_notifications(GAME=game)
        self.assertIn("olympe_all_gold", game.notifications_list)
        finish_dialog(GAME=game, dialog_code="olympe_all_gold")
        update_notifications(GAME=game)
        self.assertNotIn("olympe_all_gold", game.notifications_list)

    def test_hector_explains_the_transfer(self):
        game = prepare_game(year=12)
        game.seen_dialogs.append("narcisse_sports_2")
        game.sports_unlocking_progress = {
            sport_id: 1 for sport_id, sport in SPORTS.items() if sport.category == 1}
        update_notifications(GAME=game)
        self.assertNotIn("hector_transfer", game.notifications_list)

        sport_id = next(key for key, sport in SPORTS.items() if sport.category == 2)
        game.sports_unlocking_progress[sport_id] = 1
        update_notifications(GAME=game)
        self.assertIn("hector_transfer", game.notifications_list)
        finish_dialog(GAME=game, dialog_code="hector_transfer")
        self.assertIn("transfer_steps", game.pending_tutorials)

        # The ratios explained by Hector are the real ones
        athlete = game.team[0]
        first_origin, second_origin = SPORTS[sport_id].requirements
        athlete.sports = {first_origin: {"points": 50, "learning_rate": 1}}
        activity = ACTIVITIES[f"transfer_sport_{sport_id}"]
        self.assertAlmostEqual(activity.get_dict_new_sport(athlete=athlete)["points"], 30)
        athlete.sports[second_origin] = {"points": 20, "learning_rate": 1}
        self.assertAlmostEqual(activity.get_dict_new_sport(athlete=athlete)["points"], 34)

        # The talent is drawn again, as for any new sport, and does not come from the previous ones
        for sport in athlete.sports.values():
            sport["learning_rate"] = LEARNING_RATE_DOUBLE_FLAME
        self.assertEqual({
            activity.get_dict_new_sport(athlete=athlete)["learning_rate"] for _ in range(500)
        }, set(LEARNING_RATES))

    def test_narcisse_introduces_the_study_of_the_rivals(self):
        game = prepare_game(year=8)
        game.seen_dialogs = []
        # Not during the second FIGHT, where the form has already been filled in
        for year, trimester, is_expected in ((8, 3, False), (12, 2, False), (12, 3, True)):
            game.year, game.trimester = year, trimester
            game.notifications_list = []
            update_notifications(GAME=game)
            self.assertEqual("narcisse_scouting" in game.notifications_list, is_expected)

    def test_secret_room_disappoints_ariane(self):
        game = prepare_game(year=15)
        game.seen_dialogs.append("narcisse_lobbying")
        update_notifications(GAME=game)
        self.assertNotIn("ariane_secret_room_built", game.notifications_list)
        game.sports_complex.rooms_bought["secret_affairs_room"] = Room(
            {"id": "secret_affairs_room", "current_level": 1})
        update_notifications(GAME=game)
        self.assertIn("ariane_secret_room_built", game.notifications_list)

    def test_dialog_of_a_room_begins_when_it_is_bought(self):
        game = prepare_game(year=8)
        game.notifications_list = ["hector_fire"]
        self.assertNotIn("theresa_canteen", add_immediate_notifications(GAME=game))
        game.sports_complex.rooms_bought["canteen"] = Room({"id": "canteen", "current_level": 1})
        self.assertIn("theresa_canteen", add_immediate_notifications(GAME=game))
        # The other dialogs are kept, and the new one is only added once
        self.assertEqual(game.notifications_list[0], "hector_fire")
        self.assertEqual(add_immediate_notifications(GAME=game), [])
        finish_dialog(GAME=game, dialog_code="theresa_canteen")
        self.assertEqual(add_immediate_notifications(GAME=game), [])
        self.assertIn("theresa", game.unlocked_characters)

    def test_immediate_dialogs_respect_the_dates_of_the_story(self):
        game = prepare_game(year=8)
        game.sports_complex.current_level = 2
        game.sports_complex.rooms_bought["conference_room"] = Room(
            {"id": "conference_room", "current_level": 1})
        self.assertNotIn("narcisse_sponsors", add_immediate_notifications(GAME=game))
        game.year = 10
        self.assertIn("narcisse_sponsors", add_immediate_notifications(GAME=game))

    def test_sponsors_introduce_the_second_level_of_the_press_room(self):
        game = prepare_game(year=10)
        game.sports_complex.rooms_bought["conference_room"] = Room(
            {"id": "conference_room", "current_level": 1})
        # The scene waits for a sports complex which is big enough
        game.sports_complex.current_level = 1
        self.assertNotIn("narcisse_sponsors", add_immediate_notifications(GAME=game))
        game.sports_complex.current_level = 2
        self.assertIn("narcisse_sponsors", add_immediate_notifications(GAME=game))

        self.assertNotIn("conference_room", game.available_rooms)
        finish_dialog(GAME=game, dialog_code="narcisse_sponsors")
        self.assertEqual(game.available_rooms["conference_room"].current_level, 2)
        # The levels already bought in the old saves are kept
        game.seen_dialogs.remove("narcisse_sponsors")
        game.sports_complex.rooms_bought["conference_room"].current_level = 2
        self.assertTrue(game.is_room_introduced(room_id="conference_room", level=2))
        self.assertFalse(game.is_room_introduced(room_id="conference_room", level=3))

    def test_salaries_are_raised_as_soon_as_they_are_asked(self):
        game = prepare_game(year=6)
        previous_salaries = [athlete.salary for athlete in game.team]
        finish_dialog(GAME=game, dialog_code="hector_salary_augmentation")
        for athlete, previous_salary in zip(game.team, previous_salaries):
            self.assertGreaterEqual(athlete.salary, round(1.1 * previous_salary))
            self.assertLessEqual(athlete.salary, round(1.5 * previous_salary))
        # The user sees the new salaries, and they are saved with the game
        text = get_report_text(GAME=Game(game.export_dict()))
        for athlete in game.team:
            self.assertIn(athlete.full_name, text)

    def test_salaries_never_decrease(self):
        game = prepare_game(year=7)
        game.team[0].set_salary(100000)
        game.team[1].set_salary(100)
        raise_salaries(GAME=game)
        self.assertEqual(game.team[0].salary, 100000)
        self.assertEqual(game.team[1].salary, 150)

    def test_hector_waits_for_the_debts(self):
        for year, trimester, money, is_worried in (
                (9, 1, -1, True), (9, 1, 0, False), (9, 1, 500, False), (8, 3, -1, False),
                (8, 4, -1, True)):
            with self.subTest(year=year, trimester=trimester, money=money):
                game = prepare_game(year=year)
                game.trimester, game.money = trimester, money
                self.assertGreater(game.total_salaries, 500)
                update_notifications(GAME=game)
                self.assertEqual("hector_no_money" in game.notifications_list, is_worried)

    def test_first_departure_because_of_the_debts(self):
        game = prepare_game(year=9)
        game.trimester = 1
        athlete = max(game.team, key=lambda athlete: athlete.salary)
        for member in game.team:
            member.current_planning = ["vacation"] * 3
        # A debt of less than one trimester of salaries is tolerated, even for a long time
        for _ in range(3):
            game.money = 10
            game.go_to_next_trimester()
            self.assertLess(game.money, 0)
            self.assertEqual(game.number_athletes, 4)
        self.assertIsNone(game.get_unpaid_athlete(money=-game.total_salaries))
        game.money = -10**6
        launch_new_phase(GAME=game)
        self.assertNotIn(athlete, game.team)
        self.assertIn("hector_first_departure", game.notifications_list)
        data = Game(json.loads(json.dumps(game.export_dict())))
        self.assertEqual(
            data.notifications_data["hector_first_departure"]["name_athlete"], athlete.full_name)
        # The scene is only played once
        finish_dialog(GAME=game, dialog_code="hector_first_departure")
        update_notifications(GAME=game)
        self.assertNotIn("hector_first_departure", game.notifications_list)

    def test_no_random_event_during_the_competitions(self):
        for year in (12, 13):
            for trimester in (1, 2, 3, 4):
                with self.subTest(year=year, trimester=trimester):
                    game = prepare_game(year=year)
                    game.trimester = trimester
                    game.unlocked_modes.append("illness")
                    game.unlocked_characters += ["diana", "theresa", "narcisse"]
                    # All the possible events of the story have already been seen
                    game.seen_dialogs = list(EVENTS_DICT["story"])
                    is_quiet = trimester == 3
                    with mock.patch("tools.olympe.rd.random", return_value=0):
                        update_notifications(GAME=game)
                    self.assertEqual(game.notifications_list == [], is_quiet)
                    game.notifications_list = []
                    with mock.patch("tools.dilemmas.rd.random", return_value=0):
                        choose_dilemma(GAME=game)
                    self.assertEqual(game.dilemma == {}, is_quiet)

        # The scene of the first injury waits for the end of the competitions
        game = prepare_game(year=9)
        for trimester in (3, 4):
            game.trimester = trimester
            self.assertEqual(
                is_story_event_possible(GAME=game, event_id="diana_massages"), trimester == 4)

    def test_first_massage(self):
        game = prepare_game(year=11)
        game.seen_dialogs.append("diana_massages")
        update_notifications(GAME=game)
        self.assertNotIn("diana_first_massage", game.notifications_list)
        athlete = game.team[2]
        athlete.current_planning = ["massage", "vacation", "vacation"]
        launch_new_phase(GAME=game)
        self.assertIn("diana_first_massage", game.notifications_list)
        self.assertEqual(
            game.notifications_data["diana_first_massage"]["athlete_id"], athlete.id)
        # The first massage is saved with the game
        self.assertEqual(Game(game.export_dict()).first_performers["massage"], athlete.id)

    def test_first_bribe(self):
        game = prepare_game(year=15)
        game.seen_dialogs.append("ariane_secret_room_built")
        athlete = game.team[1]
        athlete.current_planning = ["secret_bribe", "vacation", "vacation"]
        launch_new_phase(GAME=game)
        self.assertIn("narcisse_first_bribe", game.notifications_list)
        self.assertEqual(
            game.notifications_data["narcisse_first_bribe"]["athlete_id"], athlete.id)
        self.assertTrue(game.has_cheated)

    def test_empty_team_before_the_arrival_of_diana(self):
        game = prepare_game(number_athletes=0, year=6)
        game.unlocked_characters.remove("diana")
        update_notifications(GAME=game)
        self.assertIn("hector_no_athletes_early", game.notifications_list)
        self.assertNotIn("hector_no_athletes", game.notifications_list)
        game.unlocked_characters.append("diana")
        game.seen_dialogs.append("diana_hospital")
        update_notifications(GAME=game)
        self.assertNotIn("hector_no_athletes_early", game.notifications_list)
        self.assertIn("hector_no_athletes", game.notifications_list)

        # The scene is shorter all the next times, with the same help
        for dialog_id in ("hector_no_athletes", *["hector_no_athletes_again"] * 2):
            game.team, game.recrutable_athletes, game.money = [], [], -25000
            update_notifications(GAME=game)
            self.assertEqual([
                notification for notification in game.notifications_list
                if "no_athletes" in notification], [dialog_id])
            finish_dialog(GAME=game, dialog_code=dialog_id)
            self.assertEqual(game.money, 20000)
            self.assertEqual(len(game.recrutable_athletes), 3)
            self.assertTrue(game.has_been_bankrupt)

    def test_registration_to_the_first_fight(self):
        game = prepare_game(year=4)
        game.trimester = 3
        update_notifications(GAME=game)
        self.assertLess(
            game.notifications_list.index("olympe_fight"),
            game.notifications_list.index("clerk_inscription"))

    def test_pottery_is_sold_after_the_first_medal(self):
        game = prepare_game(year=8)
        game.trimester = 4
        game.unlocked_characters += ["diana"]
        update_notifications(GAME=game)
        self.assertNotIn("phil_pottery", game.notifications_list)
        category_2 = next(
            sport_id for sport_id, sport in SPORTS.items() if sport.category == 2)
        game.medals.append(Medal({"type_medal": "bronze", "edition": 2, "sport_id": category_2}))
        update_notifications(GAME=game)
        self.assertLess(
            game.notifications_list.index("olympe_medal_2_gold"),
            game.notifications_list.index("phil_pottery"))

    def test_savings_of_theresa(self):
        game = prepare_game()
        money = game.money
        finish_dialog(GAME=game, dialog_code="theresa_restaurant")
        self.assertEqual(game.money, money + 15000)

    def test_first_medal_opens_the_official_sports(self):
        game = prepare_game(year=12)
        game.sports_complex.current_level = 3
        self.assertNotIn("sports_3_room", game.available_rooms)
        finish_dialog(GAME=game, dialog_code="olympe_medal_2_gold")
        self.assertIn("sports_3_room", game.available_rooms)


class TestPlannings(unittest.TestCase):

    def test_templates(self):
        rd.seed(8)
        game = prepare_game()
        for template in TEMPLATES_DICT:
            for athlete in game.team:
                planning = get_planning_from_template(
                    GAME=game, athlete=athlete, template=template)
                self.assertIsNotNone(planning, template)
                self.assertEqual(len(planning), 3)
        # The expensive trainings are not proposed to a poor team
        game.money = 0
        apply_template(GAME=game, list_athletes=game.team, template="sport")
        self.assertEqual(
            sum(athlete.get_trimester_price_activities() for athlete in game.team), 0)

    def test_physical_potential(self):
        game = prepare_game()
        game.trimester = 4
        athlete, young_athlete = game.team[:2]
        sport_id = game.first_sport
        self.assertEqual(get_potential_text(GAME=game, athlete=athlete, mode="name"), "")
        game.unlocked_modes.append("grow_old")
        athlete.age, young_athlete.age = 30, 20
        for member in (athlete, young_athlete):
            member.current_planning = ["vacation"] * 3
            member.stats["strength"]["points"] = MAX_XP
            member.stats["charm"]["points"] = MAX_XP
            member.sports[sport_id]["points"] = MAX_XP
        self.assertEqual(athlete.get_physical_potential(), 1)

        # The skills decline with the potential
        game.go_to_next_trimester()
        self.assertEqual(
            [event["parameters"]["AGE"] for event in game.trimester_report
             if event["code"] == "decline" and
             event["parameters"]["NAME"] == athlete.full_name], [31])
        potential = athlete.get_physical_potential()
        self.assertLess(potential, 1)
        self.assertAlmostEqual(athlete.stats["strength"]["points"], MAX_XP * potential)
        self.assertAlmostEqual(athlete.sports[sport_id]["points"], MAX_XP * potential)
        self.assertEqual(athlete.stats["charm"]["points"], MAX_XP)
        self.assertEqual(young_athlete.stats["strength"]["points"], MAX_XP)

        # The training can not exceed the potential, even if the athlete is already over it
        athlete.add_points_stat("strength", 5)
        self.assertAlmostEqual(athlete.stats["strength"]["points"], MAX_XP * potential)
        athlete.stats["strength"]["points"] = MAX_XP
        athlete.add_points_stat("strength", 5)
        self.assertEqual(athlete.stats["strength"]["points"], MAX_XP)
        athlete.add_points_stat("strength", -5)
        self.assertEqual(athlete.stats["strength"]["points"], MAX_XP - 5)

        # The potential always decreases, faster and faster
        list_potentials = []
        for athlete.age in range(30, 46):
            list_potentials.append(athlete.get_physical_potential())
        losses = [a - b for a, b in zip(list_potentials, list_potentials[1:])]
        self.assertEqual(losses, sorted(losses))
        for mode in ("name", "description"):
            text = get_potential_text(GAME=game, athlete=athlete, mode=mode)
            self.assertNotIn("[", text)
            self.assertNotEqual(text, "")

    def test_one_athlete_per_competition(self):
        rd.seed(10)
        game = prepare_game(year=9)
        game.trimester = TRIMESTER_COMPETITIONS
        competition_id = next(
            activity.id for activity in get_available_activities(GAME=game, athlete=game.team[0])
            if activity.category == "competition")
        game.team[0].current_planning = [competition_id] * 3
        self.assertFalse(
            game.is_competition_taken(activity_id=competition_id, athlete=game.team[0]))
        self.assertTrue(
            game.is_competition_taken(activity_id=competition_id, athlete=game.team[1]))
        self.assertNotIn(competition_id, [
            activity.id for activity in get_available_activities(
                GAME=game, athlete=game.team[1])])
        # The duplicates, for instance those of an old save, are removed
        game.team[1].current_planning = [competition_id] * 3
        game.clean_plannings()
        self.assertEqual(game.team[0].current_planning, [competition_id] * 3)
        self.assertNotIn(competition_id, game.team[1].current_planning)

    def prepare_competition(self) -> tuple[Game, Athlete, CompetitionActivity]:
        rd.seed(11)
        game = prepare_game(year=9)
        game.trimester = TRIMESTER_COMPETITIONS
        athlete = game.team[0]
        activity = next(
            activity for activity in get_available_activities(GAME=game, athlete=athlete)
            if activity.category == "competition")
        return game, athlete, activity

    def test_first_competitions_are_easier(self):
        game, athlete, activity = self.prepare_competition()
        list_levels = []
        for year in (7, 9, 13, 17, 21):
            game.year = year
            list_levels.append(activity.get_rivals_levels(game=game)[1])
        self.assertEqual(list_levels, sorted(list_levels))
        self.assertLess(list_levels[0], 0.85 * list_levels[-1])
        self.assertEqual(list_levels[-2], list_levels[-1])
        # An average beginner can hope for a podium, but cannot win everything
        game.year = 6
        with mock.patch.object(Athlete, "compute_performance", return_value=0.3):
            podium, victory = estimate_competition(GAME=game, activity=activity, athlete=athlete)
        self.assertGreater(podium, 0.7)
        self.assertLess(victory, 0.5)

    def test_season_of_the_competitions(self):
        game, athlete, activity = self.prepare_competition()
        seasons = []
        for year in range(8, 13):
            for trimester in range(1, 5):
                game.year, game.trimester = year, trimester
                is_available = activity in get_available_activities(GAME=game, athlete=athlete)
                self.assertEqual(is_available, game.is_competition_season())
                self.assertEqual(
                    game.get_number_trimesters_before_competitions() == 0, is_available)
                if is_available:
                    seasons.append((year, trimester))
                # Coherence between the two ways of counting
                duration = game.get_number_trimesters_for_seasons(number_seasons=1)
                self.assertEqual(
                    duration, game.get_number_trimesters_before_competitions() + 1)
                self.assertEqual(
                    game.get_number_competition_seasons(number_trimesters=duration), 1)
                self.assertEqual(
                    game.get_number_competition_seasons(number_trimesters=16), 3)
        self.assertEqual(seasons, [(9, 3), (10, 3), (11, 3)])

        # The athletes who are not registered follow their planning, and nobody stays registered
        game.year, game.trimester = 9, 3
        game.team[1].current_planning = ["basic_job"] * 3
        athlete.current_planning = [activity.id] * 3
        self.assertNotIn("season", [task["id"] for task in get_tasks(GAME=game)])
        game.go_to_next_trimester()
        self.assertIn("basic_job", game.first_performers)
        self.assertIn(activity.id, game.first_performers)
        self.assertNotEqual(ACTIVITIES[athlete.current_planning[0]].category, "competition")

    def test_goals_about_the_size_of_the_team(self):
        # The first missions only ask for a small team
        for level, number_athletes, target in (
                (1, 1, 3), (1, 2, 3), (1, 3, 4), (1, 4, 5), (2, 4, 7), (2, 9, 10)):
            with self.subTest(level=level, number_athletes=number_athletes):
                game = prepare_game(number_athletes=1)
                game.sports_complex.current_level = level
                game.team = game.team * number_athletes
                self.assertTrue(is_goal_available(GAME=game, type_goal="team_size"))
                goal = generate_goal(GAME=game, type_goal="team_size", difficulty=2)
                self.assertEqual(goal["target"], target)

    def test_goals_about_podiums_stay_possible(self):
        rd.seed(3)
        for year in range(8, 13):
            for trimester in range(1, 5):
                game = prepare_game(year=year)
                game.trimester = trimester
                old_goal = {"type": "podiums", "target": 9, "baseline": 0, "done": False}
                game.contracts = [
                    {**old_goal, "sponsor": "mcduck", "deadline": game.date + 2, "bonus": 1,
                     "penalty": 1, "advance": 1}]
                game.objectives = [dict(old_goal)]
                game.sponsor_offers = [{**old_goal, "duration": 5}]
                game.counters = {}
                update_podium_goals(GAME=game)
                contract, offer = game.contracts[0], game.sponsor_offers[0]
                for goal, duration in (
                        (contract, contract["deadline"] - game.date), (offer, offer["duration"])):
                    seasons = game.get_number_competition_seasons(number_trimesters=duration)
                    self.assertGreaterEqual(seasons, 1)
                    # One podium for each athlete and each season at most
                    self.assertLessEqual(goal["target"], seasons * game.number_athletes)
                self.assertLess(game.objectives[0]["target"], 9)

    def test_warning_before_the_penalty_of_a_contract(self):
        game = prepare_game()
        contract = {
            "type": "podiums", "target": 9, "baseline": 0, "done": False, "sponsor": "mcduck",
            "bonus": 1000, "penalty": 25000, "advance": 20000, "deadline": game.date + 2}
        game.contracts = [contract]
        self.assertEqual(get_contracts_warnings(GAME=game, final_money=0), [])
        contract["deadline"] = game.date + 1
        for money, number_warnings in ((None, 1), (30000, 1), (10000, 2), (-5000, 1)):
            with self.subTest(money=money):
                list_warnings = get_contracts_warnings(GAME=game, final_money=money)
                self.assertEqual(len(list_warnings), number_warnings)
                self.assertIn(TEXT.format_number(25000), list_warnings[0])
                self.assertNotIn("[", "".join(list_warnings))
        # The contract really ends at this moment, unless it is fulfilled
        money = game.money
        game.trimester += 1
        update_contracts(GAME=game)
        self.assertEqual(game.money, money - 25000)
        contract.update({"deadline": game.date + 1, "target": 0})
        game.contracts = [contract]
        self.assertEqual(get_contracts_warnings(GAME=game, final_money=0), [])

    def test_money_of_all_the_competitions(self):
        rd.seed(2)
        has_won = set()
        for points in (0, 30, 60):
            game, athlete, activity = self.prepare_competition()
            for member in game.team[:2]:
                member.sports[activity.sport_id] = {"points": points, "learning_rate": 1}
            athlete.current_planning = [activity.id] * 3
            game.team[1].current_planning = [activity.id.replace("national", "continental")] * 3
            game.go_to_next_trimester()
            self.assertGreater(len(game.competition_results), 0)
            money = sum(result["money"] for result in game.competition_results)
            events = [
                event["parameters"] for event in game.trimester_report
                if event["code"] == "competitions_money"]
            self.assertEqual(events, [{"MONEY": money}] if money > 0 else [])
            has_won.add(money > 0)
        self.assertEqual(has_won, {True, False})

    def test_results_of_a_competition_are_revealed(self):
        game, athlete, activity = self.prepare_competition()
        favourite = get_favourite(GAME=game, activity=activity)
        for _ in range(30):
            game.competition_results = []
            game.trimester_report = []
            money = game.money
            activity.apply_activity(athlete=athlete, game=game)
            result = Game(game.export_dict()).competition_results[0]
            self.assertEqual(result["money"], game.money - money)
            # The user does not read the same results twice
            self.assertEqual(game.trimester_report, [])

            # The ranking is the same as the one of the result, without any tie
            ranking = get_competition_ranking(GAME=game, result=result)
            self.assertEqual(ranking[result["position"] - 1][0].id, athlete.id)
            points = [value for _, value in ranking]
            self.assertEqual(points, sorted(set(points), reverse=True))
            names = [competitor.full_name for competitor, _ in ranking]
            self.assertIn(favourite["name"], names)

            # The podium and our athlete are always displayed
            displayed = get_displayed_ranking(ranking=ranking, athlete_id=athlete.id)
            self.assertEqual(len(displayed), 6)
            self.assertLessEqual(
                {1, 2, 3, result["position"]},
                {competitor["position"] for competitor in displayed})

        # Nothing is displayed if the athlete has left the team
        game.team.remove(athlete)
        self.assertIsNone(get_competition_ranking(GAME=game, result=result))

    def test_chances_in_a_competition(self):
        game, athlete, activity = self.prepare_competition()
        list_podiums = []
        for points in (15, 25, 32, 40, 80):
            athlete.sports[activity.sport_id]["points"] = points
            for stat in athlete.stats:
                athlete.stats[stat]["points"] = points
            podium, victory = estimate_competition(
                GAME=game, activity=activity, athlete=athlete)
            results = [activity.get_result(athlete=athlete, game=game) for _ in range(3000)]
            self.assertAlmostEqual(
                podium, sum(result <= 3 for result in results) / 3000, delta=0.04)
            self.assertAlmostEqual(
                victory, sum(result == 1 for result in results) / 3000, delta=0.04)
            list_podiums.append(podium)
        self.assertEqual(list_podiums, sorted(list_podiums))

    def test_competitions_are_easier_than_the_fight(self):
        rd.seed(5)
        game = prepare_game(year=20)

        def get_level_to_win(list_fields: list[list[float]]) -> float:
            # Median level of the best rival
            return sorted(max(field) for field in list_fields)[len(list_fields) // 2]

        dict_levels = {}
        for activity in ACTIVITIES.values():
            category = getattr(activity, "category_sport", None)
            if activity.category != "competition" or \
                    (activity.type_competition, category) in dict_levels:
                continue
            levels = []
            for number_titles in (0, MAX_TITLES):
                game.competitions = {}
                for _ in range(number_titles):
                    game.win_competition(activity_id=activity.id)
                min_level, max_level = activity.get_rivals_levels(game=game)
                levels.append(get_level_to_win([
                    [rd.uniform(min_level, max_level) for _ in range(8)] +
                    [rd.uniform(max_level, max_level * RATIO_FAVOURITE)] for _ in range(400)]))
            dict_levels[(activity.type_competition, category)] = levels

        previous_fight = 0
        for category in (1, 2, 3):
            sport_id = next(key for key, sport in SPORTS.items() if sport.category == category)
            fight = get_level_to_win([
                [generate_rival(GAME=game, country=country, sport_id=sport_id).compute_performance(
                    sport_id=sport_id, with_random=False)
                 for country in rd.sample(list(COUNTRIES_STRENGTH), 9)] for _ in range(300)])
            # The FIGHT and the competitions are more difficult for the sports of a higher level
            self.assertGreater(fight, previous_fight)
            previous_fight = fight
            for (type_competition, other_category), levels in dict_levels.items():
                if other_category == category:
                    with self.subTest(type_competition=type_competition, category=category):
                        self.assertLess(max(levels), fight)
                        if (type_competition, category - 1) in dict_levels:
                            self.assertGreater(
                                levels[0], dict_levels[(type_competition, category - 1)][0])

    def test_titles_are_defended_then_forgotten(self):
        game, athlete, activity = self.prepare_competition()
        athlete.sports[activity.sport_id]["points"] = 36
        for stat in athlete.stats:
            athlete.stats[stat]["points"] = 36
        chances = estimate_competition(GAME=game, activity=activity, athlete=athlete)
        self.assertEqual(game.get_title_factor(activity_id=activity.id), 1)
        for _ in range(12):
            game.win_competition(activity_id=activity.id)
        self.assertEqual(game.get_number_titles(activity_id=activity.id), MAX_TITLES)
        self.assertLess(
            estimate_competition(GAME=game, activity=activity, athlete=athlete)[1], chances[1])
        # The title is kept until the next competition, then slowly forgotten
        game.year += 2
        self.assertEqual(game.get_number_titles(activity_id=activity.id), MAX_TITLES)
        game.year += 1
        self.assertEqual(game.get_number_titles(activity_id=activity.id), MAX_TITLES - 1)
        game.year += 20
        self.assertEqual(game.get_title_factor(activity_id=activity.id), 1)

    def test_favourite_comes_back(self):
        game, athlete, activity = self.prepare_competition()
        favourite = dict(get_favourite(GAME=game, activity=activity))
        game = Game(json.loads(json.dumps(game.export_dict())))
        game.year += 1
        self.assertEqual(get_favourite(GAME=game, activity=activity), favourite)
        game.year += 10
        self.assertGreater(
            get_favourite(GAME=game, activity=activity)["end_date"], favourite["end_date"])
        for language in ("french", "english"):
            TEXT.change_language(language)
            game.win_competition(activity_id=activity.id)
            text = get_competition_text(GAME=game, activity_id=activity.id, athlete=athlete)
            self.assertEqual(len(text.split("\n")), 4)
            self.assertNotIn("[", text)

    def test_budget_of_the_beginning_follows_the_story(self):
        for difficulty in ["easy", "medium", "difficult"]:
            game = start_game(difficulty=difficulty)
            finish_dialog(GAME=game, dialog_code="olympe_first_donation")
            if game.team == []:
                generate_and_add_first_athlete(GAME=game, main_sport=game.first_sport)
            for _ in range(2):
                self.assertGreaterEqual(game.money, game.total_salaries)
                launch_new_phase(GAME=game)
            # Hector announces that the salary can not be paid anymore, but without any debt
            self.assertEqual((game.year, game.trimester), (3, 3))
            self.assertGreaterEqual(game.money, 0)
            self.assertLess(game.money, game.total_salaries)

            # One month of work pays the salary, then the new funds last until the FIGHT
            game.team[0].current_planning[0] = "basic_job"
            launch_new_phase(GAME=game)
            self.assertGreaterEqual(game.money, game.total_salaries)
            finish_dialog(GAME=game, dialog_code="olympe_new_funds")
            for _ in range(3):
                launch_new_phase(GAME=game)
            self.assertEqual((game.year, game.trimester), (4, 3))
            self.assertGreaterEqual(game.money, PRICE_FIGHT_SELECTION[1])

    def test_second_sport_before_the_first_recruits(self):
        rd.seed(4)
        game = prepare_game(number_athletes=1, year=4)
        game.trimester = 4
        game.unlocked_menus.remove("recruit")
        game.unlocked_modes.append("unlock_sports")
        game.seen_dialogs.append("olympe_sports_research")
        launch_new_phase(GAME=game)
        self.assertEqual((game.year, game.trimester), (5, 1))
        # The recruits wait for the choice of a second sport, which is mandatory
        self.assertTrue(must_choose_sport(GAME=game))
        self.assertNotIn("narcisse_first_sport", game.notifications_list)
        self.assertNotIn("hector_recruit", game.notifications_list)
        sport_id = next(
            sport_id for sport_id in SPORTS if sport_id not in game.unlocked_sports)
        game.sports_unlocking_progress[sport_id] = 0.001
        self.assertFalse(must_choose_sport(GAME=game))
        launch_new_phase(GAME=game)
        self.assertEqual(game.unlocked_sports, [game.first_sport, sport_id])
        codes = [event["code"] for event in game.trimester_report]
        self.assertIn("first_sport_unlocked", codes)
        self.assertNotIn("sport_unlocked", codes)
        self.assertFalse(must_choose_sport(GAME=game))
        self.assertLess(
            game.notifications_list.index("narcisse_first_sport"),
            game.notifications_list.index("hector_recruit"))
        # The sport just accepted must not look like a mission which is not accomplished
        self.assertEqual(game.objectives, [])
        finish_dialog(GAME=game, dialog_code="hector_recruit")
        recruits = game.recrutable_athletes[-3:]
        self.assertEqual(sum(sport_id in athlete.sports for athlete in recruits[1:]), 2)

        # The next negotiations are longer
        third_sport_id = next(
            sport_id for sport_id in SPORTS if sport_id not in game.unlocked_sports)
        game.sports_unlocking_progress[third_sport_id] = 0.001
        launch_new_phase(GAME=game)
        self.assertNotIn(third_sport_id, game.unlocked_sports)
        # The missions and their menu come with the dialog of Olympe
        self.assertEqual(game.objectives, [])
        self.assertFalse(is_menu_unlocked(GAME=game, screen_name="objectives"))
        self.assertEqual(game.notifications_list[0], "olympe_missions")
        finish_dialog(GAME=game, dialog_code="olympe_missions")
        self.assertEqual(len(game.objectives), 3)
        self.assertTrue(is_menu_unlocked(GAME=game, screen_name="objectives"))

        # The missions of an old save do not need this dialog anymore
        game.seen_dialogs.remove("olympe_missions")
        game = Game(game.export_dict())
        update_notifications(GAME=game)
        self.assertNotIn("olympe_missions", game.notifications_list)

    def test_sports_of_level_2_wait_for_their_dialog(self):
        game = prepare_game(number_athletes=1, year=5)
        game.seen_dialogs.append("olympe_sports_research")
        sport_id = next(sport_id for sport_id in SPORTS if SPORTS[sport_id].category == 2)
        requirements = SPORTS[sport_id].requirements
        third_sport_id = next(
            other_id for other_id in SPORTS
            if SPORTS[other_id].category == 1 and other_id not in requirements)
        self.assertTrue(game.is_sport_available(sport_id=third_sport_id))

        # Two sports are enough for the requirements, but not for the dialog
        game.sports_unlocking_progress = dict.fromkeys(requirements, 1)
        update_notifications(GAME=game)
        self.assertNotIn("narcisse_sports_2", game.notifications_list)
        self.assertFalse(game.is_sport_available(sport_id=sport_id))

        game.sports_unlocking_progress[third_sport_id] = 1
        update_notifications(GAME=game)
        self.assertIn("narcisse_sports_2", game.notifications_list)
        self.assertFalse(game.is_sport_available(sport_id=sport_id))
        finish_dialog(GAME=game, dialog_code="narcisse_sports_2")
        self.assertTrue(game.is_sport_available(sport_id=sport_id))

    def test_templates_are_introduced_by_simon(self):
        game = prepare_game(number_athletes=1, year=5)
        game.unlocked_characters.append("simon")
        self.assertNotIn("planning_templates", game.unlocked_modes)
        update_notifications(GAME=game)
        self.assertNotIn("simon_planning_board", game.notifications_list)
        game.team.append(generate_athlete(GAME=game))
        update_notifications(GAME=game)
        self.assertIn("simon_planning_board", game.notifications_list)
        finish_dialog(GAME=game, dialog_code="simon_planning_board")
        self.assertIn("planning_templates", game.unlocked_modes)
        self.assertIn("templates", game.pending_tutorials)

    def test_first_rooms_are_introduced_by_simon(self):
        game = prepare_game(number_athletes=1, year=5)
        game.trimester = 3
        game.seen_dialogs.append("ariane_interviews")
        update_notifications(GAME=game)
        self.assertNotIn("simon_first_rooms", game.notifications_list)
        self.assertEqual(list(game.available_rooms), ["conference_room"])
        game.trimester = 4
        update_notifications(GAME=game)
        self.assertIn("simon_first_rooms", game.notifications_list)
        finish_dialog(GAME=game, dialog_code="simon_first_rooms")
        self.assertEqual(
            set(game.available_rooms), {"conference_room", "canteen", "polyvalente_room"})

    def test_templates_wait_for_their_activities(self):
        game = prepare_game()
        self.assertIn("interview", get_unlocked_templates(GAME=game))
        game.unlocked_activities.remove("interview")
        self.assertEqual(
            get_unlocked_templates(GAME=game),
            [template for template in TEMPLATES_DICT if template != "interview"])

    def test_templates_of_the_hurt_athletes(self):
        game = prepare_game()
        game.unlocked_activities += ["convalescence_1", "convalescence_2", "reeducation_1", "reeducation_2"]
        fit, ill, long_ill, injured = game.team
        game.hurt_athlete(athlete=ill, health_type="illness", time_absent=1)
        game.hurt_athlete(athlete=long_ill, health_type="illness", time_absent=3)
        game.hurt_athlete(athlete=injured, health_type="injury", time_absent=3)
        game.planning_templates = [["basic_job"] * 3, ["vacation"] * 3]
        self.assertEqual(get_athletes_from_group(GAME=game, group="fit"), [fit])

        list_athletes = get_athletes_from_group(GAME=game, group="hurt")
        self.assertEqual(list_athletes, [ill, long_ill, injured])
        # Only the activities that they are able to do
        self.assertEqual(
            get_group_templates(GAME=game, group="hurt"), [["vacation"] * 3, "care", "rest"])
        self.assertEqual(apply_template(GAME=game, list_athletes=list_athletes, template="care"), 3)
        self.assertEqual(ill.current_planning, ["vacation"] * 3)
        self.assertEqual(long_ill.current_planning, ["convalescence_2"] * 3)
        self.assertEqual(injured.current_planning, ["reeducation_2"] * 3)

        # The treatments are too expensive
        game.money = 100
        apply_template(GAME=game, list_athletes=list_athletes, template="care")
        self.assertEqual(injured.current_planning, ["vacation"] * 3)

    def test_massages_are_more_efficient_than_holidays(self):
        game = prepare_game()
        game.unlocked_modes = list({*game.unlocked_modes, "fatigue", "injury"})
        athlete = game.team[0]
        athlete.trait = ""

        def get_gains(activity_id: str) -> tuple[float, float]:
            activity = ACTIVITIES[activity_id]
            return activity.get_gain_fatigue(athlete), activity.get_gain_injury_risk(athlete)

        list_gains = [get_gains(key) for key in ("vacation", "massage", "therapeutic_massage")]
        for previous, current in zip(list_gains, list_gains[1:]):
            self.assertLess(current[0], previous[0])
            self.assertLess(current[1], previous[1])
        # The cryotherapy only treats the fatigue, but much better than the massage of the same price
        for massage, cryotherapy in (
                ("massage", "cryotherapy_1"), ("therapeutic_massage", "cryotherapy_2")):
            self.assertLess(get_gains(cryotherapy)[0], 1.5 * get_gains(massage)[0])

        # The user is warned when a part of the rest is lost
        athlete.current_planning = ["vacation"] * 3
        for fatigue, is_lost in ((0.5, False), (0.1, True)):
            athlete.fatigue = fatigue
            text = get_activity_effects_text(
                GAME=game, athlete=athlete, activity=ACTIVITIES["massage"],
                activity_pos_in_planning=0)
            self.assertEqual(TEXT.schedule["rest_lost"] in text, is_lost)

    def test_effects_give_their_period(self):
        game = prepare_game()
        game.unlocked_modes = ["fatigue", "injury"]
        athlete = game.team[0]
        athlete.trait, athlete.fatigue, athlete.injury_risk = "", 0.27, 0.3
        game.hurt_athlete(athlete=athlete, health_type="illness", time_absent=1)

        for activity_id, period in (
                ("vacation", "effects_month"), ("convalescence_1", "effects_trimester")):
            text = get_activity_effects_text(
                GAME=game, athlete=athlete, activity=ACTIVITIES[activity_id],
                activity_pos_in_planning=0)
            self.assertTrue(text.startswith(TEXT.schedule[period]), text)

        # Three months of holidays finally reduce the risk as much as a convalescence
        list_labels = []
        for activity_id in ("vacation", "convalescence_1"):
            athlete.current_planning = [activity_id] * 3
            state = athlete.get_virtual_state_after_planning()
            list_labels.append(get_injury_label(
                athlete=athlete, fatigue=state["fatigue"], injury_risk=state["injury_risk"]))
        self.assertEqual(list_labels[0], list_labels[1])
        self.assertIn("->", list_labels[0])

    def test_real_injury_risk_of_the_activities(self):
        game = prepare_game()
        game.unlocked_modes = ["fatigue", "injury"]
        athlete = game.team[0]
        athlete.trait, athlete.fatigue, athlete.injury_risk = "", 0.3, 0.4
        athlete.current_planning = ["vacation"] * 3

        def get_line(activity_id: str, position: int = 0) -> str:
            text = get_activity_effects_text(
                GAME=game, athlete=athlete, activity=ACTIVITIES[activity_id],
                activity_pos_in_planning=position)
            name = TEXT.schedule["injury_evolution"].split("@")[0]
            return next((line for line in text.split("\n") if line.startswith(name)), "")

        self.assertTrue(get_line("massage").endswith("11% -> 4%"), get_line("massage"))
        # The cryotherapy also reduces the risk, since the athlete is less tired
        self.assertTrue(get_line("cryotherapy_1").endswith("11% -> 7%"), get_line("cryotherapy_1"))
        # The previous months of the planning are taken into account
        line = get_line("massage", position=2)
        self.assertTrue(line.endswith("-> 0%") and "11%" not in line, line)
        # A decimal is displayed for the small variations, and nothing if the risk does not change
        athlete.fatigue, athlete.injury_risk = 0, 0.01
        self.assertIn("->", get_line("vacation"))
        athlete.injury_risk = 0
        self.assertEqual(get_line("vacation"), "")

    def test_physiotherapy_saves_points(self):
        def get_lost_points(treatment: str) -> tuple[float, float, float]:
            game = prepare_game(number_athletes=1, year=12)
            game.unlocked_modes = []
            athlete = game.team[0]
            sport_id = next(iter(athlete.sports))
            athlete.sports[sport_id]["points"] = 40
            for stat in athlete.stats:
                athlete.stats[stat]["points"] = 40
            game.hurt_athlete(athlete=athlete, health_type="injury", time_absent=3)
            while athlete.is_hurt:
                athlete.current_planning = [treatment] * 3
                game.go_to_next_trimester()
            return tuple(round(40 - points) for points in (
                athlete.sports[sport_id]["points"], athlete.stats["strength"]["points"],
                athlete.stats["charm"]["points"]))

        self.assertEqual(get_lost_points(treatment="vacation"), (9, 9, 0))
        self.assertEqual(get_lost_points(treatment="reeducation_1"), (6, 6, 0))
        self.assertEqual(get_lost_points(treatment="reeducation_2"), (3, 3, 0))

    def test_physiotherapy_of_the_old_saves(self):
        data = prepare_game(year=12).export_dict()
        for level, expected in ((1, []), (2, [1]), (3, [1, 2])):
            data["unlocked_activities"] = ["massage"] + ["reeducation"] * (level == 3)
            data["team"][0]["current_planning"] = ["reeducation"] * 3
            game = Game(json.loads(json.dumps(data)))
            game.sports_complex.rooms_bought["massage_room"] = Room(
                {"id": "massage_room", "current_level": level})
            game = Game(json.loads(json.dumps(game.export_dict())))
            self.assertNotIn("reeducation", game.unlocked_activities)
            self.assertEqual(
                [index for index in (1, 2) if f"reeducation_{index}" in game.unlocked_activities],
                expected)
            self.assertEqual(game.team[0].current_planning, ["reeducation_2"] * 3)

    def test_hospital_is_often_useful(self):
        rd.seed(12)
        game = prepare_game()
        game.unlocked_activities += ["convalescence_1", "convalescence_2"]
        game.money = 10**6
        athlete = game.team[0]
        number_treatments = 0
        for _ in range(300):
            athlete.heal()
            game.hurt_athlete(athlete=athlete, health_type="illness")
            self.assertIn(athlete.health["type_injury"], TEXT.injuries)
            number_treatments += get_care_planning(
                GAME=game, athlete=athlete)[0].startswith("convalescence")
        self.assertGreater(number_treatments, 90)

        # The tired athletes are more often ill, but never most of the time
        athlete.trait = ""
        list_probabilities = []
        for fatigue in (0, 0.5, 1):
            athlete.fatigue = fatigue
            list_probabilities.append(athlete.get_probability_illness())
        self.assertEqual(list_probabilities, sorted(list_probabilities))
        self.assertLess(list_probabilities[-1], 0.2)

    def test_achievements_of_the_empty_team_and_of_all_the_sports(self):
        game = prepare_game()
        game.medals = []
        for number, sport_id in enumerate(SPORTS):
            self.assertEqual(get_achievements_progress(game)["gold_all"], (number, len(SPORTS)))
            self.assertNotIn("gold_all", get_unlocked_achievements(game))
            # The same sport is only counted once, and the other medals are not enough
            for type_medal in ("silver", "gold", "gold"):
                game.win_medal(sport_id=sport_id, athlete_id="", type=type_medal, edition=1)
        self.assertIn("gold_all", get_unlocked_achievements(game))

        for dialog_id in ("hector_no_athletes", "hector_no_athletes_early"):
            game.seen_dialogs = []
            self.assertNotIn("no_athletes", get_unlocked_achievements(game))
            game.seen_dialogs.append(dialog_id)
            self.assertIn("no_athletes", get_unlocked_achievements(game))

    def check_unlocked(self, game: Game, achievement_id: str, change: Callable) -> None:
        """
        Check that an achievement is only unlocked by a change of the game, and stays in the save.
        """
        with self.subTest(achievement_id=achievement_id):
            self.assertNotIn(achievement_id, get_unlocked_achievements(game))
            change()
            self.assertIn(
                achievement_id, get_unlocked_achievements(Game(copy.deepcopy(game.export_dict()))))

    def test_achievements_of_the_fight(self):
        game = prepare_game(year=8)
        game.medals = []
        sports = list(SPORTS)

        def win(list_medals: list[tuple], athlete_id: str = "") -> None:
            game.medals = []
            for sport_id, type_medal, edition in list_medals:
                game.win_medal(
                    sport_id=sport_id, athlete_id=athlete_id, type=type_medal, edition=edition)

        types = ("gold", "silver", "bronze")
        win([(sports[0], type_medal, edition) for edition, type_medal in enumerate(types)])
        self.check_unlocked(game, "full_podium", lambda: win([
            (sports[0], type_medal, 1) for type_medal in types]))
        win([(sport_id, "gold", edition) for edition, sport_id in enumerate(sports[:5])])
        self.check_unlocked(game, "medals_sports", lambda: win([
            (sport_id, "gold", 1) for sport_id in sports[:5]]))
        win([(sports[0], "gold", edition) for edition in range(4)], athlete_id="a")
        self.check_unlocked(game, "medals_athlete", lambda: win([
            (sports[0], "gold", edition) for edition in range(5)], athlete_id="a"))

        # The enemy must be below our athlete, on the podium of an official sport
        sports_categories = {sport.category: sport_id for sport_id, sport in SPORTS.items()}

        def count(nationalities: list[str], category: int = 3) -> None:
            game.get_athlete_from_id = lambda athlete_id: mock.Mock(nationality=athlete_id)
            count_special_results(
                GAME=game, sport_id=sports_categories[category], ranking=nationalities)
            del game.get_athlete_from_id

        count(["hesperia", COUNTRY_NAME, "x", "y", COUNTRY_NAME])
        count([COUNTRY_NAME, "x", "y", "hesperia"])
        for category in (1, 2):
            count(["x", COUNTRY_NAME, "hesperia", "y"], category=category)
        self.check_unlocked(
            game, "enemy_beaten", lambda: count(["x", COUNTRY_NAME, "hesperia", "y"]))
        self.check_unlocked(
            game, "fourth_place", lambda: count(["x", "y", "z", COUNTRY_NAME], category=1))

    def test_achievements_of_the_competitions(self):
        game, _, activity = self.prepare_competition()
        game.competitions = {}
        sport_id = activity.sport_id
        ids = [f"competition_{name}_{sport_id}_1" for name in ("national", "continental", "world")]
        for activity_id in ids[:2]:
            game.win_competition(activity_id)
        self.check_unlocked(game, "world_tour", lambda: game.win_competition(ids[2]))
        # The victories are not forgotten, contrary to the titles
        game.win_competition(ids[0])
        game.year += 40
        self.check_unlocked(game, "title_holder", lambda: game.win_competition(ids[0]))

        self.check_unlocked(
            game, "season_podiums", lambda: game.keep_best_counter("season_podiums", 5))
        game.keep_best_counter("season_podiums", 2)
        self.assertEqual(game.counters["season_podiums"], 5)

    def test_achievements_of_the_team_and_of_the_island(self):
        game = prepare_game(year=8)
        athlete = game.team[0]
        game.seen_dialogs, game.contracts, game.objectives = [], [], []
        sport_id = game.first_sport

        # Only the athletes who were beginners during the game are considered
        athlete.sports = {sport_id: {"points": 75, "learning_rate": 1}}
        self.assertEqual(get_achievements_progress(game)["from_zero"][0], 0)
        athlete.sports[sport_id]["points"] = 5
        game.go_to_next_trimester()
        self.check_unlocked(
            game, "from_zero", lambda: athlete.sports[sport_id].update(points=70))
        self.check_unlocked(game, "athlete_sports", lambda: athlete.sports.update({
            other_id: {"points": 1, "learning_rate": 1} for other_id in list(SPORTS)[-3:]}))

        def hurt_team() -> None:
            for hurt_athlete in game.team[:3]:
                hurt_athlete.heal()
                game.hurt_athlete(athlete=hurt_athlete, health_type="illness", time_absent=2)

        while len(game.team) < 3:
            game.team.append(Athlete(copy.deepcopy(athlete.export_dict())))
        for other_athlete in game.team:
            other_athlete.heal()
        self.check_unlocked(game, "hurt_team", hurt_team)

        def retire() -> None:
            game.win_medal(
                sport_id=sport_id, athlete_id=athlete.id, type="bronze", edition=1)
            game.remove_from_team(athlete=athlete, new_team=game.retired_team)

        self.check_unlocked(game, "retired_champion", retire)

        def buy_rooms() -> None:
            for room_id in ROOMS_EVOLUTION_DICT:
                game.sports_complex.buy_room(room_id=room_id)

        self.check_unlocked(game, "all_rooms", buy_rooms)

        # The contracts are counted when they are fulfilled
        goal = {"type": "money", "target": 10, "baseline": 0, "done": False}
        game.money = 5
        game.contracts = [
            {**goal, "sponsor": "mcduck", "deadline": 999, "bonus": 1, "penalty": 1, "advance": 1}
            for _ in range(5)]

        def fulfil_contracts() -> None:
            game.money = 20
            check_goals(GAME=game)

        self.check_unlocked(game, "contracts", fulfil_contracts)

    def test_prodigy_is_far_better_than_the_other_recruits(self):
        for seed in range(30):
            rd.seed(seed)
            game = prepare_game(year=6 + seed)
            recruits = [generate_athlete(GAME=game) for _ in range(6)]
            add_talented_recruit(GAME=game, bonus=0.18)
            prodigy = game.team[-1]
            main_sport = prodigy.get_main_sport(list_sports=game.unlocked_sports)
            self.assertEqual(prodigy.sports[main_sport]["learning_rate"], LEARNING_RATE_DOUBLE_FLAME)
            for stat in SPORTS[main_sport].stats:
                self.assertGreaterEqual(prodigy.stats[stat]["learning_rate"], LEARNING_RATE_FLAME)
            self.assertEqual(prodigy.gender, "female")
            self.assertGreater(prodigy.sports[main_sport]["points"], max(
                sport["points"] for athlete in recruits for sport in athlete.sports.values()))

    def test_time_left_in_a_negotiation(self):
        for number_sports, category, heritage, time_expected in (
                (1, 1, "", 1), (2, 1, "", 12), (2, 2, "", 20), (2, 1, "network", 10)):
            with self.subTest(number_sports=number_sports, category=category, heritage=heritage):
                game = prepare_game()
                game.heritage = heritage
                sports = [
                    sport_id for sport_id, sport in SPORTS.items() if sport.category == category]
                others = [sport_id for sport_id in SPORTS if sport_id != sports[-1]]
                game.sports_unlocking_progress = {
                    sport_id: 1 for sport_id in others[:number_sports]}
                # The same duration is displayed before the choice of the sport
                self.assertEqual(game.get_lobbying_time(sports[-1]), time_expected)
                game.sports_unlocking_progress[sports[-1]] = START_LOBBYING
                self.assertEqual(game.get_lobbying_time(sports[-1]), time_expected)
                # The displayed time is always the real one
                for time_left in range(time_expected, 0, -1):
                    self.assertEqual(game.get_lobbying_time(sports[-1]), time_left)
                    self.assertNotIn(sports[-1], game.unlocked_sports)
                    game.progress_in_research(
                        progress=game.get_lobbying_progress(sport_id=sports[-1]))
                self.assertIn(sports[-1], game.unlocked_sports)

    def test_progress_of_the_first_athlete(self):
        game = prepare_game(number_athletes=2, year=3)
        self.assertEqual(game.get_first_athlete_progress(), {})
        athlete = game.team[0]
        game.first_athlete_id = athlete.id
        sport_id, stat = game.first_sport, SPORTS[game.first_sport].stats[0]
        for skill_id, activity_id, skills in (
                (sport_id, f"sports_1_{sport_id}_training_1", athlete.sports),
                (stat, f"stats_{stat}_1", athlete.stats)):
            skills[skill_id]["points"] = points = 5
            athlete.current_planning = [activity_id] * 3
            game.go_to_next_trimester()
            game = Game(game.export_dict())
            athlete = game.get_first_athlete()
            progress = game.get_first_athlete_progress()
            # The training of a sport also improves its skills
            self.assertIn(skill_id, progress)
            self.assertEqual(
                points + progress[skill_id], athlete.get_skills()[skill_id]["points"])
            # The progress is visible
            self.assertGreaterEqual(progress[skill_id], 1)

        # The dialogs only talk about the progress of the athlete who is there
        game.team.pop(0)
        self.assertEqual(game.get_first_athlete_progress(), {})

    def test_achievements_are_not_in_the_report(self):
        game = prepare_game()
        game.trimester_report = [{"code": "achievement", "parameters": {"ACHIEVEMENT": "money"}}]
        # The report of an old save
        game = Game(game.export_dict())
        self.assertEqual(game.trimester_report, [])

        game.money = 10**6
        with mock.patch("tools.olympe.USER_DATA", mock.Mock(
                achievements=[], new_achievements=[], seen_dialogs=[])) as user_data:
            update_achievements(GAME=game)
            self.assertIn("money", user_data.new_achievements)
            self.assertEqual(user_data.new_achievements, user_data.achievements)
            # Each one is only notified once
            user_data.new_achievements = []
            update_achievements(GAME=game)
            self.assertEqual(user_data.new_achievements, [])
        self.assertEqual(game.trimester_report, [])

    def test_achievements_of_the_story(self):
        game = prepare_game(year=8)
        game.seen_dialogs = [
            "icarus_lawyer", "icarus_cook", "icarus_journalist", "icarus_carpenter"]
        for achievement_id, dialog_id in (
                ("icarus", "icarus_coach"), ("bad_potion", "diana_potions_bad"),
                ("no_money", "hector_no_money")):
            self.assertIn(dialog_id, DIALOGS_DICT["french"])
            self.check_unlocked(
                game, achievement_id, partial(game.seen_dialogs.append, dialog_id))

    def test_achievements_of_the_decisions(self):
        dict_dialogs = {
            get_dilemma_dialog(dilemma_id=dilemma_id, choice_index=index): (dilemma_id, index)
            for dilemma_id, dilemma in DILEMMAS_DICT.items()
            for index in range(len(dilemma["choices"]))}
        for achievement_id, dialog_id in DIALOGS_DILEMMAS.items():
            dilemma_id, choice_index = dict_dialogs[dialog_id]
            choice = DILEMMAS_DICT[dilemma_id]["choices"][choice_index]
            game = prepare_game(year=8)
            user_data = mock.Mock(achievements=[], new_achievements=[], seen_dialogs=[])
            with self.subTest(achievement_id=achievement_id), \
                    mock.patch("tools.olympe.USER_DATA", user_data), \
                    mock.patch("tools.dilemmas.USER_DATA", user_data):
                # Nothing is won with a failure, but the same decision can come back later
                for value in ([0.99] if "probability" in choice else []) + [0]:
                    self.assertNotIn(achievement_id, user_data.new_achievements)
                    begin_dilemma(GAME=game, dilemma_id=dilemma_id)
                    with mock.patch("tools.dilemmas.rd.random", return_value=value):
                        solve_dilemma(GAME=game, choice_index=choice_index)
                self.assertIn(achievement_id, user_data.new_achievements)

    def test_levels_of_the_activities_are_grouped(self):
        self.addCleanup(TEXT.change_language, TEXT.language)
        for language in ("french", "english"):
            TEXT.change_language(language)
            game = prepare_game()
            sport_id = game.first_sport
            list_ids = [
                "vacation", f"sports_1_{sport_id}_training_1", f"sports_1_{sport_id}_training_3",
                "stats_strength_2", "stats_strength_speed", "charm_job_1", "charm_job_2",
                f"competition_national_{sport_id}_1", f"competition_world_{sport_id}_1",
                # The current activity is added at the end
                f"sports_1_{sport_id}_training_2"]
            groups = {
                category: group_activities([
                    activity_id for activity_id in list_ids
                    if ACTIVITIES[activity_id].category == category])
                for category in ("break", "sports", "stats", "job", "competition")}
            get_name = get_activity_name_or_description

            sport = TEXT.sports[sport_id]["name"]
            self.assertEqual([group["name"] for group in groups["sports"]], [sport])
            self.assertEqual(
                [activity_id[-1] for activity_id, _ in groups["sports"][0]["options"]],
                ["1", "2", "3"])
            self.assertEqual([group["name"] for group in groups["competition"]], [sport])
            self.assertEqual(
                [text for _, text in groups["competition"][0]["options"]],
                [TEXT.competitions["types"][name] for name in ("national", "world")])
            # A second skill is an option of the first one
            self.assertEqual([group["name"] for group in groups["stats"]], [TEXT.stats["strength"]])
            self.assertEqual(
                [text for _, text in groups["stats"][0]["options"]],
                [get_name("stats_strength_2").split(" - ")[1], f"+ {TEXT.stats['speed']}"])
            # The level stays in the name when there is not any choice
            self.assertEqual(
                group_activities(["stats_strength_2"])[0]["name"], get_name("stats_strength_2"))
            sport_ids = [group["sport_id"] for groups in groups.values() for group in groups]
            self.assertEqual(sport_ids.count(sport_id), 2)
            self.assertEqual(len(groups["job"]), 2)
            self.assertEqual(groups["break"][0]["name"], get_name("vacation"))

    def test_default_activity_of_each_category(self):
        game = prepare_game()
        athlete = game.team[0]
        sport_id = next(
            sport_id for sport_id, sport in SPORTS.items()
            if sport.category == 1 and len(sport.stats) == 1 and "strength" not in sport.stats)
        other_sport = next(
            other_id for other_id, sport in SPORTS.items()
            if sport.category == 1 and other_id != sport_id)
        game.sports_unlocking_progress = {sport_id: 1, other_sport: 1}
        athlete.sports = {
            other_sport: {"points": 5, "learning_rate": 1},
            sport_id: {"points": 45, "learning_rate": 1}}
        stat = SPORTS[sport_id].stats[0]

        def get_default(list_ids: list[str]) -> str:
            group = get_default_group(
                GAME=game, athlete=athlete, list_groups=group_activities(list_ids))
            return get_default_option(
                athlete=athlete, group=group, activity_pos_in_planning=0)

        trainings = [
            f"sports_1_{key}_training_{level}"
            for key in (other_sport, sport_id) for level in range(1, 5)]
        stats = [f"stats_{key}_{level}" for key in ("strength", stat) for level in range(1, 5)]
        # The main sport and its skill, with the highest level which is useful
        for points, level in ((5, 1), (25, 2), (45, 3), (65, 4), (MAX_XP, 4)):
            athlete.sports[sport_id]["points"] = max(points, 6)
            athlete.stats[stat]["points"] = points
            with self.subTest(points=points):
                self.assertEqual(
                    get_default(trainings), f"sports_1_{sport_id}_training_{level}")
                self.assertEqual(get_default(stats), f"stats_{stat}_{level}")
        self.assertEqual(
            get_default(["vacation", "cryotherapy_1", "cryotherapy_2"]), "vacation")

    def test_reputation_expected_after_the_planning(self):
        game = prepare_game()
        athlete = game.team[0]
        athlete.trait, athlete.reputation = "", 100
        self.assertEqual(athlete.get_virtual_reputation(["vacation"] * 3), 100)
        after_one = athlete.get_virtual_reputation(["interview"])
        after_three = athlete.get_virtual_reputation(["interview"] * 3)
        self.assertGreater(after_one, 100)
        # The more the athlete is famous, the less an interview is useful
        self.assertLess(after_three - 100, 3 * (after_one - 100))
        self.assertEqual(athlete.reputation, 100)
        athlete.current_planning = ["interview"] * 3
        text = get_activity_effects_text(
            GAME=game, athlete=athlete, activity=ACTIVITIES["interview"],
            activity_pos_in_planning=2)
        self.assertIn(f"-> {round(after_three)}", text)

    def test_report_mentions_the_athletes_who_recover(self):
        for health_type, treatment in (("illness", "convalescence_2"), ("injury", "reeducation_2")):
            # The last trimester of absence, a treatment, and an absence which goes on
            for time_absent, activity_id, is_healed in (
                    (1, "vacation", True), (2, treatment, True), (3, "vacation", False)):
                with self.subTest(health_type=health_type, time_absent=time_absent):
                    game = prepare_game()
                    game.unlocked_modes = [
                        mode for mode in game.unlocked_modes if mode not in ("illness", "injury")]
                    athlete = game.team[0]
                    game.hurt_athlete(
                        athlete=athlete, health_type=health_type, time_absent=time_absent)
                    health_issue = athlete.health["type_injury"]
                    athlete.current_planning = [activity_id] * 3
                    game.go_to_next_trimester()

                    self.assertEqual(athlete.is_hurt, not is_healed)
                    events = [
                        event["parameters"] for event in game.trimester_report
                        if event["code"] == f"{health_type}_healed"]
                    self.assertEqual(events, [
                        {"NAME": athlete.full_name, "HEALTH": health_issue}] * is_healed)
                    if is_healed:
                        text = get_report_text(GAME=game)
                        self.assertIn(TEXT.injuries[health_issue].lower(), text)
                        self.assertNotIn("[", text)

    def test_ranks(self):
        self.assertEqual("".join(RANKS), "HGFEDCBAS")
        for index, rank in enumerate(RANKS):
            self.assertEqual(convert_points_to_tier_rank(10 * index), (rank, 0))
            self.assertEqual(convert_points_to_tier_rank(10 * index + 9.5), (rank, 9.5))
        # The last rank can be full
        self.assertEqual(convert_points_to_tier_rank(MAX_XP), ("S", 10))

    def test_levels_of_the_trainings(self):
        for level, first_rank, last_rank in (
                (1, "H", "D"), (2, "F", "B"), (3, "D", "A"), (4, "B", "S")):
            with self.subTest(level=level):
                useful_ranks = [
                    rank for index, rank in enumerate(RANKS) if compute_xp_gain(
                        current_xp=10 * index + 5, fatigue=0, factor=1, learning_rate=1,
                        level_activity=level) > 0]
                self.assertEqual(
                    useful_ranks, RANKS[RANKS.index(first_rank):RANKS.index(last_rank) + 1])

                # The end of the last rank is really reached, even without any talent
                points = 10 * RANKS.index(first_rank)
                for _ in range(200):
                    points += compute_xp_gain(
                        current_xp=points, fatigue=0.5, factor=1, learning_rate=1,
                        level_activity=level)
                self.assertAlmostEqual(points, 10 * (RANKS.index(last_rank) + 1))

        # The sports of all the levels can be trained until the rank S
        for sport_id, sport in SPORTS.items():
            for level in range(1, 5):
                self.assertIn(f"sports_{sport.category}_{sport_id}_training_{level}", ACTIVITIES)
        activities_rooms = {
            activity_id for levels in ROOMS_EVOLUTION_DICT.values() for room in levels.values()
            for activity_id in room.get("unlocked_activities", [])}
        for activity_id in ("sports_1_training_4", "sports_2_training_4", "sports_3_training_4"):
            self.assertIn(activity_id, activities_rooms)

    def test_skills_of_the_old_saves(self):
        game = prepare_game()
        game.objectives = [
            {"type": "skill_rank", "target": 60, "baseline": 0, "done": False},
            {"type": "money", "target": 100, "baseline": 0, "done": False}]
        game.sports_complex.rooms_bought["sports_3_room"] = Room(
            {"id": "sports_3_room", "current_level": 1})
        data = json.loads(json.dumps(game.export_dict()))
        # The new saves are not modified
        self.assertEqual(
            Game(data).team[0].export_dict()["sports"], game.team[0].export_dict()["sports"])

        del data["max_xp"]
        skill = data["team"][0]["stats"]["speed"]
        # Rank A with two flames, on the previous scale
        skill.update(points=55, learning_rate=2)
        data["team"][0]["stats"]["strength"].update(points=OLD_MAX_XP, learning_rate=1.5)
        data["unlocked_activities"] = ["sports_3_training_1"]
        game = Game(copy.deepcopy(data))
        stats = game.team[0].stats
        self.assertEqual(convert_points_to_tier_rank(stats["speed"]["points"]), ("A", 5))
        self.assertEqual(stats["speed"]["learning_rate"], LEARNING_RATE_DOUBLE_FLAME)
        self.assertEqual(
            stats["strength"], {"points": MAX_XP, "learning_rate": LEARNING_RATE_FLAME})
        self.assertEqual([goal["target"] for goal in game.objectives], [80, 100])
        self.assertIn("sports_3_training_2", game.unlocked_activities)
        # They are converted only once
        self.assertEqual(Game(game.export_dict()).team[0].stats, stats)

    def test_decision_about_an_athlete_who_leaves(self):
        game = prepare_game(year=9)
        begin_dilemma(GAME=game, dilemma_id="athletes_quarrel")
        concerned = game.get_athlete_from_id(athlete_id=game.dilemma["athlete_id"])
        other = next(athlete for athlete in game.team if athlete is not concerned)
        game.fire_athlete(athlete_id=other.id)
        self.assertNotEqual(game.dilemma, {})
        game.fire_athlete(athlete_id=concerned.id)
        self.assertEqual(game.dilemma, {})

    def test_unknown_information_is_hidden(self):
        self.addCleanup(TEXT.change_language, TEXT.language)
        TEXT.change_language("french")
        game = prepare_game(year=17)
        words = {
            "reputation": "followers", "fatigue": "atigue", "illness": "aladies",
            "injury": "lessures"}
        list_modes = []
        for mode in [None, *words]:
            list_modes += [mode] if mode is not None else []
            game.unlocked_modes = list(list_modes)
            for trait in TRAITS:
                description = get_trait_description(GAME=game, trait=trait)
                for word_mode, word in words.items():
                    if word_mode not in list_modes:
                        self.assertNotIn(word, description, (trait, list_modes))
        # Everything is known at the end
        self.assertEqual(
            get_trait_description(GAME=game, trait="cautious").replace("\u00a0", " "),
            "Blessures et maladies -50 %, mais performances -2 %")

        self.assertEqual(get_groups(GAME=game)["hurt"], "Malades ou blessés")
        game.unlocked_modes = ["fatigue", "illness"]
        self.assertEqual(get_groups(GAME=game)["hurt"], "Malades")
        game.unlocked_modes = ["fatigue"]
        self.assertNotIn("hurt", get_groups(GAME=game))

    def test_no_relapse_just_after_the_recovery(self):
        game = prepare_game()
        game.unlocked_modes += ["illness", "injury"]
        healed, healthy = game.team[:2]
        game.hurt_athlete(athlete=healed, health_type="illness", time_absent=1)
        for athlete in game.team:
            athlete.current_planning = ["vacation"] * 3
        with mock.patch.object(Athlete, "get_probability_injury", return_value=0), \
                mock.patch.object(Athlete, "get_probability_illness", return_value=1):
            game.go_to_next_trimester()
            self.assertFalse(healed.is_hurt)
            self.assertTrue(healthy.is_ill)
            # The protection only lasts one trimester
            game.go_to_next_trimester()
            self.assertTrue(healed.is_ill)

    def test_treatments_are_as_restful_as_holidays(self):
        holidays = ACTIVITIES["vacation"]
        for activity_id in [
                "convalescence_1", "convalescence_2", "reeducation_1", "reeducation_2"]:
            with self.subTest(activity_id=activity_id):
                game = prepare_game()
                athlete = game.team[0]
                activity = ACTIVITIES[activity_id]
                game.hurt_athlete(
                    athlete=athlete, health_type=activity.healed_health_type, time_absent=3)
                self.assertLessEqual(
                    activity.get_gain_fatigue(athlete),
                    3 * holidays.get_gain_fatigue(athlete) + 1e-9)
                self.assertLessEqual(
                    activity.get_gain_injury_risk(athlete),
                    3 * holidays.get_gain_injury_risk(athlete) + 1e-9)
                athlete.fatigue = 0.8
                activity.apply_activity(athlete=athlete, game=game)
                self.assertAlmostEqual(athlete.fatigue, 0.35)

    def test_personal_template(self):
        game = prepare_game()
        sport_id = game.first_sport
        planning = [f"sports_1_{sport_id}_training_2", "vacation", "interview"]
        save_template(GAME=game, planning=planning)
        save_template(GAME=game, planning=planning)
        self.assertEqual(len(game.planning_templates), 1)
        number_athletes = apply_template(
            GAME=game, list_athletes=game.team, template=game.planning_templates[0])
        self.assertEqual(number_athletes, 4)
        self.assertEqual(game.team[0].current_planning[1:], planning[1:])

        # It can be deleted, without any effect on the athletes
        delete_template(GAME=game, template=list(game.planning_templates[0]))
        self.assertEqual(game.planning_templates, [])
        self.assertEqual(game.team[0].current_planning[1:], planning[1:])

    def test_no_template_is_forgotten(self):
        game = prepare_game()
        activities = ["vacation", "basic_job", "interview"]
        plannings = [
            [first, second, third]
            for first in activities for second in activities for third in activities]
        screen = mock.Mock(GAME=game)
        for planning in plannings[:MAX_PLANNING_TEMPLATES + 1]:
            screen.athlete.current_planning = planning
            with mock.patch("screens.schedule.USER_DATA"):
                ScheduleScreen.save_planning(screen)
        # The user is told to delete one of them
        self.assertEqual(game.planning_templates, plannings[:MAX_PLANNING_TEMPLATES])
        self.assertEqual(
            screen.create_message_popup.call_args.kwargs["title"], TEXT.plannings["full_title"])
        delete_template(GAME=game, template=plannings[0])
        save_template(GAME=game, planning=planning)
        self.assertEqual(game.planning_templates[-1], planning)

    def test_planning_is_given_back_after_an_injury(self):
        game = prepare_game()
        athlete = game.team[0]
        planning = ["vacation", "basic_job", "interview"]
        athlete.current_planning = list(planning)
        game.hurt_athlete(athlete=athlete, health_type="injury", time_absent=1)
        self.assertNotEqual(athlete.current_planning, planning)
        athlete = Athlete(json.loads(json.dumps(athlete.export_dict())))
        athlete.reduce_time_absent()
        self.assertEqual(athlete.current_planning, planning)


class TestTraitsAndHeritage(unittest.TestCase):

    def test_traits(self):
        for trait in TRAITS:
            self.assertIn(trait, TEXT.traits)
            # Each trait has a bonus and a flaw
            self.assertEqual(len(TRAITS[trait]), 2)
        # The athletes of the old saves always receive the same trait
        old_athlete = {"id": "abc", "sports": {}, "stats": {}}
        self.assertEqual(Athlete(old_athlete).trait, Athlete(old_athlete).trait)
        self.assertIn(Athlete(old_athlete).trait, TRAITS)

    def test_trait_of_the_first_athlete_is_revealed(self):
        game = prepare_game(year=5)
        first, other = game.team[:2]
        for athlete in game.team[1:]:
            athlete.trait = "tireless"
        first.trait, salary = "", first.salary
        game.seen_dialogs = []
        self.assertEqual(Game(json.loads(json.dumps(game.export_dict()))).team[0].trait, "")

        game.trimester_report = []
        finish_dialog(GAME=game, dialog_code="hector_recruit")
        self.assertIn(first.trait, TRAITS)
        self.assertNotIn("salary", TRAITS[first.trait])
        self.assertEqual(first.salary, salary)
        self.assertEqual(other.trait, "tireless")
        codes = [element["code"] for element in game.trimester_report]
        self.assertEqual(codes.count("trait_revealed"), 1)

        # The saves made after the introduction of the traits are repaired
        trait, first.trait = first.trait, ""
        loaded = Game(json.loads(json.dumps(game.export_dict())))
        self.assertEqual(loaded.team[0].trait, trait)

    def test_heritage(self):
        for heritage, money in [("money", 30000), ("experience", 0), ("network", 0), ("", 0)]:
            USER_DATA.game_1 = None
            USER_DATA.start_new_game(difficulty="easy", heritage=heritage)
            self.assertEqual(USER_DATA.game_1.money, money)
            self.assertEqual(USER_DATA.game_1.heritage, heritage)

    def test_endless_mode_is_harder(self):
        from tools.fight import get_rivals_factor
        game = prepare_game(year=17)
        factor = get_rivals_factor(GAME=game)
        game.ending, game.ending_edition = "olympe", 4
        self.assertGreater(get_rivals_factor(GAME=game), factor)
        launch_new_phase(GAME=game)
        self.assertEqual(game.ending_edition, 4)


class TestNavigation(unittest.TestCase):

    def test_menus_follow_the_story(self):
        game = start_game(difficulty="medium")
        self.assertEqual(list(get_navigation_menus(GAME=game)), ["game"])
        game = prepare_game()
        self.assertEqual(
            list(get_navigation_menus(GAME=game)),
            ["game", "team", "sports_complex", "sports_menu"])

    def test_rivals_are_not_allies(self):
        game = prepare_game()
        allies = list(game.allies)
        finish_dialog(GAME=game, dialog_code="hector_hesperia")
        self.assertIn("midas", game.unlocked_characters)
        self.assertEqual(game.allies, allies)

    def test_new_characters_are_not_revealed(self):
        game = prepare_game(number_athletes=1, year=5)
        game.unlocked_characters, game.seen_dialogs = ["hector"], []
        for dialog_id in ("ariane_interviews", "diana_hospital", "icarus_lawyer"):
            with self.subTest(dialog_id=dialog_id):
                game.notifications_list = [dialog_id]
                self.assertEqual(get_waiting_character_name(GAME=game), "???")
                finish_dialog(GAME=game, dialog_code=dialog_id)
                game.notifications_list = [dialog_id]
                self.assertNotEqual(get_waiting_character_name(GAME=game), "???")
        game.notifications_list = ["hector_fire"]
        self.assertEqual(get_waiting_character_name(GAME=game), "Hector")

    def test_characters_before_the_planning(self):
        # The first time that the money is missing, Hector explains what to do
        game = prepare_game(number_athletes=1, year=3)
        game.trimester, game.money, game.dilemma = 3, 0, {}
        game.unlocked_modes.append("fatigue")
        athlete = game.team[0]
        athlete.fatigue = 0.95
        for notifications, dilemma, character_id in (
                (["hector_jobs_activities"], {}, "hector"),
                ([], {"id": "simon_leak", "athlete_id": ""}, "simon"),
                ([], {}, None)):
            with self.subTest(character_id=character_id):
                game.notifications_list, game.dilemma = notifications, dilemma
                self.assertEqual(get_waiting_character(GAME=game), character_id)
                tasks = [task["id"] for task in get_tasks(GAME=game)]
                self.assertEqual("money" in tasks, character_id is None)
                self.assertEqual("tired" in tasks, character_id is None)

                # The planning cannot be changed from other menus, or validated
                screen = mock.Mock(GAME=game)
                screen.check_waiting_character = partial(
                    OlympeScreen.check_waiting_character, screen)
                AthleteScreen.go_to_schedule(screen)
                self.assertEqual(screen.go_to_next_screen.called, character_id is None)
                self.assertEqual(screen.create_message_popup.called, character_id is not None)
                screen.create_message_popup.reset_mock()
                screen.get_warnings.return_value = []
                PlanificationScreen.ask_validate_planning(screen)
                self.assertEqual(screen.validate_planning.called, character_id is None)
                self.assertEqual(screen.create_message_popup.called, character_id is not None)

    def test_tasks(self):
        game = prepare_game()
        game.recrutable_athletes = []
        game.unlocked_modes.append("fatigue")
        game.team[0].fatigue = 0.95
        game.dilemma = {"id": "athletes_quarrel", "athlete_id": game.team[0].id}
        tasks = {task["id"]: task for task in get_tasks(GAME=game)}
        self.assertTrue(tasks["dilemma"]["is_urgent"])
        # The dilemma comes before the planning
        self.assertNotIn("tired", tasks)
        game.notifications_list, game.dilemma = [], {}
        tasks.update({task["id"]: task for task in get_tasks(GAME=game)})
        self.assertEqual(tasks["tired"]["number"], 1)
        for task_id in tasks:
            self.assertIn("todo_" + task_id, TEXT.game)

    def test_rumor_of_the_twins_needs_a_man(self):
        game = prepare_game(year=9)
        game.seen_dialogs.append("ariane_reputation")
        for athlete in game.team:
            athlete.gender = "female"
        self.assertFalse(check_dilemma_conditions(GAME=game, dilemma_id="ariane_rumor"))
        game.team[2].gender = "male"
        self.assertTrue(check_dilemma_conditions(GAME=game, dilemma_id="ariane_rumor"))
        for _ in range(10):
            begin_dilemma(GAME=game, dilemma_id="ariane_rumor")
            self.assertEqual(game.dilemma["athlete_id"], game.team[2].id)

    def test_choices_with_the_name_of_the_athlete(self):
        game = prepare_game()
        for dilemma_id, dilemma in DILEMMAS_DICT.items():
            game.dilemma = {"id": dilemma_id, "athlete_id": game.team[0].id}
            for index in range(len(dilemma["choices"])):
                self.assertNotIn("[", get_choice_label(GAME=game, choice_index=index))

    def test_automatic_inscriptions(self):
        game = prepare_game()
        game.year, game.trimester = 8, 3
        number_athletes = select_best_athletes(GAME=game)
        self.assertGreater(number_athletes, 0)
        self.assertLessEqual(game.compute_total_spent_money_selection(), game.money)
        # Nobody is registered twice
        self.assertEqual(select_best_athletes(GAME=game), 0)


if __name__ == "__main__":
    unittest.main()
