"""
Module with the class of the USER_DATA.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import copy
import math
if __name__ == "__main__":
    import sys
    sys.path.append("../")
    sys.path.append("./")
from typing import Any, Literal
import uuid
from datetime import datetime
import time
import zlib
import random as rd

### Local imports ###

from tools.path import (
    PATH_USER_DATA,
    PATH_SPORTS_ICONS,
    PATH_MEDALS_IMAGES,
    PATH_BACKGROUNDS,
    PATH_ATHLETES_IMAGES,
    PATH_FLAGS_IMAGES,
    PATH_SPORTS,
    PATH_ACTIVITIES,
    PATH_SPORTS_COMPLEX_DICT,
    PATH_ROOMS_DICT,
    PATH_EVENTS,
    PATH_TRAITS,
    get_background_path
)
from tools.basic_tools import (
    load_json_file,
    save_json_file
)

#################
### Constants ###
#################

STRENGTH = "strength"
SPEED = "speed"
TECHNIQUE = "technique"
PRECISION = "precision"
CHARM = "charm"

COUNTRY_NAME = "our_country"
# Country of Midas and Daphnée
COUNTRY_ENEMY = "hesperia"

# Character traits with a bonus and a flaw, associating each effect with its relative variation
TRAITS: dict[str, dict[str, float]] = load_json_file(PATH_TRAITS)

# Fatigue from which the athletes look tired on their portrait
MIN_FATIGUE_TIRED_PORTRAIT = 0.7
# Probability to be injured, as displayed, from which the user is warned
MIN_PROBABILITY_INJURY_WARNING = 0.15

MAX_ATHLETES_TO_SELECT = 3
PRICE_FIGHT_SELECTION = {
    1: 10000,
    2: 50000,
    3: 100000
}
REWARD_FIGHT = {
    1: {
        "gold": 100000,
        "silver": 70000,
        "bronze": 50000
    },
    2: {
        "gold": 500000,
        "silver": 200000,
        "bronze": 100000
    },
    3: {
        "gold": 1000000,
        "silver": 700000,
        "bronze": 500000
    }
}
# Rewards for each type of competition, category of sport and position
REWARD_COMPETITION = {
    "national": {
        1: {1: 21000, 2: 15000, 3: 10000},
        3: {1: 180000, 2: 120000, 3: 80000}
    },
    "continental": {
        1: {1: 40000, 2: 28000, 3: 18000},
        2: {1: 140000, 2: 95000, 3: 65000},
        3: {1: 295000, 2: 200000, 3: 140000}
    },
    "world": {
        1: {1: 60000, 2: 45000, 3: 32000},
        2: {1: 225000, 2: 150000, 3: 105000},
        3: {1: 455000, 2: 320000, 3: 225000}
    }
}
# All the competitions take place at the same time, except during the years of the FIGHT
TRIMESTER_COMPETITIONS = 3

### Rivals ###

NUMBER_RIVALS = 9
# Minimum and maximum levels, between 0 and 1, of the rivals of the FIGHT for each category of sport
LEVELS_RIVALS_FIGHT = {
    1: (0.18, 0.71),
    2: (0.3, 0.77),
    3: (0.4, 0.82)
}
# Level of the rivals in the competitions, compared to the FIGHT for the same category of sport. The
# strongest rivals, with the ratios below, have to stay weaker than the winner of the FIGHT
RATIO_COMPETITION_FIGHT = {
    "national": {1: 0.55, 3: 0.68},
    "continental": {1: 0.65, 2: 0.7, 3: 0.76},
    "world": {1: 0.75, 2: 0.8, 3: 0.84}
}
# One of the rivals is better than the other ones, up to this ratio of their maximum level
RATIO_FAVOURITE = 1.08
MAX_LEVEL_RIVALS_COMPETITION = 0.95
# Reinforcement of the rivals for each victory of the user in the same competition
TITLE_PER_VICTORY = 0.02
MAX_TITLES = 3
# Between two ranks, from H to S
POINTS_PER_RANK = 10
# Number of trimesters without any victory to forget one of them
# There is not any competition during the year of the FIGHT, so the title is kept for two years
TIME_TITLE_FORGOTTEN = 9
FACTOR_RIVALS_DIFFICULTY = {
    "easy": 0.9,
    "medium": 1,
    # The athletes of the user are already weaker in this mode
    "difficult": 0.97
}
# The other countries discover the first sport during the first edition, then their level increases
# with the one that the athletes of the user can reach in their sports complex
FACTORS_RIVALS_FIRST_EDITIONS = {1: 0.56, 2: 0.65, 3: 0.8, 4: 0.9}
# Same increase for the competitions before each edition. It is smaller because their rivals are
# already weaker, so that the three types of competitions stay useful
FACTORS_COMPETITIONS_FIRST_EDITIONS = {2: 0.8, 3: 0.9, 4: 0.95}
# Reinforcement of the rivals for each edition after the end of the story
FACTOR_RIVALS_ENDLESS = 0.04
# Reinforcement of the rivals for the best medal of the user in the same sport during each of the
# last editions
PRESTIGE_MEDALS = {"gold": 0.05, "silver": 0.03, "bronze": 0.02}
NUMBER_EDITIONS_PRESTIGE = 4
MAX_PRESTIGE = 0.2
# Weakening of the rivals caused by the secret activities
MAX_RIVALS_MALUS = 0.15
PROBABILITY_SCANDAL = 0.15
RATIO_REPUTATION_LOST_SCANDAL = 0.4

COUNTRIES_STRENGTH = {
    "acheron": 0.95,
    "asphodelia": 0.9,
    "cocytusia": 0.92,
    "erebonia": 1,
    "hesperia": 1.08,
    "letheia": 0.94,
    "leucius": 0.97,
    "lugentia": 0.88,
    "melinoria": 0.98,
    "mournia": 0.86,
    "nereida": 1.02,
    "noxia": 1,
    "phlegethos": 1.04,
    "stygia": 1.06,
    "thanatara": 1.03
}

### New game after an ending ###

HERITAGE_MONEY = 30000
HERITAGE_EXPERIENCE = 0.1
HERITAGE_NETWORK = 1.25

### Performance ###

# Weights of the level in the sport and in the related stats
WEIGHT_SPORT_PERFORMANCE = 0.6
WEIGHT_STATS_PERFORMANCE = 0.4
# Loss of performance when the athlete is exhausted
FATIGUE_PERFORMANCE_FACTOR = 0.3
RANDOM_PERFORMANCE_DEVIATION = 0.05
FATIGUE_FIGHT = 0.15

### Health ###

ILLNESS = "illness"
INJURY = "injury"
# From the best one to the worst one
ORDER_MEDALS = ["gold", "silver", "bronze"]

# Possible duration in trimesters for each health issue
ILLNESSES_DICT = {
    "illness_gastroenteritis": (1, 1),
    "illness_flu": (1, 2),
    "illness_bronchitis": (2, 3),
    "illness_mononucleosis": (2, 4)
}
INJURIES_DICT = {
    "injury_sprain": (1, 1),
    "injury_tendinitis": (1, 2),
    "injury_muscle_tear": (2, 3),
    "injury_fracture": (3, 4)
}
BASE_PROBABILITY_ILLNESS = 0.025
FATIGUE_PROBABILITY_ILLNESS = 0.12
FACTOR_PROBABILITY_INJURY = 0.35
# Points lost in all the skills except the charm, for each trimester of absence
POINTS_LOST_INJURY = 3
# Events of the report which only exist in the old saves
OLD_REPORT_CODES = ("achievement", "competition_first", "competition_won", "competition_lost")
# Characters met during the story, but who work for the rivals
CHARACTERS_HESPERIA = ("midas", "daphne")

DEFAULT_HEALTH_DICT = {
    "is_hurt": False,
    "type_injury": "",
    "time_absent": 0
}
DEFAULT_STAT_DICT = {
    "points": 0,
    "learning_rate": 1
}
DEFAULT_STATS_DICT = {
    STRENGTH: copy.deepcopy(DEFAULT_STAT_DICT),
    SPEED: copy.deepcopy(DEFAULT_STAT_DICT),
    TECHNIQUE: copy.deepcopy(DEFAULT_STAT_DICT),
    PRECISION: copy.deepcopy(DEFAULT_STAT_DICT),
    CHARM: copy.deepcopy(DEFAULT_STAT_DICT)
}
# From the worst one to the best one
RANKS = ["H", "G", "F", "E", "D", "C", "B", "A", "S"]
MIN_LEVEL_ATHLETE = 0.2
MIN_LEVEL_SPECIALIST = 0.4
MIN_LEVEL_BI_SPECIALIST = 0.6

NUMBER_ACTIVITIES_PER_TRIMESTER = 3

### Experience ###

MAX_XP: int = len(RANKS) * POINTS_PER_RANK
# Before the ranks G and H, the scale began with the rank F
OLD_MAX_XP = 70
OLD_LEARNING_RATES = {1.5: 1.25, 2: 1.5}
# First and last ranks for which each level of training is useful
RANKS_TRAININGS = {1: ("H", "D"), 2: ("F", "B"), 3: ("D", "A"), 4: ("B", "S")}
# Gain of each level of training, with a factor of 1, for a beginner without any fatigue. An athlete
# has to reach the last rank of a level after the next sports complex becomes available
GAINS_TRAININGS = {1: 1.1, 2: 2.2, 3: 3.8, 4: 4.6}
# Gain of the activities without any level, such as the jobs and the competitions
GAIN_NO_LEVEL = 2
# The progress slows down until this number of points, which is more than the maximum so that it can
# always be reached
POINTS_NO_PROGRESS = 100
# Speed of the progress with one flame, and with two flames
LEARNING_RATE_FLAME = 1.25
LEARNING_RATE_DOUBLE_FLAME = 1.5
FACTOR_XP_SPORT_COMPETITION = 1
FACTOR_XP_SPORT_SPORT = 1.5
FACTOR_XP_STAT_SPORT = 0.5
FACTOR_XP_STAT_STAT = 1.8
FACTOR_XP_FIRST_STAT_STAT = 1.35
FACTOR_XP_SECOND_STAT_STAT = 0.9
FACTOR_XP_STAT_JOB_1 = 0.3
FACTOR_XP_STAT_JOB_2 = 0.5

SPORTS_COMPLEX_EVOLUTION_DICT = load_json_file(PATH_SPORTS_COMPLEX_DICT)
ROOMS_EVOLUTION_DICT = load_json_file(PATH_ROOMS_DICT)

NB_YEARS_BETWEEN_EDITION = 4
# Activities performed by Diana in the massage room
MASSAGES = ["massage", "therapeutic_massage", "reeducation_1", "reeducation_2"]

FACTOR_SPONSOR_REPUTATION = 45
# To increase when the drawings change, since the portraits are saved on the phones
VERSION_PORTRAITS = 2
MAX_REPUTATION = 1000
MIN_GAIN_REPUTATION_INTERVIEW = 2
MAX_GAIN_REPUTATION_INTERVIEW = 30
# Part of the reputation forgotten by the public each trimester
RATIO_REPUTATION_FORGOTTEN = 0.01
# Reputation obtained for a victory depending on the category of the sport
REPUTATION_FIGHT = {1: 50, 2: 100, 3: 200}
REPUTATION_COMPETITION = {1: 15, 2: 30, 3: 60}
RATIO_REPUTATION_POSITION = {1: 1, 2: 0.7, 3: 0.5}
REPUTATION_LOST_DEFEAT = 5

# Number of trimesters needed by Narcisse to unlock a sport, 3 years or 5 years
TIME_NUMBER_TRIMESTERS_LOBBYING = {
    1: 3 * 4,
    2: 5 * 4
}
# Progress given to a sport to begin its negotiation
START_LOBBYING = 0.001
# Room needed to unlock the official sports, that do not require any lobbying
ROOM_SPORTS_CATEGORY_3 = "sports_3_room"
# Dialog introducing the sports of the second category
DIALOG_SPORTS_CATEGORY_2 = "narcisse_sports_2"
# Dialog introducing the missions of Olympe
DIALOG_OBJECTIVES = "olympe_missions"

### Ages ###

# All the athletes are adults
MIN_AGE_ATHLETE = 18

AGE_BEGIN_GROW_OLD = 30
# The physical potential is the part of the maximum level that the athlete can reach.
# Each year, it loses this value multiplied by the number of years over the limit.
POTENTIAL_LOST_GROW_OLD = 0.003
MIN_PHYSICAL_POTENTIAL = 0.3
# The other stats never decline, contrary to these ones and to the sports
PHYSICAL_STATS = [STRENGTH, SPEED]
AGE_RETIREMENT = 45
# Probability to retire at the beginning of the year for each year over the limit
PROBABILITY_RETIREMENT = 0.25

### Unpaid salaries ###

# Before this year, the first athlete stays in the team even if she is not paid
YEAR_BEGIN_UNPAID_DEPARTURES = 5
# Yearly subsidy of the island, multiplied by the level of the sports complex
SUBSIDY_PER_LEVEL = {"easy": 20000, "medium": 15000, "difficult": 10000}
YEAR_BEGIN_SUBSIDY = 5

### New sports ###

# First rank of the skills which gives some points in a new sport
MIN_RANK_NEW_SPORT = "D"
POINTS_NEW_SPORT_PER_RANK = 8

### Sports complex ###

# Dialogs to see before being able to build the rooms
DIALOGS_UNLOCKING_ROOMS = {
    "sports_complex": "simon_sports_complex",
    "canteen": "simon_first_rooms",
    "polyvalente_room": "simon_first_rooms",
    "hospital": "diana_hospital",
    "massage_room": "diana_massages",
    "cryotherapy_room": "diana_massages",
    "secret_affairs_room": "narcisse_lobbying",
    "sports_3_room": "olympe_medal_2_gold"
}
# Room, and level of this room, where the sponsors can be received
ROOM_SPONSORS = "conference_room"
LEVEL_SPONSORS = 2
# Dialogs introducing the next levels of a room, with the first level concerned
DIALOGS_UNLOCKING_ROOM_LEVELS = {
    "conference_room": (2, "narcisse_sponsors")
}

##############
### Events ###
##############

EVENTS_DICT = load_json_file(PATH_EVENTS)

#################
### Functions ###
#################


def generate_id() -> str:
    unique_id = uuid.uuid4()
    return str(unique_id)


def generate_learning_rates(double_proba=0.05, simple_proba=0.2):
    random_number = rd.random()
    if random_number < double_proba:
        return LEARNING_RATE_DOUBLE_FLAME
    elif random_number < simple_proba:
        return LEARNING_RATE_FLAME
    return 1


def get_rank_limits(first_rank: str, last_rank: str) -> tuple[int, int]:
    """
    Get the points at the beginning of a rank, and at the end of another one.
    """
    return RANKS.index(first_rank) * POINTS_PER_RANK, \
        (RANKS.index(last_rank) + 1) * POINTS_PER_RANK


def convert_old_skills(data: Any) -> Any:
    """
    Adapt the skills of an old save to the ranks G and H: the athletes keep their ranks.

    Parameters
    ----------
    data : Any
        Any part of an old save.

    Returns
    -------
    Any
        Same data, with the new points and the new effect of the flames for all the skills.
    """
    if isinstance(data, list):
        return [convert_old_skills(element) for element in data]
    if not isinstance(data, dict):
        return data
    data = {key: convert_old_skills(value) for key, value in data.items()}
    if "points" in data and "learning_rate" in data:
        data["points"] += MAX_XP - OLD_MAX_XP
        data["learning_rate"] = OLD_LEARNING_RATES.get(
            data["learning_rate"], data["learning_rate"])
    if data.get("type") == "skill_rank" and "target" in data:
        data["target"] += MAX_XP - OLD_MAX_XP
    return data


def convert_points_to_tier_rank(points: float) -> tuple[str, float]:
    points = min(max(points, 0), MAX_XP)
    # The last rank is full with the maximum
    index = min(int(points // POINTS_PER_RANK), len(RANKS) - 1)
    return RANKS[index], points - index * POINTS_PER_RANK


def convert_characteristic_to_display(stat_dict: dict) -> dict:
    value_characteristic = stat_dict["points"]
    learning_rate = stat_dict["learning_rate"]
    tier_rank, level = convert_points_to_tier_rank(value_characteristic)

    return {
        "rank": tier_rank,
        "level": level,
        "learning_rate": learning_rate}

def clamp(value: float, min_value: float = 0, max_value: float = 1) -> float:
    """
    Force a value to stay between two limits.

    Parameters
    ----------
    value : float
        Value to limit.
    min_value : float, optional (default is 0)
        Lowest value allowed.
    max_value : float, optional (default is 1)
        Highest value allowed.

    Returns
    -------
    float
        Limited value.
    """
    return round(min(max(value, min_value), max_value), 4)

def compute_xp_gain(current_xp: float, fatigue: float, factor: int, learning_rate: float, level_activity: int | None = None):
    """
    Compute the gain in experience after an activity.
    
    Parameters
    ----------
    current_xp : float
        Current experience of the athlete in the corresponding skill.
    fatigue : float
        Current fatigue of the athlete. The more the athlete is tired, the less the training will be efficient.
    factor : int
        Factor to multiply the gain in experience. The reference is the gain in sport for activities for sports.
    level_activity : int | None, optional (default is None)
        Level of the activity, when the activity is a sports or stats training.
    
    Returns
    -------
    float
        Gain in experience in the current skill.
    """

    # Take into account the fatigue
    FATIGUE_FACTOR: float = 0.5

    min_xp, max_xp, gain = 0, MAX_XP, GAIN_NO_LEVEL
    if level_activity is not None:
        min_xp, max_xp = get_rank_limits(*RANKS_TRAININGS[level_activity])
        gain = GAINS_TRAININGS[level_activity]
    if not min_xp <= current_xp < max_xp:
        return 0

    gain_xp = factor * learning_rate * gain * (1 - current_xp / POINTS_NO_PROGRESS) * \
        (1 - FATIGUE_FACTOR * fatigue)
    # The training is not useful anymore after its last rank
    return round(min(gain_xp, max_xp - current_xp), 3)

def get_activity_category(activity_id: str) -> str:
    """
    Get the category of an activity.

    Parameters
    ----------
    activity_id : str
        Id of the activity, with or without the name of the sport.

    Returns
    -------
    str
        Code of the category.
    """
    if activity_id in ACTIVITIES:
        return ACTIVITIES[activity_id].category
    # Ids without the name of the sport
    if "sports_" in activity_id:
        return "sports"
    elif "competition_" in activity_id:
        return "competition"
    return "others"

###############
### Classes ###
###############

### Activities ###


class Activity():
    """
    A class to store the data of an activity.
    """

    id: str
    effects: list
    category: str  # "sports", "stats", "press", "job", "secrets", "break", "competition", "others"
    all_trimester: bool
    price: int
    gain: int
    condition: int
    can_be_done_when_ill: bool
    can_be_done_when_hurt: bool

    def __init__(self, dict_to_load: dict):
        self.id = dict_to_load.get("id", "")
        self.effects = dict_to_load.get("effects", [])
        self.category = dict_to_load.get("category", "")
        self.all_trimester = dict_to_load.get("all_trimester", False)
        self.price = dict_to_load.get("price", 0)
        self.gain = dict_to_load.get("gain", 0)
        self.condition = dict_to_load.get("condition", None)
        self.can_be_done_when_ill = dict_to_load.get(
            "can_be_done_when_ill", False)
        self.can_be_done_when_hurt = dict_to_load.get(
            "can_be_done_when_hurt", False)

    @property
    def healed_health_type(self) -> str | None:
        """
        Type of health issue ("illness" or "injury") treated by the activity, if there is one.
        """
        for effect in self.effects:
            if effect[0] in [ILLNESS, INJURY]:
                return effect[0]
        return None

    def can_be_performed(self, athlete: "Athlete") -> bool:
        """
        Indicate whether the athlete is able to perform the activity.

        Parameters
        ----------
        athlete : Athlete
            Athlete supposed to perform the activity.

        Returns
        -------
        bool
            True if the health and the skills of the athlete allow the activity.
        """
        if athlete.is_ill and not self.can_be_done_when_ill:
            return False
        if athlete.is_injured and not self.can_be_done_when_hurt:
            return False

        # The healing activities are useless for the athletes who do not need them
        if self.healed_health_type == ILLNESS and not athlete.is_ill:
            return False
        if self.healed_health_type == INJURY and not athlete.is_injured:
            return False

        return True

    def compute_virtual_progress_previous_activities(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict:
        """
        Compute the state of the athlete after the first activities of the planning.

        Parameters
        ----------
        athlete : Athlete
            Athlete performing the activities.
        activity_pos_in_planning : int
            Number of activities of the planning that are supposed to be already performed.

        Returns
        -------
        dict
            Virtual values of the "stats", the "sports", the "fatigue" and the "injury_risk".
        """
        stats_dict = {
            stat: athlete.stats[stat]["points"] for stat in athlete.stats}
        sports_dict = {
            sport: athlete.sports[sport]["points"] for sport in athlete.sports}
        fatigue = athlete.fatigue
        injury_risk = athlete.injury_risk

        # Apply the virtual effects of the previous activities of the planning
        for position in range(activity_pos_in_planning):
            previous_activity: Activity = ACTIVITIES[athlete.current_planning[position]]

            # An activity lasting all the trimester is performed only once
            if previous_activity.all_trimester and position > 0:
                break

            gain_stats = previous_activity.get_gain_stats(
                athlete=athlete,
                activity_pos_in_planning=position
            )
            for stat in gain_stats:
                stats_dict[stat] += athlete.limit_gain(
                    stat, points=stats_dict[stat], gain=gain_stats[stat])

            gain_sports = previous_activity.get_gain_sports(
                athlete=athlete,
                activity_pos_in_planning=position
            )
            for sport in gain_sports:
                if sport in sports_dict:
                    sports_dict[sport] += athlete.limit_gain(
                        sport, points=sports_dict[sport], gain=gain_sports[sport])

            fatigue = clamp(
                fatigue + previous_activity.get_gain_fatigue(athlete=athlete))
            injury_risk = clamp(
                injury_risk + previous_activity.get_gain_injury_risk(athlete=athlete))

        return {
            "stats": stats_dict,
            "sports": sports_dict,
            "fatigue": fatigue,
            "injury_risk": injury_risk
        }

    def get_gain_stats(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        return {}

    def get_gain_sports(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        return {}

    def get_gain(self, athlete: "Athlete", activity_pos_in_planning: int) -> int:
        return 0

    def get_gain_reputation(self, athlete: "Athlete") -> float:
        return 0

    def get_gain_fatigue(self, athlete: "Athlete") -> float:
        """
        Compute the variation of the fatigue, between -1 and 1, caused by the activity.
        """
        gain_fatigue = sum(
            effect[1] for effect in self.effects if effect[0] == "fatigue")
        # The canteen helps the athletes to be less tired
        if gain_fatigue > 0:
            gain_fatigue *= athlete.fatigue_factor
        return gain_fatigue

    def get_gain_injury_risk(self, athlete: "Athlete") -> float:
        """
        Compute the variation of the injury risk, between -1 and 1, caused by the activity.
        """
        return sum(
            effect[1] for effect in self.effects if effect[0] == "injury_risk")

    def apply_health_effects(self, athlete: "Athlete") -> None:
        for effect in self.effects:
            if effect[0] in [ILLNESS, INJURY] and athlete.health_type == effect[0]:
                if effect[1] == "heal_one_trimester":
                    athlete.reduce_time_absent()
                elif effect[1] == "heal_all":
                    athlete.heal()

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        """
        Apply all the consequences of the activity on the athlete.

        The activities of the planning are applied one after the other, thus the current state
        of the athlete already includes the effects of the previous ones.

        Parameters
        ----------
        athlete : Athlete
            Athlete performing the activity.
        game : Game
            Current game.
        activity_pos_in_planning : int, optional (default is 0)
            Number of activities of the planning not yet included in the state of the athlete.
        """
        # Compute all the gains before applying them since they depend on the fatigue
        gain_stats = self.get_gain_stats(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning)
        gain_sports = self.get_gain_sports(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning)
        gain_reputation = self.get_gain_reputation(athlete=athlete)

        for stat in gain_stats:
            athlete.add_points_stat(stat, gain_stats[stat])
        for sport_id in gain_sports:
            athlete.add_points_sport(sport_id, gain_sports[sport_id])
        athlete.add_reputation(gain_reputation)

        athlete.fatigue = clamp(
            athlete.fatigue + self.get_gain_fatigue(athlete=athlete))
        athlete.injury_risk = clamp(
            athlete.injury_risk + self.get_gain_injury_risk(athlete=athlete))
        self.apply_health_effects(athlete=athlete)


class InterviewActivity(Activity):
    """
    A class to store the data of the interview activities.
    """

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "press"

    def get_gain_reputation(self, athlete: "Athlete") -> float:
        charm_ratio = athlete.stats[CHARM]["points"] / MAX_XP
        reputation_ratio = athlete.reputation / MAX_REPUTATION

        gain_reputation = MIN_GAIN_REPUTATION_INTERVIEW + charm_ratio * (
            MAX_GAIN_REPUTATION_INTERVIEW - MIN_GAIN_REPUTATION_INTERVIEW)

        # The more the athlete is famous, the harder it is to become even more famous
        return round(gain_reputation * (1 - reputation_ratio), 1)

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        super().apply_activity(athlete, game, activity_pos_in_planning)
        game.increase_counter("interviews")


class SponsorActivity(Activity):
    """
    A class to store the data of the sponsors activities.
    """

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "press"

    def get_gain(self, athlete: "Athlete", activity_pos_in_planning: int) -> int:
        return int(FACTOR_SPONSOR_REPUTATION * athlete.reputation * athlete.get_trait_factor("money"))


class JobActivity(Activity):
    """
    A class to store the data of the job activities.
    """

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "job"
        self.level_job = dict_to_load.get("level_job", 1)

        # Some jobs are not based on a stat
        if self.id in ["basic_job", "best_job"]:
            self.stat = None
        else:
            self.stat = self.id.split("_")[0]

    def can_be_performed(self, athlete: "Athlete") -> bool:
        if not super().can_be_performed(athlete=athlete):
            return False
        if self.stat is None or self.condition is None:
            return True
        return athlete.stats[self.stat]["points"] >= self.condition

    def get_gain(self, athlete: "Athlete", activity_pos_in_planning: int) -> int:
        trait_factor = athlete.get_trait_factor("money")
        if self.stat is None:
            return int(self.gain * trait_factor)

        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )
        variable_part = self.gain * current_skills["stats"][self.stat] / MAX_XP
        return int((self.gain + variable_part) * trait_factor)

    def get_gain_stats(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        if self.stat is None:
            return {}

        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )
        gain_stat = compute_xp_gain(
            current_xp=current_skills["stats"][self.stat],
            factor=FACTOR_XP_STAT_JOB_1 if self.level_job == 1 else FACTOR_XP_STAT_JOB_2,
            fatigue=current_skills["fatigue"],
            learning_rate=athlete.stats[self.stat]["learning_rate"] * athlete.experience_factor
        )
        return {self.stat: gain_stat}


class TribuneActivity(Activity):
    """
    A class to store the data of the research sports activities.
    """

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "press"
        self.type_sport = int(self.id.replace("tribune_", ""))

    def gain_research_in_sport(self, game: "Game") -> float:
        researching_sport_id = game.get_current_unlocking_sport()
        if researching_sport_id is None:
            return 0

        # The tribunes are only useful for the sports of the corresponding category
        if SPORTS[researching_sport_id].category != self.type_sport:
            return 0
        return 1 / TIME_NUMBER_TRIMESTERS_LOBBYING[self.type_sport]

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        super().apply_activity(athlete, game, activity_pos_in_planning)
        game.increase_counter("interviews")
        game.progress_in_research(
            progress=self.gain_research_in_sport(game=game))


class SecretActivity(Activity):
    """
    A class to store the data of the shady activities organised by Narcisse.
    """

    research_progress: float
    rivals_malus: float

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "secrets"
        self.research_progress = dict_to_load.get("research_progress", 0)
        self.rivals_malus = dict_to_load.get("rivals_malus", 0)

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        super().apply_activity(athlete, game, activity_pos_in_planning)

        game.has_cheated = True
        game.progress_in_research(progress=self.research_progress)
        game.rivals_malus = min(
            game.rivals_malus + self.rivals_malus, MAX_RIVALS_MALUS)

        # The press may discover what happened
        if rd.random() < PROBABILITY_SCANDAL:
            lost_reputation = int(athlete.reputation * RATIO_REPUTATION_LOST_SCANDAL)
            athlete.add_reputation(-lost_reputation)
            game.add_to_report(
                "scandal",
                NAME=athlete.full_name,
                REPUTATION=lost_reputation)


class CompetitionActivity(Activity):
    """
    A class to store the data of the competition activities.
    """

    type_competition: Literal["national", "continental", "world"]
    sport_id: str
    category_sport: int

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "competition"
        self.type_competition = dict_to_load["type_competition"]
        self.sport_id = dict_to_load["sport_id"]
        self.category_sport = dict_to_load["category_sport"]

    def can_be_performed(self, athlete: "Athlete") -> bool:
        return super().can_be_performed(athlete=athlete) and self.sport_id in athlete.sports

    def get_gain_sports(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )
        gain_sport = compute_xp_gain(
            current_xp=current_skills["sports"][self.sport_id],
            factor=FACTOR_XP_SPORT_COMPETITION,
            fatigue=current_skills["fatigue"],
            learning_rate=athlete.sports[self.sport_id]["learning_rate"] * athlete.experience_factor
        )
        return {self.sport_id: gain_sport}

    def get_rivals_levels(self, game: "Game") -> tuple[float, float]:
        """
        Get the minimum and maximum levels of the rivals, without the favourite.
        """
        min_level, max_level = LEVELS_RIVALS_FIGHT[self.category_sport]
        factor = RATIO_COMPETITION_FIGHT[self.type_competition][self.category_sport] * \
            FACTOR_RIVALS_DIFFICULTY[game.difficulty] * \
            FACTORS_COMPETITIONS_FIRST_EDITIONS.get(game.current_edition, 1) * \
            game.get_title_factor(activity_id=self.id)
        return min_level * factor, max_level * factor

    def simulate(self, athlete: "Athlete", game: "Game") -> tuple[float, list[float]]:
        """
        Simulate the competition.

        Parameters
        ----------
        athlete : Athlete
            Athlete of the user taking part in the competition.
        game : Game
            Current game.

        Returns
        -------
        tuple[float, list[float]]
            Performance of the athlete, and performances of the rivals, the last one being the
            favourite.
        """
        min_level, max_level = self.get_rivals_levels(game=game)
        list_levels = [
            rd.uniform(min_level, max_level) for _ in range(NUMBER_RIVALS - 1)]
        list_levels.append(rd.uniform(max_level, max_level * RATIO_FAVOURITE))
        performance = athlete.compute_performance(sport_id=self.sport_id)
        return performance, [
            min(level, MAX_LEVEL_RIVALS_COMPETITION) for level in list_levels]

    def get_result(self, athlete: "Athlete", game: "Game") -> int:
        """
        Get the final position of the athlete in a new simulation, starting from 1.
        """
        performance, list_levels = self.simulate(athlete=athlete, game=game)
        return 1 + sum(level > performance for level in list_levels)

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        performance, list_levels = self.simulate(athlete=athlete, game=game)
        result = 1 + sum(level > performance for level in list_levels)
        super().apply_activity(athlete, game, activity_pos_in_planning)

        reward = REWARD_COMPETITION[self.type_competition][
            self.category_sport].get(result, 0)
        game.money += reward
        if result in RATIO_REPUTATION_POSITION:
            athlete.add_reputation(
                REPUTATION_COMPETITION[self.category_sport] * RATIO_REPUTATION_POSITION[result])
            game.increase_counter("podiums")
        else:
            athlete.add_reputation(-REPUTATION_LOST_DEFEAT)

        if result == 1:
            game.win_competition(activity_id=self.id)
        # The results are revealed with an animation
        game.competition_results.append({
            "activity_id": self.id,
            "athlete_id": athlete.id,
            "performance": performance,
            "rivals": list_levels,
            "position": result,
            "money": reward
        })


class SportsActivity(Activity):
    """
    A class to store the data of the sports activities.
    """

    sport_id: str
    category_sport: int
    level: int

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "sports"
        self.level = dict_to_load["level"]
        self.sport_id = dict_to_load["sport_id"]
        self.category_sport = dict_to_load["category_sport"]

    def can_be_performed(self, athlete: "Athlete") -> bool:
        return super().can_be_performed(athlete=athlete) and self.sport_id in athlete.sports

    def get_gain_sports(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )
        gain_sport = compute_xp_gain(
            current_xp=current_skills["sports"][self.sport_id],
            factor=FACTOR_XP_SPORT_SPORT,
            fatigue=current_skills["fatigue"],
            level_activity=self.level,
            learning_rate=athlete.sports[self.sport_id]["learning_rate"] * athlete.experience_factor
        )
        return {self.sport_id: gain_sport}

    def get_gain_stats(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )
        dict_stats = {}
        for stat in SPORTS[self.sport_id].stats:
            dict_stats[stat] = compute_xp_gain(
                current_xp=current_skills["stats"][stat],
                factor=FACTOR_XP_STAT_SPORT,
                fatigue=current_skills["fatigue"],
                level_activity=self.level,
                learning_rate=athlete.stats[stat]["learning_rate"] * athlete.experience_factor
            )
        return dict_stats


class StatsActivity(Activity):
    """
    A class to store the data of the stats activities.
    """

    level: int
    first_stat: str
    second_stat: str | None

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "stats"
        self.level = dict_to_load.get("level", 1)
        self.first_stat = dict_to_load["first_stat"]
        self.second_stat = dict_to_load.get("second_stat", None)

    def get_gain_stats(self, athlete: "Athlete", activity_pos_in_planning: int) -> dict[str, float]:
        current_skills = self.compute_virtual_progress_previous_activities(
            athlete=athlete,
            activity_pos_in_planning=activity_pos_in_planning
        )

        # Associate each stat involved with its factor
        if self.second_stat is None:
            factors = {self.first_stat: FACTOR_XP_STAT_STAT}
        else:
            factors = {
                self.first_stat: FACTOR_XP_FIRST_STAT_STAT,
                self.second_stat: FACTOR_XP_SECOND_STAT_STAT
            }

        dict_stats = {}
        for stat in factors:
            dict_stats[stat] = compute_xp_gain(
                current_xp=current_skills["stats"][stat],
                factor=factors[stat],
                fatigue=current_skills["fatigue"],
                level_activity=self.level,
                learning_rate=athlete.stats[stat]["learning_rate"] * athlete.experience_factor
            )
        return dict_stats


class LearnSportActivity(Activity):
    """
    A class to store the data of the activities allowing an athlete to learn a new sport.
    """

    sport_id: str

    def __init__(self, dict_to_load: dict):
        super().__init__(dict_to_load)

        self.category = "others"
        self.sport_id = dict_to_load["sport_id"]

    def can_be_performed(self, athlete: "Athlete") -> bool:
        return super().can_be_performed(athlete=athlete) and self.sport_id not in athlete.sports

    def get_dict_new_sport(self, athlete: "Athlete") -> dict:
        raise NotImplementedError

    def apply_activity(self, athlete: "Athlete", game: "Game", activity_pos_in_planning: int = 0) -> None:
        # Learn the new sport
        athlete.sports[self.sport_id] = self.get_dict_new_sport(
            athlete=athlete)
        game.add_to_report(
            "new_sport_learned",
            NAME=athlete.full_name,
            SPORT=self.sport_id)

        # Apply fatigue and injury risk
        super().apply_activity(athlete, game, activity_pos_in_planning)


class TransferSportActivity(LearnSportActivity):
    """
    A class to store the data of the transfer activity.
    """

    def can_be_performed(self, athlete: "Athlete") -> bool:
        if not super().can_be_performed(athlete=athlete):
            return False
        requirements = SPORTS[self.sport_id].requirements
        return any(sport_id in athlete.sports for sport_id in requirements)

    def get_dict_new_sport(self, athlete: "Athlete") -> dict:
        previous_sports = [
            athlete.sports[sport_id] for sport_id in SPORTS[self.sport_id].requirements
            if sport_id in athlete.sports]
        points = sorted(
            [sport["points"] for sport in previous_sports], reverse=True)

        # 60% of the best sport is transferred, then 20% of the other one if it is learned
        ratios = [0.6, 0.2]
        new_points = sum(
            ratio * value for ratio, value in zip(ratios, points))

        return {
            "points": round(new_points, 3),
            # The talent for the previous sports is not transferred
            "learning_rate": generate_learning_rates()
        }


class StartNewSportActivity(LearnSportActivity):
    """
    A class to store the data of the start a new sport activity.
    """

    def get_dict_new_sport(self, athlete: "Athlete") -> dict:
        # Generate the points related to the stats of the sport
        stats = SPORTS[self.sport_id].stats
        points = 0
        for stat in stats:
            # 0 point below the rank D, then the same number of points for each rank
            rank, _ = convert_points_to_tier_rank(athlete.stats[stat]["points"])
            points += POINTS_NEW_SPORT_PER_RANK * max(
                RANKS.index(rank) - RANKS.index(MIN_RANK_NEW_SPORT) + 1, 0)

        return {
            "points": points / len(stats),
            "learning_rate": generate_learning_rates()
        }

### Sports ###


class Sport():
    """
    A class to store the data of a sport.
    """

    id: str
    stats: list[str]
    requirements: list[str]
    mode_summer_winter: Literal["summer", "winter"]
    arena: str

    @ property
    def arena_image(self) -> str:
        """
        Path of the image of the place of the event.
        """
        return get_background_path(f"arena_{self.arena}")

    @ property
    def category(self) -> int:
        return len(self.stats)

    @ property
    def icon(self) -> str:
        return PATH_SPORTS_ICONS + self.id + ".png"

    def __init__(self, dict_to_load: dict):
        self.id = dict_to_load.get("id", "")
        self.stats = list(dict_to_load.get("stats", ()))
        self.requirements = list(dict_to_load.get("requirements", ()))
        self.mode_summer_winter = dict_to_load.get(
            "mode_summer_winter", "summer")
        self.arena = dict_to_load["arena"]


class Athlete():
    """
    A class to store the data of an athlete.
    """

    id: str
    nationality: str # name of the country
    name: str
    first_name: str
    gender: str
    age: int
    salary: int
    recruit_price: int
    time_for_recruit: int
    fatigue: int
    injury_risk: float
    health: dict
    reputation: int
    stats: dict[str, dict]
    sports: dict[str, dict]
    current_planning: list[str]
    # Planning to restore once the athlete is healed
    previous_planning: list[str]
    # Id of the character trait, empty if the athlete does not have any
    trait: str

    @ property
    def full_name(self) -> str:
        return self.first_name + " " + self.name

    @ property
    def mood(self) -> Literal["normal", "tired", "hurt"]:
        """
        State of the athlete, visible on the portrait.
        """
        if self.is_hurt:
            return "hurt"
        if self.fatigue >= MIN_FATIGUE_TIRED_PORTRAIT:
            return "tired"
        return "normal"

    @ property
    def image(self) -> str:
        """
        Path of the portrait with the current state of the athlete.
        """
        return self.get_image(mood=self.mood)

    def get_image(self, mood: Literal["normal", "tired", "hurt"] = "normal") -> str:
        """
        Get the portrait, which is drawn the first time it is displayed.

        The portrait only depends on the id, the gender and the age of the athlete.

        Parameters
        ----------
        mood : Literal["normal", "tired", "hurt"], optional (default is "normal")
            State of the athlete on the portrait, for instance the normal one for the memories.

        Returns
        -------
        str
            Path of the image.
        """
        # Imported here because the libraries depend on this module
        from lupa_libraries.face_generator import Portrait, get_age_stage

        path = PATH_ATHLETES_IMAGES + \
            f"portrait_{self.id}_{get_age_stage(self.age)}_{mood}_v{VERSION_PORTRAITS}.png"
        if not os.path.exists(path):
            Portrait(gender=self.gender, seed=self.id, age=self.age).export_as_png(
                export_path=path, mood=mood)
        return path

    @ property
    def global_score_for_salary(self) -> float:
        # Reputation for half the score
        reputation_part = self.reputation / MAX_REPUTATION
        return 0.5*self.global_score + 0.5*reputation_part

    @ property
    def global_score(self) -> float:
        """
        Global score of the athlete that only takes the skills into account, not the reputation.

        Returns
        -------
        float
            Score of the athlete, between 0 and 1.
        """
        # Stats part
        points = [stat["points"] for stat in self.stats.values()]

        # Sports part with the two best sports
        points += sorted(
            [sport["points"] for sport in self.sports.values()], reverse=True)[:2]

        if points == []:
            return 0
        return sum(points) / (MAX_XP * len(points))

    @ property
    def is_hurt(self) -> bool:
        """
        Indicate if the athlete is unavailable, because of an illness or an injury.
        """
        return self.health["is_hurt"]

    @ property
    def health_type(self) -> str | None:
        """
        Type of the current health issue, "illness" or "injury".
        """
        if not self.is_hurt:
            return None
        return self.health["type_injury"].split("_")[0]

    @ property
    def is_ill(self) -> bool:
        return self.health_type == ILLNESS

    @ property
    def is_injured(self) -> bool:
        return self.health_type == INJURY

    def __init__(self, dict_to_load: dict) -> None:
        self.id = dict_to_load.get("id", generate_id())
        self.nationality = dict_to_load.get("nationality", COUNTRY_NAME)
        self.name = dict_to_load.get("name", "")
        self.first_name = dict_to_load.get("first_name", "")
        self.gender = dict_to_load.get("gender", "")
        self.age = dict_to_load.get("age", 0)
        self.salary = dict_to_load.get("salary", 0)
        self.recruit_price = dict_to_load.get("recruit_price", 0)
        self.time_for_recruit = dict_to_load.get("time_for_recruit", 0)
        self.fatigue = dict_to_load.get("fatigue", 0)
        self.injury_risk = dict_to_load.get("injury_risk", 0)
        self.health = dict_to_load.get(
            "health", copy.deepcopy(DEFAULT_HEALTH_DICT))
        self.reputation = dict_to_load.get("reputation", 0)
        # Keep only the stats because some old saves also contain the sports here
        self.stats = {
            key: value for key, value in dict_to_load.get("stats", {}).items()
            if key in DEFAULT_STATS_DICT}
        self.sports = dict_to_load.get("sports", {})

        self.trait = dict_to_load.get("trait")
        if self.trait is None:
            # The athletes of the old saves
            self.trait = self.choose_trait(list_traits=list(TRAITS))

        # Bonus given by the rooms and the events, updated by the game
        self.fatigue_factor = 1
        self.experience_factor = 1

        self.previous_planning = dict_to_load.get("previous_planning", [])
        self.current_planning = [
            "reeducation_2" if activity_id == "reeducation" else activity_id
            for activity_id in dict_to_load.get("current_planning", [])]
        if len(self.current_planning) != NUMBER_ACTIVITIES_PER_TRIMESTER or any(
                activity_id not in ACTIVITIES for activity_id in self.current_planning):
            self.current_planning = self.generate_default_planning()

    def choose_trait(self, list_traits: list[str]) -> str:
        """
        Choose a character trait, which is always the same for a given athlete.

        Parameters
        ----------
        list_traits : list[str]
            Ids of the possible traits.

        Returns
        -------
        str
            Id of the trait.
        """
        return list_traits[zlib.crc32(self.id.encode()) % len(list_traits)]

    def get_trait_factor(self, effect_id: str) -> float:
        """
        Get the multiplier given by the character trait.

        Parameters
        ----------
        effect_id : str
            "experience", "fatigue", "health_risk", "reputation", "fight", "deviation",
            "salary" or "money".

        Returns
        -------
        float
            Multiplier, 1 if the trait has no influence.
        """
        return 1 + TRAITS.get(self.trait, {}).get(effect_id, 0)

    def generate_default_planning(self) -> list[str]:
        """
        Generate the simplest planning that the athlete is able to follow.

        Returns
        -------
        list[str]
            Ids of the activities.
        """
        if self.is_hurt or len(self.sports) == 0:
            return ["vacation"] * NUMBER_ACTIVITIES_PER_TRIMESTER
        main_sport_id = list(self.sports.keys())[0]
        main_sport: Sport = SPORTS[main_sport_id]
        sport_category = main_sport.category
        activity_id = f"sports_{sport_category}_{main_sport_id}_training_1"
        # The trainings of the other categories require to have bought a room
        if sport_category != 1:
            main_stat = main_sport.stats[0]
            activity_id = f"stats_{main_stat}_1"
        return [activity_id] * NUMBER_ACTIVITIES_PER_TRIMESTER

    def get_effective_planning(self) -> list["Activity"]:
        """
        Get the activities really performed, those lasting all the trimester being present only once.

        Returns
        -------
        list[Activity]
            List of activities.
        """
        first_activity: Activity = ACTIVITIES[self.current_planning[0]]
        if first_activity.all_trimester:
            return [first_activity]
        return [ACTIVITIES[activity_id] for activity_id in self.current_planning]

    def change_activity(self, position: int, activity_id: str) -> None:
        """
        Change one of the activities of the planning.

        Parameters
        ----------
        position : int
            Position of the activity in the planning.
        activity_id : str
            Id of the new activity.
        """
        new_planning = list(self.current_planning)
        if ACTIVITIES[activity_id].all_trimester:
            new_planning = [activity_id] * NUMBER_ACTIVITIES_PER_TRIMESTER
        else:
            # Replace the activity that lasted all the trimester
            if ACTIVITIES[new_planning[0]].all_trimester:
                new_planning = self.generate_default_planning()
            new_planning[position] = activity_id
        self.current_planning = new_planning

    def clean_planning(self) -> None:
        """
        Replace the planning if the athlete is not able to follow it anymore.
        """
        if any(not ACTIVITIES[activity_id].can_be_performed(athlete=self)
               for activity_id in self.current_planning):
            self.current_planning = self.generate_default_planning()

    ### Skills, reputation and health ###

    def add_points_stat(self, stat: str, points: float) -> None:
        current_points = self.stats[stat]["points"]
        self.stats[stat]["points"] = clamp(
            current_points + self.limit_gain(stat, points=current_points, gain=points),
            max_value=MAX_XP)

    def add_points_sport(self, sport_id: str, points: float) -> None:
        current_points = self.sports[sport_id]["points"]
        self.sports[sport_id]["points"] = clamp(
            current_points + self.limit_gain(sport_id, points=current_points, gain=points),
            max_value=MAX_XP)

    def add_reputation(self, reputation: float) -> None:
        if reputation > 0:
            reputation *= self.get_trait_factor("reputation")
        self.reputation = clamp(
            self.reputation + reputation, max_value=MAX_REPUTATION)

    def get_virtual_reputation(self, list_activities: list[str]) -> float:
        """
        Compute the reputation of the athlete after some activities, without the results of the
        competitions.

        Parameters
        ----------
        list_activities : list[str]
            Ids of the activities, in the order of the planning.

        Returns
        -------
        float
            Reputation expected.
        """
        initial_reputation = self.reputation
        for index, activity_id in enumerate(list_activities):
            activity: Activity = ACTIVITIES[activity_id]
            # An activity lasting all the trimester is performed only once
            if activity.all_trimester and activity_id in list_activities[:index]:
                continue
            self.add_reputation(activity.get_gain_reputation(athlete=self))
        final_reputation, self.reputation = self.reputation, initial_reputation
        return final_reputation

    def get_main_sport(self, list_sports: list[str]) -> str:
        """
        Get the best sport of the athlete, among those of a list if possible.

        Parameters
        ----------
        list_sports : list[str]
            Ids of the sports accepted at the FIGHT.

        Returns
        -------
        str
            Id of the sport, empty if the athlete does not practise any.
        """
        possible_sports = [
            sport_id for sport_id in self.sports if sport_id in list_sports] or list(self.sports)
        return max(
            possible_sports, key=lambda sport_id: self.sports[sport_id]["points"], default="")

    def get_skills(self, main_sport: str = "") -> dict[str, dict]:
        """
        Get the stats followed by the sports, in the order used by the widgets.

        Parameters
        ----------
        main_sport : str, optional (default is "")
            Id of the sport to display first, followed by the stats that it needs.

        Returns
        -------
        dict[str, dict]
            Copy of the stats and the sports. The widgets display the last one at the top.
        """
        skills = dict(reversed(list(self.stats.items())))
        skills.update(self.sports)
        if main_sport not in self.sports:
            return skills
        for skill in [*reversed(SPORTS[main_sport].stats), main_sport]:
            skills[skill] = skills.pop(skill)
        return skills

    def make_unavailable(self, type_injury: str, time_absent: int) -> None:
        self.health = {
            "is_hurt": True,
            "type_injury": type_injury,
            "time_absent": time_absent
        }
        # The planning is given back to the athlete once healed
        if self.previous_planning == []:
            self.previous_planning = list(self.current_planning)
        self.current_planning = self.generate_default_planning()

    def heal(self) -> None:
        self.health = copy.deepcopy(DEFAULT_HEALTH_DICT)
        if self.previous_planning != [] and all(
                activity_id in ACTIVITIES for activity_id in self.previous_planning):
            self.current_planning = self.previous_planning
        self.previous_planning = []

    def lose_points_injury(self) -> None:
        """
        Reduce the stats and the sports of the athlete, for one trimester of absence.
        """
        for stat in self.stats:
            if stat != CHARM:
                self.add_points_stat(stat, -POINTS_LOST_INJURY)
        for sport_id in self.sports:
            self.add_points_sport(sport_id, -POINTS_LOST_INJURY)

    def reduce_time_absent(self) -> None:
        if self.is_hurt:
            self.health["time_absent"] -= 1
            if self.health["time_absent"] <= 0:
                self.heal()

    def get_probability_injury(self, injury_risk: float | None = None, fatigue: float | None = None) -> float:
        """
        Compute the probability for the athlete to be injured at the end of the trimester.

        Parameters
        ----------
        injury_risk : float | None, optional (default is None)
            Injury risk to consider, the current one if not specified.
        fatigue : float | None, optional (default is None)
            Fatigue to consider, the current one if not specified.

        Returns
        -------
        float
            Probability between 0 and 1.
        """
        injury_risk = self.injury_risk if injury_risk is None else injury_risk
        fatigue = self.fatigue if fatigue is None else fatigue
        return injury_risk * (0.5 + fatigue) * FACTOR_PROBABILITY_INJURY * \
            self.get_trait_factor("health_risk")

    def is_injury_likely(self, injury_risk: float, fatigue: float) -> bool:
        """
        Check whether the user has to be warned about the probability of injury that is displayed.
        """
        probability = self.get_probability_injury(injury_risk=injury_risk, fatigue=fatigue)
        # Same rounding as the labels
        return round(probability, 2) >= MIN_PROBABILITY_INJURY_WARNING

    def get_probability_illness(self) -> float:
        return (BASE_PROBABILITY_ILLNESS + self.fatigue * FATIGUE_PROBABILITY_ILLNESS) * \
            self.get_trait_factor("health_risk")

    def compute_performance(self, sport_id: str, with_random: bool = True) -> float:
        """
        Compute the performance of the athlete during a competition.

        Parameters
        ----------
        sport_id : str
            Id of the sport of the competition.
        with_random : bool, optional (default is True)
            Whether to add the random part or not.

        Returns
        -------
        float
            Performance, usually between 0 and 1.
        """
        stats = SPORTS[sport_id].stats
        average_stats = sum(self.stats[stat]["points"] for stat in stats) / len(stats)
        performance = (
            WEIGHT_SPORT_PERFORMANCE * self.sports[sport_id]["points"] +
            WEIGHT_STATS_PERFORMANCE * average_stats) / MAX_XP
        performance *= 1 - FATIGUE_PERFORMANCE_FACTOR * self.fatigue
        performance *= self.get_trait_factor("fight")
        if with_random:
            performance *= rd.gauss(
                1, RANDOM_PERFORMANCE_DEVIATION * self.get_trait_factor("deviation"))
        return performance

    def get_best_sports(self, number_sports: int = 2):
        # Sort the sports by decreasing points
        sorted_sports = sorted(
            self.sports.items(), key=lambda x: x[1]['points'], reverse=True)

        # Extract the first sports
        best_sports = dict(sorted_sports[:number_sports])
        return dict(reversed(best_sports.items()))

    def set_salary(self, salary: int):
        self.salary = salary

    def set_recruit_price(self, recruit_price: int):
        self.recruit_price = recruit_price

    def __str__(self):
        return f"Athlete {self.id}: {self.name} {self.first_name}\n" \
               f"Age: {self.age}, Salary: {self.salary}, Recruit Price: {self.recruit_price}\n" \
               f"Fatigue: {self.fatigue}, Health: {self.health}\n" \
               f"Reputation: {self.reputation}\n" \
               f"Stats: {self.stats}\n" \
               f"Sports: {self.sports}\n" \
               f"Current Planning: {', '.join(activity_id for activity_id in self.current_planning)}"

    def convert_stats_to_tier_rank(self):
        tier_rank_dict = {}
        for key in self.stats:
            value = self.stats[key]
            tier_rank_dict[key] = convert_characteristic_to_display(
                stat_dict=value)
        return tier_rank_dict

    def convert_sports_to_tier_rank(self):
        tier_rank_dict = {}
        for key in self.sports:
            value = self.sports[key]
            tier_rank_dict[key] = convert_characteristic_to_display(
                stat_dict=value)
        return tier_rank_dict

    def get_physical_potential(self, years: int = 0) -> float:
        """
        Get the highest level that the athlete can reach because of the age.

        Parameters
        ----------
        years : int, optional (default is 0)
            Number of years to add to the age, for instance 1 for the next year.

        Returns
        -------
        float
            Part of the maximum level, equal to 1 until the age limit.
        """
        years_over_limit = max(self.age + years - AGE_BEGIN_GROW_OLD, 0)
        lost = POTENTIAL_LOST_GROW_OLD * years_over_limit * (years_over_limit + 1) / 2
        return max(1 - lost, MIN_PHYSICAL_POTENTIAL)

    def get_max_points(self, skill_id: str) -> float:
        """
        Get the maximum number of points in a stat or in a sport.
        """
        if skill_id in self.stats and skill_id not in PHYSICAL_STATS:
            return MAX_XP
        return MAX_XP * self.get_physical_potential()

    def limit_gain(self, skill_id: str, points: float, gain: float) -> float:
        """
        Reduce a gain that would exceed the potential of the athlete.

        Parameters
        ----------
        skill_id : str
            Id of a stat or of a sport.
        points : float
            Points before the gain.
        gain : float
            Points to add, which can be negative.

        Returns
        -------
        float
            Points really added.
        """
        return min(gain, max(self.get_max_points(skill_id=skill_id) - points, 0))

    def limit_to_potential(self) -> None:
        """
        Prevent a new athlete from being better than the physical potential of the same age.
        """
        for skills in (self.stats, self.sports):
            for skill_id, skill in skills.items():
                skill["points"] = min(skill["points"], self.get_max_points(skill_id=skill_id))

    def grow_old(self) -> None:
        """
        Reduce the skills as much as the physical potential, compared to the previous year.
        """
        ratio = self.get_physical_potential() / self.get_physical_potential(years=-1)
        for stat in PHYSICAL_STATS:
            self.stats[stat]["points"] *= ratio
        for sport_id in self.sports:
            self.sports[sport_id]["points"] *= ratio

    def update_trimester_performance(self) -> None:
        """
        Update the state of the athlete at the end of the trimester.
        """
        # The public slowly forgets the athlete
        self.add_reputation(-RATIO_REPUTATION_FORGOTTEN * self.reputation)

        # Heal athletes
        self.reduce_time_absent()

    def get_trimester_gained_money(self) -> int:
        # Salary of the athlete
        trimester_payment = - self.salary

        for counter, activity in enumerate(self.get_effective_planning()):
            # Potential price of the activity
            trimester_payment -= activity.price
            # Potential gain of the activity
            trimester_payment += activity.get_gain(
                athlete=self,
                activity_pos_in_planning=counter)

        return trimester_payment

    def get_trimester_price_activities(self) -> int:
        return sum(activity.price for activity in self.get_effective_planning())

    def get_virtual_state_after_planning(self) -> dict:
        """
        Compute the state of the athlete at the end of the trimester.

        Returns
        -------
        dict
            Virtual values of the "stats", the "sports", the "fatigue" and the "injury_risk".
        """
        last_activity: Activity = ACTIVITIES[self.current_planning[-1]]
        return last_activity.compute_virtual_progress_previous_activities(
            athlete=self,
            activity_pos_in_planning=NUMBER_ACTIVITIES_PER_TRIMESTER)

    def export_dict(self) -> dict:
        return {
            "id": self.id,
            "nationality": self.nationality,
            "name": self.name,
            "first_name": self.first_name,
            "gender": self.gender,
            "age": self.age,
            "salary": self.salary,
            "time_for_recruit": self.time_for_recruit,
            "recruit_price": self.recruit_price,
            "fatigue": self.fatigue,
            "injury_risk": self.injury_risk,
            "health": self.health,
            "reputation": self.reputation,
            "stats": self.stats,
            "sports": self.sports,
            "current_planning": [activity_id for activity_id in self.current_planning],
            "previous_planning": self.previous_planning,
            "trait": self.trait
        }


class Room():
    """
    A class to store the data of a room.
    """

    id: str
    current_level: int

    @ property
    def image(self) -> str:
        return get_background_path(self.id)

    @ property
    def unlocked_activities(self) -> list[str]:
        return ROOMS_EVOLUTION_DICT[self.id][str(self.current_level)].get("unlocked_activities", [])

    @ property
    def effects(self) -> list:
        return ROOMS_EVOLUTION_DICT[self.id][str(self.current_level)].get("effects", [])

    def __init__(self, dict_to_load: dict) -> None:
        self.id = dict_to_load.get("id", "")
        self.current_level = dict_to_load.get("current_level", 1)

    def increase_level(self) -> None:
        self.current_level += 1

    def export_dict(self) -> dict:
        return {
            "id": self.id,
            "current_level": self.current_level,
        }


class SportsComplex():
    """
    A class to store the data of the sports complex.
    """

    current_level: int
    rooms_bought: dict[str, Room]  # id room and associated Room

    @ property
    def image(self) -> str:
        return PATH_BACKGROUNDS + f"sport_complex_{self.current_level}.jpg"

    @ property
    def max_number_athletes(self):
        return SPORTS_COMPLEX_EVOLUTION_DICT[
            str(self.current_level)]["max_number_athletes"]

    @ property
    def rooms_unlocked(self) -> dict[str, Room]:
        dict_rooms = {}
        for level in range(1, self.current_level + 1):
            for element in SPORTS_COMPLEX_EVOLUTION_DICT[str(level)]["rooms_unlocked"]:
                room_id = element[0]

                # Add only the minimum level the user has not bought
                room_level = element[1]
                has_already_bought = self.check_has_already_bought_room(
                    room_id=room_id,
                    room_level=room_level
                )
                if room_id not in dict_rooms and not has_already_bought:
                    dict_rooms[room_id] = Room(
                        dict_to_load={
                            "id": room_id,
                            "current_level": room_level
                        }
                    )
        return dict_rooms

    def __init__(self, dict_to_load: dict) -> None:
        self.current_level = dict_to_load.get('current_level', 1)
        self.rooms_bought = {
            room_id: Room(dict_to_load=room_dict) for room_id, room_dict in dict_to_load.get('rooms_bought', {}).items()}

    def check_has_already_bought_room(self, room_id: str, room_level: str):
        for room_id_ref in self.rooms_bought:
            if room_id == room_id_ref:
                return self.rooms_bought[room_id].current_level >= room_level
        return False

    def increase_level(self):
        self.current_level += 1

    def buy_room(self, room_id: str) -> Room:
        if room_id in self.rooms_bought:
            current_room: Room = self.rooms_bought[room_id]
            current_room.increase_level()
        else:
            current_room = Room(
                dict_to_load={
                    "id": room_id
                })
            self.rooms_bought[room_id] = current_room
        return current_room

    def export_dict(self):
        return {
            "current_level": self.current_level,
            "rooms_bought": {
                room_id: room.export_dict() for room_id, room in self.rooms_bought.items()},
        }


class Medal():
    """
    A class to store the data of a medal.
    """

    type_medal: Literal["gold", "silver", "bronze"]
    edition: int
    type_edition: Literal["summer", "winter"]
    athlete_id: str
    sport_id: str

    @property
    def image(self) -> str:
        return PATH_MEDALS_IMAGES + self.type_medal + ".png"

    @property
    def year(self) -> int:
        if self.type_edition == "summer":
            return self.edition * NB_YEARS_BETWEEN_EDITION
        elif self.type_edition == "winter":
            return self.edition * NB_YEARS_BETWEEN_EDITION - NB_YEARS_BETWEEN_EDITION // 2

    def __init__(self, dict_to_load: dict) -> None:
        self.type_medal = dict_to_load.get("type_medal", "gold")
        self.edition = dict_to_load.get("edition", 0)
        self.athlete_id = dict_to_load.get("athlete_id", "")
        self.type_edition = dict_to_load.get("type_edition", "summer")
        self.sport_id = dict_to_load.get("sport_id", "")

    def export_dict(self):
        return {
            "type_medal": self.type_medal,
            "edition": self.edition,
            "athlete_id": self.athlete_id,
            "sport_id": self.sport_id,
            "type_edition": self.type_edition
        }


class Country():

    id: str
    team: list[Athlete]

    @property
    def flag(self) -> str:
        return PATH_FLAGS_IMAGES + self.id + ".jpg"

    def __init__(self, dict_to_load: dict) -> None:
        self.id = dict_to_load.get("id", "")
        self.team = [
            Athlete(dict_to_load=athlete_dict) for athlete_dict in dict_to_load.get("team", [])]

    def export_dict(self):
        return {
            "id": self.id,
            "team": [athlete.export_dict() for athlete in self.team]
        }


class Game():
    """
    A class to store the data of the game.
    """

    difficulty: Literal["easy", "medium", "difficult"]
    total_time_played: float  # in seconds
    last_time_played: str
    unlocked_characters: list[str]
    notifications_list: list[str]
    # "team", "recruit", "sports_complex", "sports_menu", "activities_menu", "medals", "shop"
    unlocked_menus: list[str]
    # "retirement", "grow_old", "fire", "reputation", "injury", "illness", "fatigue", "salary_augmentation", "unlock_sports", "planification",
    # "planning_templates"
    unlocked_modes: list[str]
    unlocked_activities: list[str]
    money: int
    year: int
    trimester: int
    team: list[Athlete]
    # Fired athletes (we still need them for the display of medals)
    fired_team: list[Athlete]
    # Retired athletes (we still need them for the display of medals)
    retired_team: list[Athlete]
    # Recrutable athletes for the current trimester
    recrutable_athletes: list[Athlete]
    countries: dict[str, Country]
    sports_complex: SportsComplex
    medals: list[Medal]
    sports_unlocking_progress: dict[str, float]
    # Sport id with athlete ids
    selected_athletes_summer: dict[str, list[str]]
    selected_athletes_winter: dict[str, list[str]]
    seen_dialogs: list[str]
    first_sport: str  # Id of the first sport
    first_athlete_id: str
    # Points of the first athlete before the last trimester, to show the progress
    previous_skills: dict[str, dict | str]
    # Ids of the athletes sorted by position for each sport of the current FIGHT
    fight_results: dict[str, list[str]]
    # Weakening of the rivals during the next FIGHT
    rivals_malus: float
    # Whether secret activities have been performed
    has_cheated: bool
    # Whether the team has already been empty
    has_been_bankrupt: bool
    # First athlete who has performed each activity
    first_performers: dict[str, str]
    # Favourite and victories of the user for each competition
    competitions: dict[str, dict]
    # Number of athletes of the user in the last FIGHT
    number_fight_participants: int
    # Temporary bonus of experience for the current trimester
    experience_bonus: float
    # Events of the last trimester, waiting to be displayed
    trimester_report: list[dict]
    # Competitions of the last trimester whose results have not been displayed yet
    competition_results: list[dict]
    # Codes of the tutorials waiting to be displayed
    pending_tutorials: list[str]
    # Guides already followed during this game
    finished_guides: list[str]
    # Guides which do not depend on the date of a dialog
    pending_guides: list[str]
    # Details of each notification, for example the athlete concerned
    notifications_data: dict[str, dict]
    # Number of the trimester when each dialog has been seen
    dialogs_dates: dict[str, int]
    ending: Literal["", "olympe", "ariane"]
    # Edition of the FIGHT when the ending has been reached, 0 before
    ending_edition: int
    # Bonus chosen at the beginning of the game after having finished another one
    heritage: Literal["", "money", "experience", "network"]
    # Number of times each kind of event occured, used by the goals
    counters: dict[str, int]
    # Missions given by Olympe until the next FIGHT
    objectives: list[dict]
    objectives_edition: int
    # Contracts proposed by the sponsors, then those accepted
    sponsor_offers: list[dict]
    # Rewards of the goals reached, waiting for the user to take them
    pending_rewards: list[dict]
    contracts: list[dict]
    # Decision waiting for an answer, with the "id" and the "athlete_id"
    dilemma: dict
    # Number of the trimester when each dilemma has been solved
    dilemmas_dates: dict[str, int]
    unpaid_athlete_name: str
    # Plannings saved by the user, with the generic names of the activities
    planning_templates: list[list[str]]
    # Best rivals of the previous editions for each sport, with their "athlete" and "medals"
    champions: dict[str, list[dict]]
    # Ids of the rivals taking part in the next FIGHT for each sport
    fight_rivals: dict[str, list[str]]
    # Sports whose rivals have been studied before the FIGHT
    scouted_sports: list[str]
    # Progress of the events of the current FIGHT
    fight_state: dict[str, dict]

    @property
    def unlocked_sports(self) -> list[str]:
        unlocked_sports = []
        for key in self.sports_unlocking_progress:
            value = self.sports_unlocking_progress[key]
            if value >= 1:
                unlocked_sports.append(key)
        return unlocked_sports

    @property
    def unlocked_activity_categories(self) -> list[str]:
        unlocked_activity_categories = []
        for activity_id in self.unlocked_activities:
            category = get_activity_category(activity_id=activity_id)
            if category not in unlocked_activity_categories:
                unlocked_activity_categories.append(category)
        return unlocked_activity_categories

    @property
    def number_athletes(self) -> int:
        return len(self.team)

    @property
    def max_athletes(self) -> int:
        return self.sports_complex.max_number_athletes

    @property
    def current_edition(self) -> int:
        """
        Number of the current edition of the FIGHT, or of the next one between two editions.
        """
        return (self.year - 1) // NB_YEARS_BETWEEN_EDITION + 1

    @property
    def date(self) -> int:
        """
        Number of trimesters since the year 0.
        """
        return self.year * 4 + self.trimester

    @property
    def total_salaries(self) -> int:
        return sum(athlete.salary for athlete in self.team)

    @property
    def available_rooms(self) -> dict[str, Room]:
        """
        Rooms that can be bought, taking into account the progress in the story.
        """
        return {
            room_id: room for room_id, room in self.sports_complex.rooms_unlocked.items()
            if self.is_room_introduced(room_id=room_id, level=room.current_level)}

    def __init__(self, dict_to_load: dict = {}) -> None:

        is_old_scale = dict_to_load.get("max_xp", OLD_MAX_XP) != MAX_XP
        if is_old_scale:
            dict_to_load = convert_old_skills(dict_to_load)

        self.difficulty = dict_to_load.get("difficulty", "medium")
        self.total_time_played = dict_to_load.get("total_time_played", 0)
        self.last_time_played = dict_to_load.get(
            "last_time_played", None)
        if self.last_time_played is None:
            self.set_last_time_played()
        self.unlocked_characters = dict_to_load.get("unlocked_characters", [])
        self.notifications_list = dict_to_load.get("notifications_list", [])
        self.unlocked_menus = dict_to_load.get("unlocked_menus", [])
        self.unlocked_modes = dict_to_load.get("unlocked_modes", [])
        self.unlocked_activities = dict_to_load.get("unlocked_activities", [])
        self.money = dict_to_load.get("money", 0)
        self.year = dict_to_load.get("year", 2)
        self.trimester = dict_to_load.get("trimester", 4)
        self.team = [
            Athlete(dict_to_load=athlete_dict) for athlete_dict in dict_to_load.get("team", [])]
        self.fired_team = [
            Athlete(dict_to_load=athlete_dict) for athlete_dict in dict_to_load.get("fired_team", [])]
        self.retired_team = [
            Athlete(dict_to_load=athlete_dict) for athlete_dict in dict_to_load.get("retired_team", [])]
        self.recrutable_athletes = [
            Athlete(dict_to_load=athlete_dict) for athlete_dict in dict_to_load.get("recrutable_athletes", [])]
        # There were some minors in the old saves
        for athlete in self.recrutable_athletes:
            athlete.age = max(athlete.age, MIN_AGE_ATHLETE)
        self.countries = {
            country_id: Country(dict_to_load=country_dict) for country_id, country_dict in dict_to_load.get("countries", {}).items()}
        self.sports_complex = SportsComplex(
            dict_to_load=dict_to_load.get("sports_complex", {}))
        # Some activities have been added to the rooms after the old saves
        for room in self.sports_complex.rooms_bought.values():
            self.add_activities_from_room(room=room)
        self.medals = [
            Medal(dict_to_load=medal_dict) for medal_dict in dict_to_load.get("medals", [])]
        self.sports_unlocking_progress = dict_to_load.get(
            "sports_unlocking_progress", {})
        self.selected_athletes_summer = dict_to_load.get(
            "selected_athletes_summer", {})
        self.selected_athletes_winter = dict_to_load.get(
            "selected_athletes_winter", {})
        self.seen_dialogs = dict_to_load.get("seen_dialogs", [])
        self.first_athlete_id = dict_to_load.get("first_athlete_id", "")
        self.previous_skills = {} if is_old_scale else dict_to_load.get("previous_skills", {})
        if self.first_athlete_id == "" and self.team != []:
            self.first_athlete_id = self.team[0].id
        self.fight_results = dict_to_load.get("fight_results", {})
        self.rivals_malus = dict_to_load.get("rivals_malus", 0)
        self.has_cheated = dict_to_load.get("has_cheated", False)
        self.has_been_bankrupt = dict_to_load.get("has_been_bankrupt", False)
        self.first_performers = dict_to_load.get("first_performers", {})
        self.competitions = dict_to_load.get("competitions", {})
        self.number_fight_participants = dict_to_load.get("number_fight_participants", 0)
        self.experience_bonus = dict_to_load.get("experience_bonus", 0)
        # The achievements and the results of each competition were in the report of the old saves
        self.trimester_report = [
            event for event in dict_to_load.get("trimester_report", [])
            if event["code"] not in OLD_REPORT_CODES]
        self.competition_results = dict_to_load.get("competition_results", [])
        self.pending_tutorials = dict_to_load.get("pending_tutorials", [])
        self.finished_guides = dict_to_load.get("finished_guides", [])
        self.pending_guides = dict_to_load.get("pending_guides", [])
        self.notifications_data = dict_to_load.get("notifications_data", {})
        self.dialogs_dates = dict_to_load.get("dialogs_dates", {})
        self.ending = dict_to_load.get("ending", "")
        self.ending_edition = dict_to_load.get("ending_edition", 0)
        if self.ending != "" and self.ending_edition == 0:
            # Finished with an old version of the game
            self.ending_edition = self.current_edition
        self.heritage = dict_to_load.get("heritage", "")
        self.counters = dict_to_load.get("counters", {})
        self.objectives = dict_to_load.get("objectives", [])
        # The missions of the old saves have been given without any dialog
        if self.objectives != [] and DIALOG_OBJECTIVES not in self.seen_dialogs:
            self.seen_dialogs.append(DIALOG_OBJECTIVES)
        self.objectives_edition = dict_to_load.get("objectives_edition", 0)
        self.sponsor_offers = dict_to_load.get("sponsor_offers", [])
        # In the old saves, the sponsors came before the extension of their room. The contracts
        # already signed are kept, but the offers have to wait
        if not self.can_receive_sponsors():
            self.sponsor_offers = []
            self.counters.pop("sponsors", None)
        self.pending_rewards = dict_to_load.get("pending_rewards", [])
        self.contracts = dict_to_load.get("contracts", [])
        self.dilemma = dict_to_load.get("dilemma", {})
        self.dilemmas_dates = dict_to_load.get("dilemmas_dates", {})
        # Name of the last athlete who has left the team because of the debts
        self.unpaid_athlete_name = dict_to_load.get("unpaid_athlete_name", "")
        self.planning_templates = dict_to_load.get("planning_templates", [])
        self.champions = dict_to_load.get("champions", {})
        self.fight_rivals = dict_to_load.get("fight_rivals", {})
        self.scouted_sports = dict_to_load.get("scouted_sports", [])
        self.fight_state = dict_to_load.get("fight_state", {})
        self.first_sport = dict_to_load.get("first_sport", "")
        if self.first_sport == "":
            self.first_sport = self.generate_first_sport()
        self.update_activities_rooms()
        if "hector_recruit" in self.seen_dialogs:
            # The first athlete of the old saves does not have any trait
            self.reveal_traits()
        self.update_athletes_bonus()

    def get_background_image(self) -> str:
        return self.sports_complex.image

    def get_athlete_from_id(self, athlete_id: str) -> Athlete | None:
        """
        Find an athlete, whatever its situation (recruited, fired, retired or foreign).
        """
        lists_athletes = [
            self.team, self.recrutable_athletes, self.retired_team, self.fired_team]
        lists_athletes += [country.team for country in self.countries.values()]
        for list_athletes in lists_athletes:
            for athlete in list_athletes:
                if athlete.id == athlete_id:
                    return athlete
        return None

    @property
    def allies(self) -> list[str]:
        """
        Get the characters met who work for Elysia.
        """
        return [
            character_id for character_id in self.unlocked_characters
            if character_id not in CHARACTERS_HESPERIA]

    def get_first_athlete(self) -> Athlete | None:
        """
        Get the first athlete of the game, or another one if she has left the team.
        """
        for athlete in self.team:
            if athlete.id == self.first_athlete_id:
                return athlete
        return self.team[0] if self.team != [] else None

    def add_to_report(self, code: str, **parameters) -> None:
        """
        Add an event to the report of the trimester.

        Parameters
        ----------
        code : str
            Code of the text to display.
        **parameters
            Values to insert in the text.
        """
        self.trimester_report.append(
            {"code": code, "parameters": parameters})

    def increase_counter(self, counter_id: str) -> None:
        self.counters[counter_id] = self.counters.get(counter_id, 0) + 1

    def keep_best_counter(self, counter_id: str, value: int) -> None:
        """
        Keep the best value reached during the game, for the achievements.
        """
        self.counters[counter_id] = max(self.counters.get(counter_id, 0), value)

    def is_room_introduced(self, room_id: str, level: int = 1) -> bool:
        """
        Check that a character has already presented a level of a room.

        Parameters
        ----------
        room_id : str
            Id of the room.
        level : int, optional (default is 1)
            Level of the room.

        Returns
        -------
        bool
            Always True for the levels already bought.
        """
        if self.get_room_level(room_id=room_id) >= level:
            return True
        list_dialogs = [DIALOGS_UNLOCKING_ROOMS.get(room_id)]
        first_level, dialog_id = DIALOGS_UNLOCKING_ROOM_LEVELS.get(room_id, (1, None))
        if level >= first_level:
            list_dialogs.append(dialog_id)
        return all(
            dialog_id is None or dialog_id in self.seen_dialogs for dialog_id in list_dialogs)

    def get_room_level(self, room_id: str) -> int:
        if room_id not in self.sports_complex.rooms_bought:
            return 0
        return self.sports_complex.rooms_bought[room_id].current_level

    def can_receive_sponsors(self) -> bool:
        return self.get_room_level(room_id=ROOM_SPONSORS) >= LEVEL_SPONSORS

    def get_room_effect(self, effect_id: str) -> float:
        """
        Get the value of an effect given by the rooms already bought.

        Parameters
        ----------
        effect_id : str
            "less_fatigue" or "more_experience".

        Returns
        -------
        float
            Value between 0 and 1.
        """
        total_effect = 0
        for room in self.sports_complex.rooms_bought.values():
            for effect in room.effects:
                if effect[0] == effect_id:
                    total_effect += effect[1]
        return total_effect

    def update_activities_rooms(self) -> None:
        """
        Unlock the activities added to the rooms bought in the old saves, and forget the former ones.
        """
        for room_id, room in self.sports_complex.rooms_bought.items():
            for level in range(1, room.current_level + 1):
                for activity_id in ROOMS_EVOLUTION_DICT[room_id][str(level)].get(
                        "unlocked_activities", []):
                    if activity_id not in self.unlocked_activities:
                        self.unlocked_activities.append(activity_id)
        if "reeducation" in self.unlocked_activities:
            self.unlocked_activities.remove("reeducation")

    def reveal_traits(self) -> list[Athlete]:
        """
        Give a character trait to the athletes recruited before the traits were introduced.

        The traits changing the salary are excluded, since the salary is already fixed.

        Returns
        -------
        list[Athlete]
            Athletes who have received a trait.
        """
        list_athletes = [athlete for athlete in self.team if athlete.trait == ""]
        list_traits = [trait for trait, effects in TRAITS.items() if "salary" not in effects]
        for athlete in list_athletes:
            athlete.trait = athlete.choose_trait(list_traits=list_traits)
        self.update_athletes_bonus()
        return list_athletes

    def update_athletes_bonus(self) -> None:
        """
        Give to the athletes of the team the bonus of the rooms and of the events.
        """
        for athlete in self.team:
            athlete.fatigue_factor = athlete.get_trait_factor("fatigue") * (
                1 - self.get_room_effect("less_fatigue"))
            athlete.experience_factor = athlete.get_trait_factor("experience") * (
                1 + self.get_room_effect("more_experience") + self.experience_bonus +
                (HERITAGE_EXPERIENCE if self.heritage == "experience" else 0))

    def get_unlocked_activities_from_category(self, category: str, god_mode: bool = False) -> list[str]:
        if god_mode:
            all_activities = list(load_json_file(PATH_ACTIVITIES).keys())
        else:
            all_activities = self.unlocked_activities
        list_activities = []
        for activity_id in all_activities:
            if get_activity_category(activity_id=activity_id) == category:
                list_activities.append(activity_id)
        return list_activities

    def get_trimester_gained_total_money(self) -> int:
        trimester_payment = 0
        for athlete in self.team:
            trimester_payment += athlete.get_trimester_gained_money()
        return trimester_payment

    def get_current_sports_category(self) -> int:
        current_category = 1
        for athlete in self.team:
            for sport_id in athlete.sports:
                sport: Sport = SPORTS[sport_id]
                if sport.category > current_category:
                    current_category = sport.category
                    if current_category == 3:
                        return current_category
        return current_category

    def get_all_sports_from_current_category_or_less(self) -> list[str]:
        current_category = self.get_current_sports_category()
        list_sports: list[str] = []
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            if sport.category <= current_category:
                list_sports.append(sport_id)
        return list_sports

    def get_current_unlocking_sport(self) -> str | None:
        for sport_id in self.sports_unlocking_progress:
            if 1 > self.sports_unlocking_progress[sport_id] > 0:
                return sport_id
        return None

    def compute_results_fight_from_sport(self, sport_id: str) -> list[Athlete]:
        """
        Get the athletes who took part in the current FIGHT, sorted by position.
        """
        return [
            self.get_athlete_from_id(athlete_id=athlete_id)
            for athlete_id in self.fight_results.get(sport_id, [])]

    def is_sport_available(self, sport_id: str) -> bool:
        """
        Check that a sport can be chosen: it has been introduced, and its requirements are unlocked.
        """
        sport: Sport = SPORTS[sport_id]
        if sport.category == 2 and DIALOG_SPORTS_CATEGORY_2 not in self.seen_dialogs:
            return False
        return set(sport.requirements) <= set(self.unlocked_sports)

    def can_unlock_official_sports(self) -> bool:
        return self.get_room_level(room_id=ROOM_SPORTS_CATEGORY_3) > 0

    def get_lobbying_progress(self, sport_id: str) -> float:
        """
        Get the progress made by Narcisse each trimester in the negotiation of a sport.

        Parameters
        ----------
        sport_id : str
            Id of the sport, which must not be an official one.

        Returns
        -------
        float
            Progress between 0 and 1.
        """
        # After the first medal, the committee immediately accepts a second sport
        time_lobbying = 1 if len(self.unlocked_sports) == 1 else \
            TIME_NUMBER_TRIMESTERS_LOBBYING.get(SPORTS[sport_id].category, 1)
        return (HERITAGE_NETWORK if self.heritage == "network" else 1) / time_lobbying

    def get_lobbying_time(self, sport_id: str) -> int:
        """
        Get the number of trimesters needed to unlock a sport, without the help of the athletes.
        """
        progress = self.sports_unlocking_progress.get(sport_id, START_LOBBYING)
        # The progress is rounded in the same way at each trimester
        return math.ceil((1 - progress) / round(self.get_lobbying_progress(sport_id), 4))

    def progress_in_research(self, progress: float) -> None:
        """
        Make the lobbying for the sport in research progress.

        Parameters
        ----------
        progress : float
            Progress to add, between 0 and 1.
        """
        sport_id = self.get_current_unlocking_sport()
        if sport_id is None or progress <= 0:
            return
        new_progress = round(
            self.sports_unlocking_progress[sport_id] + progress, 4)
        if new_progress >= 1:
            self.unlock_new_sport(sport_id=sport_id)
            # The recruits have not been introduced yet for the first negotiation
            self.add_to_report(
                "sport_unlocked" if "recruit" in self.unlocked_menus else "first_sport_unlocked",
                SPORT=sport_id)
        else:
            self.sports_unlocking_progress[sport_id] = new_progress

    def generate_first_sport(self) -> str:
        list_possible_sports = []
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            # Take only sports of first category
            if sport.category == 1:
                # Remove sports with charm
                if CHARM not in sport.stats:
                    list_possible_sports.append(sport_id)
        first_sport = rd.choice(list_possible_sports)
        self.unlock_new_sport(sport_id=first_sport)
        return first_sport

    def update_recrutable_athletes(self, new_athletes_list: list[Athlete], new_trimester: bool = True) -> None:
        # Diminish the time left to recruit and remove those with 0 time left
        if new_trimester:
            for athlete in self.recrutable_athletes:
                athlete.time_for_recruit -= 1
            self.recrutable_athletes = [
                athlete for athlete in self.recrutable_athletes if athlete.time_for_recruit > 0]

        # Add the new athletes
        for athlete in new_athletes_list:
            self.recrutable_athletes.append(athlete)

    def can_recruit_athlete(self, athlete: Athlete):
        # If the user has enough money
        if self.money >= athlete.recruit_price:
            # If the user has still place in its gymnasium
            if self.sports_complex.max_number_athletes > len(self.team):
                return True
        return False

    def recruit_athlete(self, athlete: Athlete):
        self.money -= athlete.recruit_price
        self.team.append(athlete)
        self.recrutable_athletes.remove(athlete)
        self.update_athletes_bonus()

    def fire_athlete(self, athlete_id: str):
        self.remove_from_team(
            athlete=self.get_athlete_from_id(athlete_id=athlete_id),
            new_team=self.fired_team)

    def remove_from_team(self, athlete: Athlete, new_team: list[Athlete]) -> None:
        """
        Remove an athlete from the current team.

        Parameters
        ----------
        athlete : Athlete
            Athlete leaving the team.
        new_team : list[Athlete]
            List of the fired or retired athletes, where the athlete is stored if it has won medals.
        """
        self.team.remove(athlete)
        # A medal can also be won in the FIGHT in progress
        if self.get_medals_from_athlete(athlete_id=athlete.id) != [] or self.fight_state != {}:
            new_team.append(athlete)
            # The portrait displayed with the medals is neither hurt nor tired
            athlete.heal()
            athlete.fatigue = 0

        # The decision about this athlete is not useful anymore
        if self.dilemma.get("athlete_id") == athlete.id:
            self.dilemma = {}

        # Cancel the inscriptions of the athlete
        for selection in [self.selected_athletes_summer, self.selected_athletes_winter]:
            for sport_id in selection:
                if athlete.id in selection[sport_id]:
                    selection[sport_id].remove(athlete.id)

    def add_activities_from_room(self, room: Room) -> None:
        """
        Unlock all the activities of a room, which is already at its new level.
        """
        for activity in room.unlocked_activities:
            if activity not in self.unlocked_activities:
                self.unlocked_activities.append(activity)

    def buy_sports_complex(self, room_id: str):
        if room_id == "sports_complex":
            self.sports_complex.increase_level()
            self.money -= SPORTS_COMPLEX_EVOLUTION_DICT[str(
                self.sports_complex.current_level)]["price"]
        else:
            bought_room: Room = self.sports_complex.buy_room(room_id=room_id)
            self.money -= ROOMS_EVOLUTION_DICT[room_id][str(
                bought_room.current_level)]["price"]

            self.add_activities_from_room(room=bought_room)

        self.update_athletes_bonus()

    def get_medals_from_edition(self, edition: int) -> list[Medal]:
        list_medals = []
        for medal in self.medals:
            if medal.edition == edition:
                list_medals.append(medal)

        # Sort the list of medals first by sport_id and then by athlete_id
        list_medals.sort(key=lambda medal: (
            medal.sport_id, medal.athlete_id), reverse=True)

        return list_medals

    def get_medals_from_athlete(self, athlete_id: str) -> list[Medal]:
        list_medals = []
        for medal in self.medals:
            if medal.athlete_id == athlete_id:
                list_medals.append(medal)

        # Sort the list of medals first by sport_id and then by edition
        list_medals.sort(key=lambda medal: (
            medal.sport_id, medal.edition), reverse=True)

        return list_medals

    def get_medals_from_sport(self, sport_id: str) -> list[Medal]:
        list_medals = []
        for medal in self.medals:
            if medal.sport_id == sport_id:
                list_medals.append(medal)

        # Begin with the last edition, and with the best medal of each edition
        list_medals.sort(key=lambda medal: (
            -medal.edition, ORDER_MEDALS.index(medal.type_medal), medal.athlete_id))

        return list_medals

    def get_best_medal_from_sport(self, sport_id: str) -> Medal | None:
        """
        Get the most valuable medal won in a sport, the last one if there are several of them.
        """
        return min(
            self.get_medals_from_sport(sport_id=sport_id),
            key=lambda medal: ORDER_MEDALS.index(medal.type_medal), default=None)

    def get_best_medal_source_from_athlete_in_sport(self, athlete_id: str, sport_id: str) -> str:
        order_medals = ["", "bronze", "silver", "gold"]
        best_medal_type = ""
        best_medal = None
        for medal in self.medals:
            if medal.athlete_id == athlete_id and medal.sport_id == sport_id:
                ref = order_medals.index(best_medal_type)
                current = order_medals.index(medal.type_medal)
                if current > ref:
                    best_medal_type = medal.type_medal
                    best_medal = medal
        if best_medal is None:
            return ""
        return best_medal.image

    def get_best_athlete_image(self) -> str:
        best_score: int = 0
        best_athlete: Athlete | None = None
        for athlete in self.team:
            if athlete.global_score_for_salary >= best_score:
                best_score = athlete.global_score_for_salary
                best_athlete = athlete
        if best_athlete is None:
            return ""
        return best_athlete.image

    def get_prestige_factor(self, sport_id: str) -> float:
        """
        Get the multiplier of the level of the rivals in a sport where Elysia often wins.

        The medals of the user attract better athletes, who lose interest when Elysia stops winning.
        """
        first_edition = self.current_edition - NUMBER_EDITIONS_PRESTIGE
        best_medals = {}
        for medal in self.get_medals_from_sport(sport_id=sport_id):
            if medal.edition >= first_edition:
                best_medals[medal.edition] = max(
                    best_medals.get(medal.edition, 0), PRESTIGE_MEDALS[medal.type_medal])
        return 1 + min(sum(best_medals.values()), MAX_PRESTIGE)

    def win_medal(self, sport_id: str, athlete_id: str, type: Literal["gold", "silver", "bronze"], edition: int, type_edition: Literal["summer", "winter"] = "summer"):
        new_medal = Medal(
            dict_to_load={
                "sport_id": sport_id,
                "athlete_id": athlete_id,
                "type_medal": type,
                "edition": edition,
                "type_edition": type_edition
            }
        )
        self.medals.append(new_medal)

    def go_to_next_trimester(self, is_fight: bool = False) -> str:
        """
        Apply the planning of the athletes and begin the next trimester.

        Parameters
        ----------
        is_fight : bool, optional (default is False)
            Whether the FIGHT has just taken place. The whole team is there, in the events or in
            the stands, so nobody follows any planning.

        Returns
        -------
        str
            Main action of the new trimester.
        """
        self.trimester_report = []
        self.competition_results = []
        self.update_athletes_bonus()

        active_athletes = self.team
        if is_fight:
            active_athletes = []
            self.money -= self.total_salaries

        # Update the amount of money due to salaries and activities, before the athletes progress
        self.money += sum(athlete.get_trimester_gained_money() for athlete in active_athletes)

        # Remember the sports where the athletes were beginners, to reward their progress
        for athlete in self.team:
            for dict_sport in athlete.sports.values():
                if dict_sport["points"] < POINTS_PER_RANK:
                    dict_sport["is_beginner"] = True

        first_athlete = self.get_first_athlete()
        self.previous_skills = {} if first_athlete is None else {
            "athlete_id": first_athlete.id,
            "points": {
                skill_id: skill["points"]
                for skill_id, skill in first_athlete.get_skills().items()}}

        # The user is told who recovers during the trimester, with a treatment or not
        health_issues = {
            athlete.id: athlete.health["type_injury"] for athlete in self.team if athlete.is_hurt}

        # Update the stats of the athletes and the game depending on the activities performed
        for athlete in active_athletes:
            for activity in athlete.get_effective_planning():
                activity.apply_activity(athlete=athlete, game=self)
                self.first_performers.setdefault(activity.id, athlete.id)
        self.keep_best_counter(
            "season_podiums", sum(result["money"] > 0 for result in self.competition_results))

        # The details are revealed with an animation
        money_competitions = sum(result["money"] for result in self.competition_results)
        if money_competitions > 0:
            self.add_to_report("competitions_money", MONEY=money_competitions)

        # Narcisse does his best to promote the sport in research
        researching_sport_id = self.get_current_unlocking_sport()
        if researching_sport_id is not None:
            self.progress_in_research(
                progress=self.get_lobbying_progress(sport_id=researching_sport_id))

        # Update the stats of the athletes according to their health
        for athlete in self.team:
            athlete.update_trimester_performance()
            if athlete.id in health_issues and not athlete.is_hurt:
                health_issue = health_issues[athlete.id]
                self.add_to_report(
                    health_issue.split("_")[0] + "_healed", NAME=athlete.full_name,
                    HEALTH=health_issue)
            if athlete.is_injured:
                athlete.lose_points_injury()
                self.add_to_report(
                    "injury_goes_on", NAME=athlete.full_name, POINTS=POINTS_LOST_INJURY)
        # The athletes who have just recovered can enjoy at least one trimester
        self.update_health_athletes(protected_ids=list(health_issues))
        self.experience_bonus = 0
        self.update_athletes_bonus()

        # Update the date
        if self.trimester != 4:
            self.trimester += 1
        else:
            self.trimester = 1
            self.year += 1
            self.begin_new_year()

        self.handle_unpaid_athletes()

        # Replace the activities that can not be performed anymore
        self.clean_plannings()

        return self.get_main_action()

    def get_first_athlete_progress(self) -> dict[str, float]:
        """
        Get the points won by the first athlete during the last trimester.

        Returns
        -------
        dict[str, float]
            Points won in each sport and each stat, without the ones which have not increased.
        """
        first_athlete = self.get_first_athlete()
        if first_athlete is None or first_athlete.id != self.previous_skills.get("athlete_id"):
            return {}
        previous_points = self.previous_skills["points"]
        return {
            skill_id: skill["points"] - previous_points.get(skill_id, 0)
            for skill_id, skill in first_athlete.get_skills().items()
            if skill["points"] > previous_points.get(skill_id, 0)}

    def clean_plannings(self) -> None:
        """
        Replace the activities that can not be performed, and the competitions that are already
        taken or finished.
        """
        set_competitions = set()
        for athlete in self.team:
            athlete.clean_planning()
            activity_id = athlete.current_planning[0]
            if ACTIVITIES[activity_id].category != "competition":
                continue
            if activity_id in set_competitions or not self.is_competition_season():
                athlete.current_planning = athlete.generate_default_planning()
            else:
                set_competitions.add(activity_id)

    def get_competition(self, activity_id: str) -> dict:
        """
        Get the data of a competition: its "favourite", and the "titles" and "date" of the user.
        """
        return self.competitions.setdefault(activity_id, {})

    def get_number_titles(self, activity_id: str) -> int:
        """
        Get the number of victories in a competition that the rivals still remember.
        """
        competition = self.competitions.get(activity_id, {})
        time_since_victory = self.date - competition.get("date", 0)
        # The old saves can contain more victories than the current limit
        return max(
            min(competition.get("titles", 0), MAX_TITLES) - time_since_victory // TIME_TITLE_FORGOTTEN, 0)

    def get_title_factor(self, activity_id: str) -> float:
        """
        Get the multiplier of the level of the rivals, who want to beat the title holder.
        """
        return 1 + TITLE_PER_VICTORY * self.get_number_titles(activity_id=activity_id)

    def win_competition(self, activity_id: str) -> None:
        competition = self.get_competition(activity_id=activity_id)
        old_titles = competition.get("titles", 0)
        competition["titles"] = min(
            self.get_number_titles(activity_id=activity_id) + 1, MAX_TITLES)
        competition["date"] = self.date
        # Contrary to the titles, the victories are never forgotten
        competition["victories"] = competition.get("victories", old_titles) + 1

    def is_competition_taken(self, activity_id: str, athlete: Athlete) -> bool:
        """
        Check whether another athlete represents Elysia in a competition.

        Parameters
        ----------
        activity_id : str
            Id of any activity.
        athlete : Athlete
            Athlete who would like to take part in it.

        Returns
        -------
        bool
            Always False if the activity is not a competition.
        """
        return ACTIVITIES[activity_id].category == "competition" and any(
            other.current_planning[0] == activity_id for other in self.team
            if other.id != athlete.id)

    def is_activity_open(self, activity_id: str, athlete: Athlete) -> bool:
        """
        Check that an activity is not a competition out of season or with another athlete.
        """
        if ACTIVITIES[activity_id].category != "competition":
            return True
        return self.is_competition_season() and \
            not self.is_competition_taken(activity_id=activity_id, athlete=athlete)

    def update_health_athletes(self, protected_ids: list[str]) -> None:
        """
        Choose randomly the athletes who become ill or injured during the trimester.

        Parameters
        ----------
        protected_ids : list[str]
            Ids of the athletes who cannot have any new health issue.
        """
        for athlete in self.team:
            if athlete.is_hurt or athlete.id in protected_ids:
                continue
            if INJURY in self.unlocked_modes and rd.random() < athlete.get_probability_injury():
                self.hurt_athlete(athlete=athlete, health_type=INJURY)
                # The athlete will have to rest
                athlete.injury_risk = 0
            elif ILLNESS in self.unlocked_modes and rd.random() < athlete.get_probability_illness():
                self.hurt_athlete(athlete=athlete, health_type=ILLNESS)

    def hurt_athlete(self, athlete: Athlete, health_type: Literal["illness", "injury"], time_absent: int | None = None) -> None:
        """
        Make an athlete unavailable, because of a random health issue.

        Parameters
        ----------
        athlete : Athlete
            Athlete to hurt.
        health_type : Literal["illness", "injury"]
            Type of the health issue.
        time_absent : int | None, optional (default is None)
            Number of trimesters, random if not specified.
        """
        possible_issues = INJURIES_DICT if health_type == INJURY else ILLNESSES_DICT
        # The most serious issues are the rarest ones
        weights = [1/max_time for _, max_time in possible_issues.values()]
        type_injury = rd.choices(list(possible_issues), weights=weights)[0]
        if time_absent is None:
            time_absent = rd.randint(*possible_issues[type_injury])

        athlete.make_unavailable(
            type_injury=type_injury, time_absent=time_absent)
        # The injuries reduce the skills, contrary to the illnesses. The points of the next trimesters
        # are lost later, only if the athlete is not healed
        if health_type == INJURY:
            athlete.lose_points_injury()

        self.add_to_report(
            health_type,
            NAME=athlete.full_name,
            HEALTH=type_injury,
            TIME=time_absent,
            POINTS=POINTS_LOST_INJURY)

    def get_unpaid_athlete(self, money: int) -> Athlete | None:
        """
        Get the athlete who would leave the team at the end of a trimester with this money.

        The athletes tolerate a debt of one trimester of salaries.
        """
        if self.year < YEAR_BEGIN_UNPAID_DEPARTURES or self.team == [] or \
                money >= -self.total_salaries:
            return None
        return max(self.team, key=lambda athlete: athlete.salary)

    def handle_unpaid_athletes(self) -> None:
        """
        The best paid athletes leave the team when there is no more money.
        """
        athlete = self.get_unpaid_athlete(money=self.money)
        if athlete is not None:
            self.unpaid_athlete_name = athlete.full_name
            self.remove_from_team(athlete=athlete, new_team=self.fired_team)
            self.add_to_report("unpaid_departure", NAME=athlete.full_name)

    def compute_average_level(self) -> int:
        if self.team == []:
            return MIN_LEVEL_ATHLETE

        # Take the average of the 5 best athletes
        list_athletes_scores = []
        for athlete in self.team:
            list_athletes_scores.append(athlete.global_score)
        list_athletes_scores.sort(reverse=True)

        list_five_best_athletes = list_athletes_scores
        if len(list_athletes_scores) > 5:
            list_five_best_athletes = list_athletes_scores[:5]

        average_score = sum(list_five_best_athletes) / \
            len(list_five_best_athletes)

        return max(average_score, MIN_LEVEL_ATHLETE)

    def get_number_trimesters_before_fight(self) -> int:
        """
        Compute the number of trimesters before the next FIGHT, 0 if it takes place now.
        """
        number_trimesters = -self.year % NB_YEARS_BETWEEN_EDITION * 4 + 3 - self.trimester
        return number_trimesters % (NB_YEARS_BETWEEN_EDITION * 4)

    def are_competitions_unlocked(self) -> bool:
        return any("competition_" in activity_id for activity_id in self.unlocked_activities)

    def is_protected_trimester(self) -> bool:
        """
        Check whether the competitions or the FIGHT take place now, so that no random event or
        dilemma can make an athlete unavailable at the last moment.
        """
        return self.trimester == TRIMESTER_COMPETITIONS

    def is_competition_season(self) -> bool:
        """
        Check whether the competitions take place during the current trimester.
        """
        return self.trimester == TRIMESTER_COMPETITIONS and \
            self.year % NB_YEARS_BETWEEN_EDITION != 0

    def get_number_trimesters_before_competitions(self) -> int:
        """
        Compute the number of trimesters before the next competitions, 0 if they take place now.
        """
        number_trimesters = (TRIMESTER_COMPETITIONS - self.trimester) % 4
        year = self.year + (self.trimester > TRIMESTER_COMPETITIONS)
        if year % NB_YEARS_BETWEEN_EDITION == 0:
            number_trimesters += 4
        return number_trimesters

    def get_number_competition_seasons(self, number_trimesters: int) -> int:
        """
        Count the seasons of competitions during the next trimesters, the current one included.
        """
        first_season = self.date - self.trimester + TRIMESTER_COMPETITIONS
        return sum(
            self.date <= date < self.date + number_trimesters and
            (date // 4) % NB_YEARS_BETWEEN_EDITION != 0
            for date in range(first_season, self.date + number_trimesters, 4))

    def get_number_trimesters_for_seasons(self, number_seasons: int) -> int:
        """
        Compute the number of trimesters needed to finish several seasons of competitions.
        """
        number_trimesters = 1
        while self.get_number_competition_seasons(
                number_trimesters=number_trimesters) < number_seasons:
            number_trimesters += 1
        return number_trimesters

    def get_main_action(self) -> str:

        main_action = "plan"  # or "begin_competition_{mode}"

        # Summer competition trimester 3 each 4 years
        if self.year % NB_YEARS_BETWEEN_EDITION == 0:
            if self.trimester == 3:
                main_action = "begin_competition_summer"

        return main_action

    def begin_new_year(self):
        for athlete in self.team:
            athlete.age += 1
            if "grow_old" in self.unlocked_modes:
                athlete.grow_old()
                if athlete.age == AGE_BEGIN_GROW_OLD + 1:
                    self.add_to_report("decline", NAME=athlete.full_name, AGE=athlete.age)

        # Olympe supports the sports complex every year
        if self.year >= YEAR_BEGIN_SUBSIDY:
            subsidy = SUBSIDY_PER_LEVEL[self.difficulty] * \
                self.sports_complex.current_level
            self.money += subsidy
            self.add_to_report("subsidy", MONEY=subsidy)

        # Some of the oldest athletes decide to retire
        if "retirement" in self.unlocked_modes:
            for athlete in self.team.copy():
                probability = PROBABILITY_RETIREMENT * (athlete.age - AGE_RETIREMENT)
                if rd.random() < probability:
                    self.remove_from_team(
                        athlete=athlete, new_team=self.retired_team)
                    self.add_to_report(
                        "retirement", NAME=athlete.full_name, AGE=athlete.age)

    def unlock_new_sport(self, sport_id: str, mode: Literal["summer", "winter"] = "summer"):
        self.sports_unlocking_progress[sport_id] = 1
        if mode == "summer":
            self.selected_athletes_summer[sport_id] = []
        elif mode == "winter":
            self.selected_athletes_winter[sport_id] = []

    def compute_total_spent_money_selection(self, mode: Literal["summer", "winter"] = "summer") -> int:
        total_money_spent = 0

        if mode == "summer":
            for sport_id in self.selected_athletes_summer:
                sport: Sport = SPORTS[sport_id]
                sport_category = sport.category
                price_sport = PRICE_FIGHT_SELECTION[sport_category]
                total_money_spent += price_sport * \
                    len(self.selected_athletes_summer[sport_id])

        elif mode == "winter":
            for sport_id in self.selected_athletes_winter:
                sport: Sport = SPORTS[sport_id]
                sport_category = sport.category
                price_sport = PRICE_FIGHT_SELECTION[sport_category]
                total_money_spent += price_sport * \
                    len(self.selected_athletes_winter[sport_id])

        return total_money_spent

    def get_price_selection_for_sport(self, sport_id: str, mode: Literal["summer", "winter"] = "summer") -> int:
        number_athletes_selected = self.get_number_athletes_selected_for_sport(
            sport_id=sport_id, mode=mode
        )
        sport: Sport = SPORTS[sport_id]
        return number_athletes_selected * PRICE_FIGHT_SELECTION[sport.category]

    def get_number_athletes_selected_for_sport(self, sport_id: str, mode: Literal["summer", "winter"] = "summer") -> int:
        if mode == "summer":
            return len(self.selected_athletes_summer[sport_id])
        return len(self.selected_athletes_winter[sport_id])

    def can_select_athlete(self, athlete: Athlete, sport_id: str, mode: Literal["summer", "winter"] = "summer") -> dict[str, bool]:
        dict_return = {
            "already_selected": False,
            "can_select": False
        }

        # If the athlete is not hurt
        if not athlete.is_hurt:
            athlete_id = athlete.id
            sport: Sport = SPORTS[sport_id]
            total_spends = self.compute_total_spent_money_selection(mode=mode)
            price_sport = PRICE_FIGHT_SELECTION[sport.category]
            number_athletes_selected = self.get_number_athletes_selected_for_sport(
                sport_id=sport_id, mode=mode
            )

            # If the number of athletes to select is not reached for summer
            if mode == "summer":
                if athlete_id in self.selected_athletes_summer[sport_id]:
                    dict_return["already_selected"] = True
                    dict_return["can_select"] = True
                else:
                    if number_athletes_selected < MAX_ATHLETES_TO_SELECT:
                        # If enough money to select another athlete
                        if self.money - total_spends - price_sport >= 0:
                            dict_return["can_select"] = True

            # If the number of athletes to select is not reached for winter
            if mode == "winter":
                if athlete_id in self.selected_athletes_winter[sport_id]:
                    dict_return["already_selected"] = True
                    dict_return["can_select"] = True
                else:
                    if number_athletes_selected < MAX_ATHLETES_TO_SELECT:
                        # If enough money to select another athlete
                        if self.money - total_spends - price_sport >= 0:
                            dict_return["can_select"] = True

        return dict_return

    def select_unselect_athlete(self, athlete_id: str, sport_id: str, mode: Literal["summer", "winter"] = "summer"):
        if mode == "summer":
            if athlete_id in self.selected_athletes_summer[sport_id]:
                self.selected_athletes_summer[sport_id].remove(athlete_id)
            else:
                self.selected_athletes_summer[sport_id].append(athlete_id)
        if mode == "winter":
            if athlete_id in self.selected_athletes_winter[sport_id]:
                self.selected_athletes_winter[sport_id].remove(athlete_id)
            else:
                self.selected_athletes_winter[sport_id].append(athlete_id)

    def set_last_time_played(self):
        self.last_time_played = datetime.now().strftime("%m/%d/%Y - %H:%M")

    def export_dict(self):
        return {
            "difficulty": self.difficulty,
            "total_time_played": self.total_time_played,
            "last_time_played": self.last_time_played,
            "unlocked_characters": self.unlocked_characters,
            "notifications_list": self.notifications_list,
            "unlocked_modes": self.unlocked_modes,
            "unlocked_menus": self.unlocked_menus,
            "unlocked_activities": self.unlocked_activities,
            "money": self.money,
            "year": self.year,
            "trimester": self.trimester,
            "team": [
                athlete.export_dict() for athlete in self.team],
            "fired_team": [
                athlete.export_dict() for athlete in self.fired_team],
            "retired_team": [
                athlete.export_dict() for athlete in self.retired_team],
            "recrutable_athletes": [
                athlete.export_dict() for athlete in self.recrutable_athletes],
            "countries": {
                country_id: country.export_dict() for country_id, country in self.countries.items()},
            "sports_complex": self.sports_complex.export_dict(),
            "medals": [
                medal.export_dict() for medal in self.medals],
            "sports_unlocking_progress": self.sports_unlocking_progress,
            "selected_athletes_summer": self.selected_athletes_summer,
            "selected_athletes_winter": self.selected_athletes_winter,
            "seen_dialogs": self.seen_dialogs,
            "first_sport": self.first_sport,
            "first_athlete_id": self.first_athlete_id,
            "previous_skills": self.previous_skills,
            "max_xp": MAX_XP,
            "fight_results": self.fight_results,
            "rivals_malus": self.rivals_malus,
            "has_cheated": self.has_cheated,
            "has_been_bankrupt": self.has_been_bankrupt,
            "first_performers": self.first_performers,
            "competitions": self.competitions,
            "number_fight_participants": self.number_fight_participants,
            "experience_bonus": self.experience_bonus,
            "trimester_report": self.trimester_report,
            "competition_results": self.competition_results,
            "pending_tutorials": self.pending_tutorials,
            "finished_guides": self.finished_guides,
            "pending_guides": self.pending_guides,
            "notifications_data": self.notifications_data,
            "dialogs_dates": self.dialogs_dates,
            "ending": self.ending,
            "ending_edition": self.ending_edition,
            "heritage": self.heritage,
            "counters": self.counters,
            "objectives": self.objectives,
            "objectives_edition": self.objectives_edition,
            "sponsor_offers": self.sponsor_offers,
            "pending_rewards": self.pending_rewards,
            "contracts": self.contracts,
            "dilemma": self.dilemma,
            "dilemmas_dates": self.dilemmas_dates,
            "unpaid_athlete_name": self.unpaid_athlete_name,
            "planning_templates": self.planning_templates,
            "champions": self.champions,
            "fight_rivals": self.fight_rivals,
            "scouted_sports": self.scouted_sports,
            "fight_state": self.fight_state
        }


class UserData():
    """
    A class to store the user data.
    """

    def __init__(self) -> None:
        data = load_json_file(PATH_USER_DATA)
        # These settings do not exist in the old saves
        self.settings = {
            "voice_volume": 0.5, "tutorial": True, "dialog_size": "normal", **data["settings"]}
        # The guides were only displayed once for all the games in the old saves
        old_guides = data.get("tutorial", {}).get("guides", [])
        for id_game in ("game_1", "game_2", "game_3"):
            if data.get(id_game) is not None:
                data[id_game].setdefault("finished_guides", list(old_guides))
        self.seen_dialogs = data.get("seen_dialogs", [])
        self.achievements = data.get("achievements", [])
        # Achievements whose notification has not been displayed yet
        self.new_achievements = data.get("new_achievements", [])
        self.total_time_played = data.get("total_time_played", 0)
        self.session_start_time = time.time()
        self.game_1 = Game(
            dict_to_load=data["game_1"]) if \
            "game_1" in data and data["game_1"] is not None else None
        self.game_2 = Game(
            dict_to_load=data["game_2"]) if \
            "game_2" in data and data["game_2"] is not None else None
        self.game_3 = Game(
            dict_to_load=data["game_3"]) if \
            "game_3" in data and data["game_3"] is not None else None
        self.save_changes()

    def get_game(self, id_game: int) -> Game:
        if id_game == 1:
            return self.game_1
        elif id_game == 2:
            return self.game_2
        else:
            return self.game_3

    @property
    def has_heritage(self) -> bool:
        """
        Whether the user has already finished a game and deserves a bonus in the next ones.
        """
        return "olympe_ending" in self.achievements or "ariane_ending" in self.achievements

    def start_new_game(self, difficulty: Literal["easy", "medium", "difficult"], heritage: str = "") -> int:
        new_game = Game(dict_to_load={
            "difficulty": difficulty,
            "heritage": heritage,
            "money": HERITAGE_MONEY if heritage == "money" else 0
        })

        if self.game_1 is None:
            self.game_1 = new_game
            return 1
        elif self.game_2 is None:
            self.game_2 = new_game
            return 2
        else:
            self.game_3 = new_game
            return 3

    def can_start_new_game(self):
        return self.game_1 is None or self.game_2 is None or self.game_3 is None

    def delete_game(self, id_game: int):
        if id_game == 1:
            self.game_1 = None
        elif id_game == 2:
            self.game_2 = None
        else:
            self.game_3 = None

    def stop_game(self, id_game: int | None):
        self.total_time_played += time.time() - self.session_start_time
        if id_game is not None:
            current_game = self.get_game(id_game=id_game)
            if current_game is not None:
                current_game.set_last_time_played()

    def save_changes(self) -> None:
        """
        Save the changes in the data.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """

        # Create the dictionary of data
        data = {
            "settings": self.settings,
            "game_1": self.game_1.export_dict() if self.game_1 is not None else None,
            "game_2": self.game_2.export_dict() if self.game_2 is not None else None,
            "game_3": self.game_3.export_dict() if self.game_3 is not None else None,
            "seen_dialogs": self.seen_dialogs,
            "achievements": self.achievements,
            "new_achievements": self.new_achievements,
            "total_time_played": self.total_time_played
        }

        # Save this dictionary
        save_json_file(
            file_path=PATH_USER_DATA,
            dict_to_save=data)


SPORTS = load_json_file(PATH_SPORTS)
for sport_id in SPORTS:
    SPORTS[sport_id] = Sport(
        dict_to_load={
            "id": sport_id,
            "stats": SPORTS[sport_id]["stats"],
            "requirements": SPORTS[sport_id]["requirements"],
            "arena": SPORTS[sport_id]["arena"]
        }
    )
SPORTS: dict[str, Sport]

temp_activities = load_json_file(PATH_ACTIVITIES)
ACTIVITIES = {}
for activity_id in temp_activities:
    activity_dict = temp_activities[activity_id]

    dict_to_load = {
        "id": activity_id,
        "effects": activity_dict.get("effects", []),
        "category": activity_dict.get("category", ""),
        "type_activity": activity_dict.get("type_activity", ""),
        "all_trimester": activity_dict.get("all_trimester", False),
        "price": activity_dict.get("price", 0),
        "gain": activity_dict.get("gain", 0),
        "condition": activity_dict.get("condition", None),
        "can_be_done_when_hurt": activity_dict.get("can_be_done_when_hurt", False),
        "can_be_done_when_ill": activity_dict.get("can_be_done_when_ill", False),
        "level_job": activity_dict.get("level_job", 1),
        "research_progress": activity_dict.get("research_progress", 0),
        "rivals_malus": activity_dict.get("rivals_malus", 0)
    }

    # Job activities
    if "_job" in activity_id:
        ACTIVITIES[activity_id] = JobActivity(
            dict_to_load=dict_to_load)

    # Interview activities
    elif activity_id == "interview":
        ACTIVITIES[activity_id] = InterviewActivity(
            dict_to_load=dict_to_load)

    # Sponsor activities
    elif activity_id == "sponsor":
        ACTIVITIES[activity_id] = SponsorActivity(
            dict_to_load=dict_to_load)

    # Tribune activities
    elif "tribune" in activity_id:
        ACTIVITIES[activity_id] = TribuneActivity(
            dict_to_load=dict_to_load)

    # Secret activities
    elif "secret_" in activity_id:
        ACTIVITIES[activity_id] = SecretActivity(
            dict_to_load=dict_to_load)

    # Competition activities
    elif "competition" in activity_id:
        list_infos = activity_id.split("_")
        type_competition = list_infos[1]
        category_sport = list_infos[2]
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            if str(sport.category) == category_sport:
                new_activity_id = f"competition_{type_competition}_{sport_id}_{category_sport}"
                new_dict_to_load = copy.deepcopy(dict_to_load)
                new_dict_to_load["id"] = new_activity_id
                new_dict_to_load["type_competition"] = type_competition
                new_dict_to_load["sport_id"] = sport_id
                new_dict_to_load["category_sport"] = int(category_sport)
                ACTIVITIES[new_activity_id] = CompetitionActivity(
                    dict_to_load=new_dict_to_load)

    # Sports activities
    elif "sports_" in activity_id:
        list_infos = activity_id.split("_")  # "sports_2_training_4"
        category_sport = list_infos[1]
        level_activity = list_infos[3]
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            if str(sport.category) == category_sport:
                new_activity_id = f"sports_{category_sport}_{sport_id}_training_{level_activity}"
                new_dict_to_load = copy.deepcopy(dict_to_load)
                new_dict_to_load["id"] = new_activity_id
                new_dict_to_load["level"] = int(level_activity)
                new_dict_to_load["sport_id"] = sport_id
                new_dict_to_load["category_sport"] = int(category_sport)
                ACTIVITIES[new_activity_id] = SportsActivity(
                    dict_to_load=new_dict_to_load)

    # Stats activities
    elif "stats_" in activity_id:
        # "stats_speed_2", "stats_speed_strength"
        list_infos = activity_id.split("_")
        first_stat = list_infos[1]
        second_element = list_infos[2]
        try:
            level = int(second_element)
            new_dict_to_load = copy.deepcopy(dict_to_load)
            new_dict_to_load["level"] = level
            new_dict_to_load["first_stat"] = first_stat
        except ValueError:
            second_stat = second_element
            new_dict_to_load = copy.deepcopy(dict_to_load)
            new_dict_to_load["first_stat"] = first_stat
            new_dict_to_load["second_stat"] = second_stat
            new_dict_to_load["level"] = 3
        ACTIVITIES[activity_id] = StatsActivity(
            dict_to_load=new_dict_to_load)

    # Transfer sport activities
    elif "transfer_sport" in activity_id:
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            if sport.category > 1:
                new_activity_id = f"transfer_sport_{sport_id}"
                new_dict_to_load = copy.deepcopy(dict_to_load)
                new_dict_to_load["id"] = new_activity_id
                new_dict_to_load["sport_id"] = sport_id
                ACTIVITIES[new_activity_id] = TransferSportActivity(
                    dict_to_load=new_dict_to_load)

    # Start new sport activities
    elif "start_new_sport" in activity_id:
        for sport_id in SPORTS:
            sport: Sport = SPORTS[sport_id]
            # The other sports are learned with a transfer
            if sport.category == 1:
                new_activity_id = f"start_new_sport_{sport_id}"
                new_dict_to_load = copy.deepcopy(dict_to_load)
                new_dict_to_load["id"] = new_activity_id
                new_dict_to_load["sport_id"] = sport_id
                ACTIVITIES[new_activity_id] = StartNewSportActivity(
                    dict_to_load=new_dict_to_load)

    # Other activities
    else:
        ACTIVITIES[activity_id] = Activity(
            dict_to_load=dict_to_load)
