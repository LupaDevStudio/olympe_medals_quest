"""
Module to handle all the backend of the game.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd
import os
from collections import Counter, defaultdict
from typing import Literal
import copy
if __name__ == "__main__":
    import sys
    sys.path.append("../")
    sys.path.append("./")

### Local imports ###

from tools.basic_tools import (
    load_json_file
)
from tools.constants import (
    TEXT,
    USER_DATA
)
from tools.data_structures import (
    MASSAGES,
    NB_YEARS_BETWEEN_EDITION,
    clamp,
    generate_learning_rates,
    Activity,
    Athlete,
    Game,
    Sport,
    LearnSportActivity,
    SecretActivity,
    SportsActivity,
    StatsActivity,
    TribuneActivity,
    ACTIVITIES,
    COUNTRIES_STRENGTH,
    DEFAULT_STATS_DICT,
    DEFAULT_STAT_DICT,
    EVENTS_DICT,
    FACTOR_RIVALS_DIFFICULTY,
    FACTOR_RIVALS_ENDLESS,
    FACTORS_RIVALS_FIRST_EDITIONS,
    LEVELS_RIVALS_FIGHT,
    MAX_RIVALS_MALUS,
    MAX_XP,
    MIN_LEVEL_ATHLETE,
    MIN_LEVEL_SPECIALIST,
    MIN_LEVEL_BI_SPECIALIST,
    LEARNING_RATE_DOUBLE_FLAME,
    LEARNING_RATE_FLAME,
    POINTS_PER_RANK,
    RANKS,
    ROOMS_EVOLUTION_DICT,
    SPORTS,
    SPORTS_COMPLEX_EVOLUTION_DICT,
    TRAITS,
    MAX_REPUTATION,
    MIN_AGE_ATHLETE,
    REWARD_FIGHT,
    COUNTRY_NAME
)
from tools.goals import (
    begin_sponsors,
    get_goal_text,
    update_contracts,
    update_objectives,
    update_podium_goals
)
from tools.path import (
    PATH_COUNTRIES,
    PATH_ATHLETES_IMAGES
)

#################
### Constants ###
#################

### Countries ###

countries_dict = load_json_file(PATH_COUNTRIES)

### First names and names ###

first_names_dict = {}
names_dict = {}
for country in countries_dict:
    first_names_dict[country] = countries_dict[country]["athletes_first_names"]
    names_dict[country] = countries_dict[country]["athletes_names"]

first_names_dict[COUNTRY_NAME] = {
    "male": [],
    "female": []
}
for key in first_names_dict:
    if key != COUNTRY_NAME:
        for first_name in first_names_dict[key]["male"]:
            first_names_dict[COUNTRY_NAME]["male"].append(first_name)
        for first_name in first_names_dict[key]["female"]:
            first_names_dict[COUNTRY_NAME]["female"].append(first_name)

names_dict[COUNTRY_NAME] = []
for key in first_names_dict:
    if key != COUNTRY_NAME:
        for name in names_dict[key]:
            names_dict[COUNTRY_NAME].append(name)

# Activities whose first performer is mentioned by a dialog
FIRST_PERFORMERS = {
    "first_massaged_athlete": MASSAGES,
    "first_briber": ["secret_bribe"]
}
# The first donations of Olympe depend on it: the coffers must be empty after two trimesters
SALARY_FIRST_ATHLETE = 1200
# Part of the reduction of the fatigue which is useless, from which the user is warned
MIN_REST_LOST = 0.005
# Limit of the raise of an athlete each year, the rest being asked the next year
MAX_YEARLY_RAISE = 0.5
# Effects of the dialogs making some athletes unavailable
HARMFUL_EFFECTS = {"epidemic", "partial_epidemic", "injured_athlete"}
# Panic of Hector when the team is empty
DIALOGS_NO_ATHLETES = ("hector_no_athletes", "hector_no_athletes_early")
# Dialog following a successful decision, for each achievement which needs it
DIALOGS_DILEMMAS = {
    "cooking_contest": "dilemma_theresa_competition_2",
    "sandcastle": "dilemma_simon_sand_3",
    "honour_bet": "dilemma_midas_bet_2",
    "fake_athletes": "dilemma_daphne_training_2",
    "speech": "dilemma_atlas_invitation_2"
}
# Each one with a different job
DIALOGS_ICARUS = (
    "icarus_lawyer", "icarus_cook", "icarus_journalist", "icarus_carpenter", "icarus_coach")

#################
### Functions ###
#################


def compute_salary(athlete: Athlete, game_difficulty: Literal["easy", "medium", "difficult"]) -> int:
    # Take into account the difficulty of the game
    if game_difficulty == "easy":
        base_salary = 500
        arithmetic_factor_salary = 7
        geometric_factor_salary = 1.9
    elif game_difficulty == "medium":
        base_salary = 1000
        arithmetic_factor_salary = 8
        geometric_factor_salary = 2
    else:
        base_salary = 1500
        arithmetic_factor_salary = 9
        geometric_factor_salary = 2.1

    score_athlete = athlete.global_score_for_salary
    salary = base_salary + ((arithmetic_factor_salary * score_athlete) ** geometric_factor_salary)*1000

    return int(salary * athlete.get_trait_factor("salary"))

def raise_salaries(GAME: Game, min_raise: float = 0) -> None:
    """
    Raise the salaries of the team according to the level of the athletes, and tell it to the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    min_raise : float, optional (default is 0)
        Smallest raise of all the athletes, compared to their current salary.
    """
    list_raises = []
    for athlete in GAME.team:
        previous_salary = athlete.salary
        new_salary = compute_salary(athlete=athlete, game_difficulty=GAME.difficulty)
        # The athletes never accept a lower salary
        new_salary = min(
            max(new_salary, round(previous_salary * (1 + min_raise))),
            round(previous_salary * (1 + MAX_YEARLY_RAISE)))
        if new_salary > previous_salary:
            athlete.set_salary(salary=new_salary)
            list_raises.append([athlete.full_name, previous_salary, new_salary])
    if list_raises != []:
        GAME.add_to_report("salary_raises", RAISES=list_raises)

def get_health_string(athlete: Athlete) -> str:
    is_hurt = athlete.is_hurt

    health = TEXT.injuries.get(
        athlete.health["type_injury"], TEXT.injuries[""])
    if is_hurt:
        time_absent = athlete.health["time_absent"]
        key_trimester = "trimesters" if time_absent > 1 else "trimester"
        health += f" - {time_absent} {TEXT.general[key_trimester].lower()}"

    return health

def get_trait_description(GAME: Game, trait: str) -> str:
    """
    Describe the effects of a trait, without the ones on something not introduced yet.

    Parameters
    ----------
    GAME : Game
        Current game.
    trait : str
        Id of the trait.

    Returns
    -------
    str
        Effects of the trait, empty if none of them is known.
    """
    my_text = TEXT.traits_effects
    are_injuries_known = "injury" in GAME.unlocked_modes
    dict_known = {
        "reputation": "reputation" in GAME.unlocked_modes,
        "fatigue": "fatigue" in GAME.unlocked_modes,
        "health_risk": are_injuries_known or "illness" in GAME.unlocked_modes
    }
    description = my_text["separator"].join(
        text for effect_id, text in TEXT.traits[trait]["description"].items()
        if dict_known.get(effect_id, True))
    description = description.replace(
        "[HEALTH_RISK]", my_text["all_health_risks" if are_injuries_known else "illness_risk"])
    return description[:1].upper() + description[1:]

def convert_ratio_to_percentage(ratio: float) -> str:
    return str(round(100 * ratio))

def get_injury_label(athlete: Athlete, fatigue: float, injury_risk: float) -> str:
    """
    Build the label showing how the probability to be injured will evolve.

    Parameters
    ----------
    athlete : Athlete
        Athlete concerned.
    fatigue : float
        Fatigue expected, between 0 and 1.
    injury_risk : float
        Injury risk expected, between 0 and 1.

    Returns
    -------
    str
        Label with the current and the expected probabilities.
    """
    return TEXT.general["injury_evolution"].replace(
        "@", convert_ratio_to_percentage(athlete.get_probability_injury())).replace(
        "€", convert_ratio_to_percentage(athlete.get_probability_injury(
            injury_risk=injury_risk, fatigue=fatigue)))

def get_reputation_label(reputation: float, new_reputation: float) -> str:
    """
    Build the label showing how the followers of an athlete will evolve.
    """
    reputation, new_reputation = round(reputation, 1), round(new_reputation, 1)
    # A decimal is displayed for the small variations
    number_decimals = int(
        round(reputation) == round(new_reputation) and reputation != new_reputation)
    return TEXT.general["reputation_evolution"].replace(
        "@", TEXT.format_followers(reputation, number_decimals=number_decimals)).replace(
        "€", TEXT.format_followers(new_reputation, number_decimals=number_decimals))

def format_money(money: int) -> str:
    """
    Separate the thousands of an amount of money according to the language.
    """
    return TEXT.format_number(money)

def get_rewards_text(category_sport: int) -> str:
    """
    Describe the money won with each medal of the FIGHT, for a category of sports.
    """
    text = TEXT.sports_menu["rewards"]
    for type_medal, reward in REWARD_FIGHT[category_sport].items():
        text = text.replace(f"[{type_medal.upper()}]", format_money(reward))
    return text

def get_potential_text(
        GAME: Game, athlete: Athlete, mode: Literal["name", "short", "description"]) -> str:
    """
    Describe the physical potential of an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    athlete : Athlete
        Athlete concerned.
    mode : Literal["name", "short", "description"]
        Potential alone, its shorter version, or explanations for the page of the athlete.

    Returns
    -------
    str
        Text to display, empty if the effects of the age are not known yet.
    """
    if "grow_old" not in GAME.unlocked_modes:
        return ""
    return TEXT.potential[mode].replace(
        "[POTENTIAL]", str(round(100 * athlete.get_physical_potential()))).replace(
        "[NEXT]", str(round(100 * athlete.get_physical_potential(years=1))))


def get_report_text(GAME: Game) -> str:
    """
    Convert the report of the trimester into a readable text.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    str
        Text to display, empty if nothing happened.
    """
    list_lines = []
    for event in GAME.trimester_report:
        text: str = TEXT.report[event["code"]]
        for key, value in event["parameters"].items():
            if key == "SPORT":
                value = TEXT.sports[value]["name"]
            elif key == "HEALTH":
                value = TEXT.injuries[value].lower()
            elif key == "REPUTATION":
                value = TEXT.format_followers(value)
            elif key == "MONEY":
                value = format_money(value)
            elif key == "GOAL":
                value = get_goal_text(goal=value)
            elif key == "RAISES":
                value = "\n".join(
                    f"  {name} : {format_money(previous)} -> {TEXT.add_currency(format_money(new))}"
                    for name, previous, new in value)
            text = text.replace(f"[{key}]", str(value))
        list_lines.append(text)
    return "\n\n".join(list_lines)

def get_list_full_activity_ids(list_activities: list[str], list_sports: list[str], athlete: Athlete | None = None, unlocked_sports: list[str] | None = None) -> list[str]:
    """
    Replace the generic activities by those corresponding to each sport.

    Parameters
    ----------
    list_activities : list[str]
        Ids of the unlocked activities.
    list_sports : list[str]
        Ids of the sports to consider for the trainings and the competitions.
    athlete : Athlete | None, optional (default is None)
        If specified, keep only the activities that this athlete can perform.
    unlocked_sports : list[str] | None, optional (default is None)
        Sports that the athlete can learn.

    Returns
    -------
    list[str]
        Full ids of the activities.
    """
    list_correct_activities = []
    for activity_id in list_activities:
        if "sports_" in activity_id:
            list_infos = activity_id.split("_") # "sports_2_training_4"
            category_sport = list_infos[1]
            level_activity = list_infos[3]

            # Add only the sports in list_sports
            for sport_id in list_sports:
                sport: Sport = SPORTS[sport_id]
                if str(sport.category) == category_sport:
                    list_correct_activities.append(
                        f"sports_{category_sport}_{sport_id}_training_{level_activity}")
        elif "competition_" in activity_id:
            list_infos = activity_id.split("_") # "competition_world_1"
            type_competition = list_infos[1]
            category_sport = list_infos[2]

            # Add only the sports in list_sports
            for sport_id in list_sports:
                sport: Sport = SPORTS[sport_id]
                if str(sport.category) == category_sport:
                    list_correct_activities.append(
                        f"competition_{type_competition}_{sport_id}_{category_sport}")
        elif activity_id in ["start_new_sport", "transfer_sport"] and unlocked_sports is not None:
            for sport_id in unlocked_sports:
                full_activity_id = f"{activity_id}_{sport_id}"
                if full_activity_id in ACTIVITIES:
                    list_correct_activities.append(full_activity_id)
        else:
            list_correct_activities.append(activity_id)

    if athlete is not None:
        list_correct_activities = [
            activity_id for activity_id in list_correct_activities
            if activity_id in ACTIVITIES and ACTIVITIES[activity_id].can_be_performed(athlete=athlete)]

    return list_correct_activities

def get_activity_name_or_description(full_activity_id: str, mode: Literal["name", "description"] = "name") -> str:
    if "sports_" in full_activity_id:
        list_infos = full_activity_id.split("_") # "sports_2_name_training_4"
        sport_id = list_infos[2]
        level_activity = list_infos[4]
        text = TEXT.activities[
            f"sports_training_{level_activity}"][mode].replace(
            "[SPORT]", TEXT.sports[sport_id]["name"]).replace(
            "[SPORT_LOWER]", TEXT.sports[sport_id]["name"].lower())
    elif "competition_" in full_activity_id:
        list_infos = full_activity_id.split("_") # "competition_world_cheese-rolling_1"
        type_competition = list_infos[1]
        sport_id = list_infos[2]
        category_sport = list_infos[3]
        text = TEXT.activities[
            f"competition_{type_competition}_{category_sport}"][mode].replace(
            "[SPORT]", TEXT.sports[sport_id]["name"]).replace(
            "[SPORT_LOWER]", TEXT.sports[sport_id]["name"].lower())
    elif "start_new_sport" in full_activity_id or "transfer_sport" in full_activity_id:
        generic_id = "start_new_sport" if "start_new_sport" in full_activity_id else "transfer_sport"
        sport_id = full_activity_id.replace(generic_id, "").removeprefix("_")
        if sport_id != "":
            name = TEXT.sports[sport_id]["name"]
            the_name = TEXT.sports[sport_id]["the_name"]
        else:
            name = TEXT.general["new_sport"]
            the_name = TEXT.general["a_new_sport"]
        text = TEXT.activities[generic_id][mode].replace(
            "[SPORT]", name).replace("[THE_SPORT]", the_name)
    else:
        text = TEXT.activities[full_activity_id][mode]

    return text

def split_activity_name(full_activity_id: str) -> tuple[str, str]:
    """
    Split the name of an activity into its common part and its level, or type of competition.

    Parameters
    ----------
    full_activity_id : str
        Id of the activity.

    Returns
    -------
    tuple[str, str]
        For instance "Force" and "Niv. 2", the last one being empty without different levels.
    """
    name = get_activity_name_or_description(full_activity_id=full_activity_id)
    if full_activity_id.startswith("competition_"):
        _, type_competition, sport_id, _ = full_activity_id.split("_")
        return TEXT.sports[sport_id]["name"], TEXT.competitions["types"][type_competition]
    for generic_id in ("start_new_sport", "transfer_sport"):
        if full_activity_id.startswith(f"{generic_id}_"):
            sport_id = full_activity_id.removeprefix(f"{generic_id}_")
            return TEXT.sports[sport_id]["name"], TEXT.schedule[generic_id]
    activity = ACTIVITIES.get(full_activity_id)
    if isinstance(activity, StatsActivity) and activity.second_stat is not None:
        return TEXT.stats[activity.first_stat], f"+ {TEXT.stats[activity.second_stat]}"
    common_name, _, level = name.rpartition(" - ")
    if common_name == "" or not level.startswith(TEXT.general["short_level"]):
        return name, ""
    return common_name, level

def group_activities(list_full_ids: list[str]) -> list[dict]:
    """
    Gather the levels of the same activity, and the competitions of the same sport.

    Parameters
    ----------
    list_full_ids : list[str]
        Ids of the activities.

    Returns
    -------
    list[dict]
        "name" of each group, and its "options" with the ids of the activities and the texts to
        choose between them. The name is complete if there is only one option. "sport_id" is empty
        if the group does not concern a sport.
    """
    dict_groups = {}
    for activity_id in list_full_ids:
        name, option = split_activity_name(full_activity_id=activity_id)
        dict_groups.setdefault(name, []).append((activity_id, option))

    order = {activity_id: index for index, activity_id in enumerate(ACTIVITIES)}
    list_groups = []
    for name, options in dict_groups.items():
        # The current activity can be added at the end of the list
        options.sort(key=lambda option: order[option[0]])
        if len(options) == 1:
            name = get_activity_name_or_description(full_activity_id=options[0][0])
        list_groups.append({
            "name": name,
            "options": options,
            "sport_id": getattr(ACTIVITIES[options[0][0]], "sport_id", None) or ""})
    return list_groups

def get_default_group(GAME: Game, athlete: Athlete, list_groups: list[dict]) -> dict:
    """
    Choose the most useful activity of a category for an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    athlete : Athlete
        Athlete who would perform the activity.
    list_groups : list[dict]
        Groups of activities of the category.

    Returns
    -------
    dict
        Group of the main sport of the athlete, or of the weakest skill required by this sport. It
        is the first one for the other categories.
    """
    main_sport = athlete.get_main_sport(list_sports=GAME.unlocked_sports)
    list_stats = [] if main_sport == "" else sorted(
        SPORTS[main_sport].stats, key=lambda stat: athlete.stats[stat]["points"])

    def get_priority(group: dict) -> int:
        activity: Activity = ACTIVITIES[group["options"][0][0]]
        if isinstance(activity, StatsActivity):
            return list_stats.index(activity.first_stat) \
                if activity.first_stat in list_stats else len(list_stats)
        return 0 if group["sport_id"] == main_sport else 1

    return min(list_groups, key=get_priority)

def get_default_option(athlete: Athlete, group: dict, activity_pos_in_planning: int) -> str:
    """
    Choose the level of an activity for an athlete.

    Parameters
    ----------
    athlete : Athlete
        Athlete who would perform the activity.
    group : dict
        Group containing the levels of the activity.
    activity_pos_in_planning : int
        Position of the activity in the planning.

    Returns
    -------
    str
        Id of the highest level, among the ones which are useful for a training. It is the first
        option if they are not levels.
    """
    list_ids = [
        activity_id for activity_id, text in group["options"]
        if text.startswith(TEXT.general["short_level"])]
    if list_ids == []:
        return group["options"][0][0]

    def is_useful(activity_id: str) -> bool:
        activity: Activity = ACTIVITIES[activity_id]
        if isinstance(activity, SportsActivity):
            gains, skill_id = activity.get_gain_sports(
                athlete, activity_pos_in_planning), activity.sport_id
        elif isinstance(activity, StatsActivity):
            gains, skill_id = activity.get_gain_stats(
                athlete, activity_pos_in_planning), activity.first_stat
        else:
            return True
        return gains.get(skill_id, 0) > 0

    return next(
        (activity_id for activity_id in reversed(list_ids) if is_useful(activity_id)),
        list_ids[-1])

def get_generic_activity_name_or_description(activity_id: str, mode: Literal["name", "description"] = "name") -> str:
    """
    Get the text of an activity unlocked by a room, before the choice of a sport.

    Parameters
    ----------
    activity_id : str
        Id of the activity, such as "sports_2_training_4" or "massage".
    mode : Literal["name", "description"], optional (default is "name")
        Text to return.

    Returns
    -------
    str
        Name or description of the activity.
    """
    if activity_id.startswith("sports_"):
        _, category_sport, _, level_activity = activity_id.split("_")
        name = TEXT.sports_complex["sports_category"].replace(
            "[CATEGORY]", category_sport)
        return TEXT.activities[f"sports_training_{level_activity}"][mode].replace(
            "[SPORT]", name).replace("[SPORT_LOWER]", name.lower())
    return get_activity_name_or_description(
        full_activity_id=activity_id, mode=mode)

def get_injury_effect_text(athlete: Athlete, activity: Activity, fatigue: float, injury_risk: float) -> str:
    """
    Describe how an activity changes the probability to be injured at the end of the trimester.

    Parameters
    ----------
    athlete : Athlete
        Athlete who would perform the activity.
    activity : Activity
        Activity to describe.
    fatigue : float
        Fatigue of the athlete before the activity.
    injury_risk : float
        Injury risk of the athlete before the activity.

    Returns
    -------
    str
        Probabilities before and after the activity, empty if they are the same.
    """
    probabilities = [
        100 * athlete.get_probability_injury(injury_risk=injury_risk, fatigue=fatigue),
        100 * athlete.get_probability_injury(
            injury_risk=clamp(injury_risk + activity.get_gain_injury_risk(athlete=athlete)),
            fatigue=clamp(fatigue + activity.get_gain_fatigue(athlete=athlete)))]
    # The small variations are only visible with a decimal
    texts = [str(round(probability)) for probability in probabilities]
    if texts[0] == texts[1]:
        texts = [TEXT.format_decimal(probability) for probability in probabilities]
    if texts[0] == texts[1]:
        return ""
    return TEXT.schedule["injury_evolution"].replace("@", texts[0]).replace("€", texts[1])


def get_activity_effects_text(GAME: Game, athlete: Athlete, activity: Activity, activity_pos_in_planning: int) -> str:
    """
    Describe the effects of an activity on an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    athlete : Athlete
        Athlete who would perform the activity.
    activity : Activity
        Activity to describe.
    activity_pos_in_planning : int
        Position of the activity in the planning.

    Returns
    -------
    str
        Text with one effect on each line, after a title giving the period concerned. Empty if there
        is no effect.
    """
    list_effects = []

    def add_effect(name: str, value: float, unit: str = "") -> None:
        if value != 0:
            sign = "+" if value > 0 else "-"
            number = TEXT.format_decimal(abs(value), number_decimals=2)
            list_effects.append(f"{name}{TEXT.colon}{sign}{number}{unit}")

    if activity.all_trimester:
        activity_pos_in_planning = 0
    gain_skills = {
        "sports": activity.get_gain_sports(
            athlete=athlete, activity_pos_in_planning=activity_pos_in_planning),
        "stats": activity.get_gain_stats(
            athlete=athlete, activity_pos_in_planning=activity_pos_in_planning)
    }

    # The gains stop once the potential of the athlete is reached
    current_skills = activity.compute_virtual_progress_previous_activities(
        athlete=athlete, activity_pos_in_planning=activity_pos_in_planning)
    for type_skill, gains in gain_skills.items():
        for skill_id, gain in gains.items():
            if skill_id in current_skills[type_skill]:
                gains[skill_id] = athlete.limit_gain(
                    skill_id, points=current_skills[type_skill][skill_id], gain=gain)

    for sport_id in gain_skills["sports"]:
        add_effect(TEXT.sports[sport_id]["name"], round(gain_skills["sports"][sport_id], 2))
    for stat in gain_skills["stats"]:
        add_effect(TEXT.stats[stat], round(gain_skills["stats"][stat], 2))

    if isinstance(activity, LearnSportActivity):
        points = round(activity.get_dict_new_sport(athlete=athlete)["points"])
        add_effect(TEXT.sports[activity.sport_id]["name"], points)

    if "reputation" in GAME.unlocked_modes and activity.get_gain_reputation(athlete=athlete) != 0:
        previous_activities = athlete.current_planning[:activity_pos_in_planning]
        list_effects.append(get_reputation_label(*[
            athlete.get_virtual_reputation(list_activities=list_activities)
            for list_activities in (previous_activities, previous_activities + [activity.id])]))
    if "fatigue" in GAME.unlocked_modes:
        add_effect(
            TEXT.schedule["fatigue"], round(100*activity.get_gain_fatigue(athlete=athlete)),
            TEXT.percent_unit)
    if "injury" in GAME.unlocked_modes:
        injury_text = get_injury_effect_text(
            athlete=athlete, activity=activity, fatigue=current_skills["fatigue"],
            injury_risk=current_skills["injury_risk"])
        if injury_text != "":
            list_effects.append(injury_text)

    # Progress of the research of a sport and level of the rivals during the next FIGHT
    research_progress = 0
    if isinstance(activity, TribuneActivity):
        research_progress = activity.gain_research_in_sport(game=GAME)
    elif isinstance(activity, SecretActivity):
        if GAME.get_current_unlocking_sport() is not None:
            research_progress = activity.research_progress
        add_effect(TEXT.schedule["rivals"], -round(100*activity.rivals_malus), TEXT.percent_unit)
    add_effect(TEXT.schedule["research"], round(100*research_progress), TEXT.percent_unit)

    if activity.healed_health_type is not None:
        list_effects.append(TEXT.schedule[
            "healing_injury" if activity.healed_health_type == "injury" else "healing"])

    # The fatigue can not be negative, so a better rest is sometimes useless. The rest is not the
    # purpose of the treatments
    elif "fatigue" in GAME.unlocked_modes and \
            current_skills["fatigue"] + activity.get_gain_fatigue(athlete=athlete) < -MIN_REST_LOST:
        list_effects.append(TEXT.schedule["rest_lost"])

    if len(list_effects) == 0:
        return ""

    # The activities of one month and the ones of three months can only be compared with the period
    period = "effects_trimester" if activity.all_trimester else "effects_month"
    return "\n".join([TEXT.schedule[period] + TEXT.colon.rstrip()] + list_effects)

##########################
### Athlete generation ###
##########################


def generate_age() -> int:
    # Probabilities for each age 18-19 / 20-24 / 25-29 / 30-35 / 36-40
    weights = [3, 4] + [4, 5, 5, 5, 4] + [3.5, 3, 2.5, 2, 1.5] + [
        1] * 6 + [0.75, 0.75, 0.5, 0.5, 0.25]
    age = rd.choices(range(MIN_AGE_ATHLETE, 41), weights=weights)
    return age[0]


def generate_stats_sports(main_sport: str, second_sport: str | None, level: float, profile: Literal["homogeneous", "specialist", "bi-specialist"]) -> dict:
    """
    Generate the dict of stats and sports for an athlete, given its type of profile.
    
    Parameters
    ----------
    main_sport : str
        Key of the main sport of the athlete.
    second_sport : str | None
        Key of the second sport of the athlete, if it exists.
    level : float
        Level of the athlete, comprised between 0 and 1.
    profile : Literal["homogeneous", "specialist", "bi-specialist"
        Type of the profile of the athlete.
        Homogeneous means the athlete is good/bad in all skills.
        Specialist means the athlete is good in the skills related to its main sport, and bad in the others.
        Bi-specialist means the athlete is good in the skills related to its main and second sports, and bad in the others.
    
    Returns
    -------
    dict, dict
        Dict of stats and dict of sports.
    """

    # Set the bounds for the random generation of points for the skills
    b_homogeneous = min(level+0.25*MIN_LEVEL_ATHLETE, 1)
    a_homogeneous = max(level-1.5*MIN_LEVEL_ATHLETE, 0)
    b_specialist = min(level+0.5*MIN_LEVEL_ATHLETE, 1)
    a_specialist = max(level, 0)
    b_non_specialist = min(level-MIN_LEVEL_ATHLETE, 1)
    a_non_specialist = max(level-2*MIN_LEVEL_ATHLETE, 0)

    ### Sports ###

    sports_dict = {
        main_sport: copy.deepcopy(DEFAULT_STAT_DICT)
    }
    if second_sport is not None:
        sports_dict[second_sport] = copy.deepcopy(DEFAULT_STAT_DICT)

    # Choose randomly the learning rates for the both sports
    sports_dict[main_sport]["learning_rate"] = generate_learning_rates(
        double_proba=0.06, simple_proba=0.25)
    if second_sport is not None:
        sports_dict[second_sport]["learning_rate"] = generate_learning_rates()

    # Choose randomly the values (points) according to level and type of profile
    if profile == "homogeneous":
        sports_dict[main_sport]["points"] = round((rd.random()*(
            b_homogeneous-a_homogeneous)+a_homogeneous)*MAX_XP, 3)
        if second_sport is not None:
            sports_dict[second_sport]["points"] = round((rd.random()*(
                b_homogeneous-a_homogeneous)+a_homogeneous)*MAX_XP, 3)
    elif profile == "specialist":
        sports_dict[main_sport]["points"] = round((rd.random()*(
            b_specialist-a_specialist)+a_specialist)*MAX_XP, 3)
        # Second sport non specialist
        if second_sport is not None:
            sports_dict[second_sport]["points"] = round((rd.random()*(
                b_non_specialist-a_non_specialist)+a_non_specialist)*MAX_XP, 3)
    elif profile == "bi-specialist":
        sports_dict[main_sport]["points"] = round((rd.random()*(
            b_specialist-a_specialist)+a_specialist)*MAX_XP, 3)
        if second_sport is not None:
            sports_dict[second_sport]["points"] = round((rd.random()*(
                b_specialist-a_specialist)+a_specialist)*MAX_XP, 3)

    ### Stats ###

    stats_related_to_main_sport = SPORTS[main_sport].stats
    if second_sport is not None:
        stats_related_to_second_sport = SPORTS[second_sport].stats

    stats_dict = copy.deepcopy(DEFAULT_STATS_DICT)
    for key in stats_dict:
        # Choose randomly the learning rates (talent = flams)
        stats_dict[key]["learning_rate"] = generate_learning_rates()

        # Choose randomly the stats according to the type of profile

        # If the stat is related to the second sport for the bi-specialist profile
        if second_sport is not None and profile == "bi-specialist" and key in stats_related_to_second_sport:
            stats_dict[key]["points"] = round((rd.random()*(
                b_specialist-a_specialist)+a_specialist)*MAX_XP, 3)
        
        # If the stat is related to the first sport for the specialists profiles
        elif profile in ["specialist", "bi-specialist"] and key in stats_related_to_main_sport:
            stats_dict[key]["points"] = round((rd.random()*(
                b_specialist-a_specialist)+a_specialist)*MAX_XP, 3)
        
        # If the stat is not related to any sport for specialists profiles
        elif profile in ["specialist", "bi-specialist"]:
            stats_dict[key]["points"] = round((rd.random()*(
                b_non_specialist-a_non_specialist)+a_non_specialist)*MAX_XP, 3)
        
        # If the profile is homogeneous
        else:
            stats_dict[key]["points"] = round((rd.random()*(
                b_homogeneous-a_homogeneous)+a_homogeneous)*MAX_XP, 3)

    return stats_dict, sports_dict

def generate_reputation(charm_dict: dict) -> int:
    charm = charm_dict["points"]
    # Maximum 250 points of reputation (to avoid very high salaries at the beginning)
    basis_reputation = 0.25 * charm * MAX_REPUTATION / MAX_XP
    random_number = rd.random() * MAX_REPUTATION * 0.05
    plus_mode = rd.randint(0, 1) == 1
    if plus_mode:
        reputation = basis_reputation + random_number
    else:
        reputation = basis_reputation - random_number
    if reputation < 0:
        return 0
    elif reputation > MAX_REPUTATION:
        return MAX_REPUTATION
    return reputation

def generate_recruit_price(salary: int, level: float, game_difficulty: Literal["easy", "medium", "difficult"]) -> int:
    # Basis of the recruit price
    if game_difficulty == "easy":
        basis_factor = 8
    elif game_difficulty == "medium":
        basis_factor = 10
    else:
        basis_factor = 12
    
    # Random margin between -10.000 and 10.000 depending on level
    multiplying_factor = 10
    if level > 0.8:
        multiplying_factor = 1000
    elif level > 0.6:
        multiplying_factor = 500
    elif level > 0.4:
        multiplying_factor = 100
    elif level > 0.2:
        multiplying_factor = 50
    random_margin = rd.randint(-50, 50)

    recruit_price = salary * basis_factor + random_margin * multiplying_factor
    if recruit_price <= 0:
        recruit_price = salary * basis_factor

    return int(recruit_price)

def generate_athlete(
        GAME: Game,
        country: str = COUNTRY_NAME,
        age: int | None = None,
        time_for_recruit: int | None = None,
        recruit_price: int | None = None,
        salary: int | None = None,
        max_level: float | None = None,
        main_sport: str = "random",
        second_sport: str | None = "random",
        gender: Literal["male", "female"] | None = None,
        trait: str | None = None,
        is_prodigy: bool = False) -> Athlete:
    """
    Generate an athlete of our country who can be recruited.

    The level of the athlete depends on the current level of the team. A prodigy always has the
    maximum level, specialised skills, and flames in the main sport and in its skills.
    """

    ### Athlete identity ###

    if gender is None:
        gender = rd.choice(["male", "female"])
    first_name = rd.choice(first_names_dict[country][gender])
    name = rd.choice(names_dict[country])
    # Don't generate the age for the first athlete of the game
    if age is None:
        age = generate_age()

    # Choose the time for recruit
    if time_for_recruit is None:
        time_for_recruit = rd.randint(2, 4)

    ### Level and profile ###

    # Choose the level
    if max_level is None:
        max_level = GAME.compute_average_level()
    a = max(MIN_LEVEL_ATHLETE, (max_level-MIN_LEVEL_ATHLETE))
    b = min(max_level, 1)
    level = b if is_prodigy else rd.random()*(b-a) + a

    # Change the level of the athlete depending on the difficulty of the game
    if GAME.difficulty == "easy":
        level = min(level*1.05, 1)
    elif GAME.difficulty == "difficult":
        level *= 0.95

    # Choose the profile of the athlete
    list_profiles = ["homogeneous"]
    if level > MIN_LEVEL_SPECIALIST:
        list_profiles.append("specialist")
    if level > MIN_LEVEL_BI_SPECIALIST:
        list_profiles.append("bi-specialist")
    profile = "specialist" if is_prodigy else rd.choice(list_profiles)

    ### Stats and sports ###

    if main_sport == "random":
        # Main sport among those unlocked
        main_sport = rd.choice(GAME.unlocked_sports)
    if second_sport == "random":
        # Second sport among all sports of the current category or less
        list_second_sports = GAME.get_all_sports_from_current_category_or_less()
        if main_sport in list_second_sports:
            list_second_sports.remove(main_sport)
        second_sport = rd.choice(list_second_sports)
    
    stats, sports = generate_stats_sports(
        main_sport=main_sport,
        second_sport=second_sport,
        level=level,
        profile=profile)
    if is_prodigy:
        sports[main_sport]["learning_rate"] = LEARNING_RATE_DOUBLE_FLAME
        for stat in SPORTS[main_sport].stats:
            stats[stat]["learning_rate"] = max(
                stats[stat]["learning_rate"], LEARNING_RATE_FLAME)
        # The other skills are not neglected, contrary to those of the specialists
        for dict_stat in stats.values():
            min_points = MAX_XP * max(level - rd.uniform(0.1, 0.2), 0)
            dict_stat["points"] = max(dict_stat["points"], round(min_points, 3))

    ### Reputation ###

    reputation = generate_reputation(stats["charm"])

    ### Athlete ###

    dict_to_load = {
        "first_name": first_name,
        "gender": gender,
        "nationality": country,
        "name": name,
        "age": age,
        "time_for_recruit": time_for_recruit,
        "reputation": reputation,
        "stats": stats,
        "sports": sports,
        "trait": rd.choice(list(TRAITS)) if trait is None else trait
    }

    athlete = Athlete(dict_to_load=dict_to_load)
    athlete.limit_to_potential()

    ### Costs ###

    # Salary
    if salary is None:
        salary = compute_salary(athlete=athlete, game_difficulty=GAME.difficulty)
    athlete.set_salary(salary=salary)

    # Recruit price
    if recruit_price is None:
        recruit_price = generate_recruit_price(
            salary=salary,
            level=level,
            game_difficulty=GAME.difficulty)
    athlete.set_recruit_price(recruit_price=recruit_price)

    return athlete

def add_basic_recruits(
        GAME: Game, number: int, max_price: int | None = None,
        with_last_sport: bool = False) -> None:
    """
    Add recrutable athletes with a basic level, practicing the first sport by default.

    Parameters
    ----------
    GAME : Game
        Current game.
    number : int
        Number of athletes to add.
    max_price : int | None, optional (default is None)
        Highest recruit price accepted by the athletes.
    with_last_sport : bool, optional (default is False)
        Whether all the athletes except one practice the last sport accepted at the FIGHT.
    """
    new_athletes_list = []
    for index in range(number):
        athlete = generate_athlete(
            GAME=GAME,
            main_sport=GAME.unlocked_sports[-1] if with_last_sport and index > 0 else
            GAME.first_sport,
            max_level=MIN_LEVEL_SPECIALIST,
            age=rd.randint(MIN_AGE_ATHLETE, 28),
            time_for_recruit=4)
        if max_price is not None:
            athlete.set_recruit_price(min(athlete.recruit_price, max_price))
        new_athletes_list.append(athlete)
    GAME.update_recrutable_athletes(
        new_athletes_list=new_athletes_list, new_trimester=False)

def add_recruits_new_sports(GAME: Game, list_sports: list[str]) -> list[Athlete]:
    # Three new athletes for each sport that has just been unlocked
    return [
        generate_athlete(GAME=GAME, main_sport=sport_id)
        for sport_id in list_sports for _ in range(3)]

def unlock_official_sport(GAME: Game, sport_id: str) -> None:
    """
    Unlock immediately a sport of the last category and attract new athletes.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport to unlock.
    """
    GAME.unlock_new_sport(sport_id=sport_id)
    GAME.update_recrutable_athletes(
        new_athletes_list=add_recruits_new_sports(GAME=GAME, list_sports=[sport_id]),
        new_trimester=False)
    update_achievements(GAME=GAME)
    USER_DATA.save_changes()

def generate_rival(GAME: Game, country: str, sport_id: str) -> Athlete:
    """
    Generate an athlete of another country taking part in the FIGHT.

    The portrait is not created here, since it is only useful when the results are displayed.

    Parameters
    ----------
    GAME : Game
        Current game.
    country : str
        Id of the country.
    sport_id : str
        Id of the sport.

    Returns
    -------
    Athlete
        Rival athlete.
    """
    sport: Sport = SPORTS[sport_id]
    level = rd.uniform(*LEVELS_RIVALS_FIGHT[sport.category])
    level *= COUNTRIES_STRENGTH[country] * FACTOR_RIVALS_DIFFICULTY[GAME.difficulty]
    level *= GAME.get_prestige_factor(sport_id=sport_id)
    if GAME.ending != "":
        level *= 1 + FACTOR_RIVALS_ENDLESS * (GAME.current_edition - GAME.ending_edition)
    level *= FACTORS_RIVALS_FIRST_EDITIONS.get(GAME.current_edition, 1)

    points = clamp(level * MAX_XP, max_value=MAX_XP)
    stats = copy.deepcopy(DEFAULT_STATS_DICT)
    for stat in stats:
        stats[stat]["points"] = points if stat in sport.stats else points / 2

    gender = rd.choice(["male", "female"])
    return Athlete(dict_to_load={
        "first_name": rd.choice(first_names_dict[country][gender]),
        "name": rd.choice(names_dict[country]),
        "gender": gender,
        "nationality": country,
        "age": generate_age(),
        "stats": stats,
        "sports": {sport_id: {"points": points, "learning_rate": 1}},
        "trait": ""
    })

def delete_portrait(athlete: Athlete) -> None:
    """
    Delete the portrait of an athlete that will never be displayed anymore.

    Parameters
    ----------
    athlete : Athlete
        Athlete concerned.
    """
    for file_name in os.listdir(PATH_ATHLETES_IMAGES):
        if athlete.id in file_name:
            os.remove(os.path.join(PATH_ATHLETES_IMAGES, file_name))

def generate_and_add_first_athlete(GAME: Game, main_sport: str) -> None:

    # Woman athlete at the beginning
    gender = "female"

    first_athlete = generate_athlete(
        GAME=GAME,
        age=rd.randint(MIN_AGE_ATHLETE, 22),
        recruit_price=0,
        salary=SALARY_FIRST_ATHLETE,
        main_sport=main_sport,
        second_sport=None,
        gender=gender,
        # Revealed when the traits are introduced
        trait=""
    )

    GAME.update_recrutable_athletes(new_athletes_list=[first_athlete])
    GAME.recruit_athlete(GAME.recrutable_athletes[0])
    GAME.first_athlete_id = first_athlete.id
    USER_DATA.save_changes()

#####################
### Notifications ###
#####################

def get_events_dict(dialog_code: str) -> dict:
    """
    Find the details of an event, whatever its type.

    Parameters
    ----------
    dialog_code : str
        Id of the event.

    Returns
    -------
    dict
        Details of the event, empty if it is not referenced.
    """
    for type_event in EVENTS_DICT:
        if dialog_code in EVENTS_DICT[type_event]:
            return EVENTS_DICT[type_event][dialog_code]
    return {}

def get_known_tutorials(list_games: list[Game]) -> list[str]:
    """
    Get the tutorials that the user has already discovered, to not reveal the rest of the story.

    Parameters
    ----------
    list_games : list[Game]
        All the games of the user.

    Returns
    -------
    list[str]
        Ids of the tutorials, in the order of the texts.
    """
    known_tutorials = set()
    for game in list_games:
        tutorials = [
            tutorial_id for dialog_id in game.seen_dialogs
            for tutorial_id in get_events_dict(
                dialog_code=dialog_id).get("effects", {}).get("tutorials", [])]
        # These ones do not depend on a dialog
        conditions = {
            "objectives": game.objectives != [],
            "contracts": "sponsors" in game.counters,
            "event": "event" in game.counters,
            "endless": game.ending != ""
        }
        tutorials += [tutorial_id for tutorial_id, is_known in conditions.items() if is_known]
        known_tutorials.update(tutorials)
    return [tutorial_id for tutorial_id in TEXT.tutorial if tutorial_id in known_tutorials]

def check_event_conditions(GAME: Game, conditions: dict) -> bool:
    """
    Check if all the conditions needed to launch an event are satisfied.

    Parameters
    ----------
    GAME : Game
        Current game.
    conditions : dict
        Conditions extracted from the events file.

    Returns
    -------
    bool
        True if the event can be launched.
    """
    for key, value in conditions.items():
        if key == "min_year":
            is_satisfied = GAME.year >= value
        elif key == "max_year":
            is_satisfied = GAME.year <= value
        elif key == "number_athletes":
            is_satisfied = GAME.number_athletes == value
        elif key == "min_number_athletes":
            is_satisfied = GAME.number_athletes >= value
        elif key == "unlocked_characters":
            is_satisfied = set(value) <= set(GAME.unlocked_characters)
        elif key == "unlocked_menus":
            is_satisfied = set(value) <= set(GAME.unlocked_menus)
        elif key == "unlocked_modes":
            is_satisfied = set(value) <= set(GAME.unlocked_modes)
        elif key == "min_room_level":
            is_satisfied = GAME.get_room_level(room_id=value[0]) >= value[1]
        elif key == "min_sports_complex_level":
            is_satisfied = GAME.sports_complex.current_level >= value
        elif key == "max_room_level":
            is_satisfied = GAME.get_room_level(room_id=value[0]) <= value[1]
        elif key == "seen_dialog":
            is_satisfied = value in GAME.seen_dialogs
        elif key == "not_seen_dialog":
            is_satisfied = value not in GAME.seen_dialogs
        elif key == "years_since_dialog":
            dialog_date = GAME.dialogs_dates.get(value[0])
            is_satisfied = dialog_date is not None and GAME.date - dialog_date >= 4 * value[1]
        elif key == "max_trimesters_before_fight":
            is_satisfied = GAME.get_number_trimesters_before_fight() <= value
        elif key == "min_trimesters_before_fight":
            is_satisfied = GAME.get_number_trimesters_before_fight() >= value
        elif key == "place_in_team":
            is_satisfied = (GAME.number_athletes < GAME.max_athletes) == value
        elif key == "min_medals":
            is_satisfied = len(GAME.medals) >= value
        elif key == "researching_sport":
            is_satisfied = (GAME.get_current_unlocking_sport() is not None) == value
        elif key == "min_number_sports":
            is_satisfied = len(GAME.unlocked_sports) >= value
        elif key == "min_age":
            is_satisfied = any(athlete.age >= value for athlete in GAME.team)
        elif key == "lack_of_money":
            is_satisfied = (GAME.money < 0) == value
        elif key == "unpaid_departure":
            is_satisfied = (GAME.unpaid_athlete_name != "") == value
        elif key == "first_fight_medals":
            medals = GAME.get_medals_from_edition(edition=1)
            is_satisfied = (medals[0].type_medal if medals != [] else None) in value
        elif key == "medals":
            is_satisfied = any(
                SPORTS[medal.sport_id].category == value[0] and medal.type_medal in value[1]
                for medal in GAME.medals)
        elif key == "gold_all_sports":
            gold_sports = {
                medal.sport_id for medal in GAME.medals if medal.type_medal == "gold"}
            is_satisfied = (gold_sports >= set(SPORTS)) == value
        elif key == "min_number_sports_category":
            is_satisfied = sum(
                SPORTS[sport_id].category == value[0]
                for sport_id in GAME.unlocked_sports) >= value[1]
        elif key == "without_cheating":
            is_satisfied = not GAME.has_cheated
        elif key == "without_bankruptcy":
            is_satisfied = (not GAME.has_been_bankrupt) == value
        elif key == "before_ending":
            is_satisfied = (GAME.ending == "") == value
        elif key == "performed_activities":
            is_satisfied = not set(value).isdisjoint(GAME.first_performers)
        elif key == "fight_without_medal":
            # Only just after a FIGHT with at least one athlete of the team
            is_satisfied = (
                GAME.year % NB_YEARS_BETWEEN_EDITION == 0 and GAME.trimester == 4 and
                GAME.number_fight_participants > 0 and
                GAME.get_medals_from_edition(edition=GAME.current_edition) == []) == value
        else:
            raise ValueError(f"Unknown condition of event: {key}")

        if not is_satisfied:
            return False
    return True

def choose_athlete_event(GAME: Game, mode: str) -> Athlete | None:
    """
    Choose the athlete concerned by an event.

    Parameters
    ----------
    GAME : Game
        Current game.
    mode : str
        "first_athlete", "first_massaged_athlete", "first_briber", "most_tired_athlete" or
        "oldest_athlete".

    Returns
    -------
    Athlete | None
        Athlete chosen, None if the team is empty.
    """
    if GAME.team == []:
        return None
    if mode == "oldest_athlete":
        return max(GAME.team, key=lambda athlete: athlete.age)
    if mode in FIRST_PERFORMERS:
        list_ids = [GAME.first_performers.get(activity) for activity in FIRST_PERFORMERS[mode]]
        for athlete in GAME.team:
            if athlete.id in list_ids:
                return athlete
    if mode == "most_tired_athlete":
        return max(
            GAME.team, key=lambda athlete: (not athlete.is_hurt, athlete.fatigue))
    return GAME.get_first_athlete()

def is_story_event_possible(GAME: Game, event_id: str) -> bool:
    """
    Check that an event of the story has not been seen yet, and that its date is reached.
    """
    event_dict = EVENTS_DICT["story"][event_id]
    # The events hurting some athletes wait for the end of the competitions or of the FIGHT
    if GAME.is_protected_trimester() and not HARMFUL_EFFECTS.isdisjoint(event_dict["effects"]):
        return False
    return event_id not in GAME.seen_dialogs and "year" in event_dict and \
        (GAME.year, GAME.trimester) >= (event_dict["year"], event_dict["trimester"])

def update_notifications(GAME: Game) -> None:
    """
    Choose the events that occur during the current trimester.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    list_events = []

    ### For story events ###

    for event_id, event_dict in EVENTS_DICT["story"].items():
        if not is_story_event_possible(GAME=GAME, event_id=event_id):
            continue
        # Some events are the direct continuation of another one of the same trimester
        conditions = event_dict.get("conditions", {}).copy()
        if conditions.get("seen_dialog") in [event[1] for event in list_events]:
            del conditions["seen_dialog"]
        if check_event_conditions(GAME=GAME, conditions=conditions):
            list_events.append([event_dict.get("order", 1), event_id])

    ### For repeatable events ###

    for event_id, event_dict in EVENTS_DICT["repeatable_events"].items():
        if check_event_conditions(GAME=GAME, conditions=event_dict["conditions"]):
            list_events.append([event_dict.get("order", 1), event_id])

    ### For random events ###

    # Only one random event at the same time, and only when the story is quiet. There is not any of
    # them during the competitions and the FIGHT
    if list_events == [] and not GAME.is_protected_trimester():
        for event_id, event_dict in EVENTS_DICT["random_events"].items():
            if event_dict.get("only_once", False) and event_id in GAME.seen_dialogs:
                continue
            probability = event_dict["probability"]
            if "probability_per_level" in event_dict:
                room_id, room_probability = event_dict["probability_per_level"]
                probability += room_probability * GAME.get_room_level(room_id=room_id)
            if rd.random() < probability and check_event_conditions(
                    GAME=GAME, conditions=event_dict["conditions"]):
                list_events.append([1, event_id])
                break

    ### For endings ###

    # The story ends with the first gold medal in an official sport
    if GAME.ending == "" and check_event_conditions(GAME=GAME, conditions={"medals": [3, ["gold"]]}):
        for event_id, event_dict in EVENTS_DICT["endings"].items():
            if check_event_conditions(GAME=GAME, conditions=event_dict["conditions"]):
                list_events.append([10, event_id])
                break

    # Sort the list of events with their order
    list_events.sort(key=lambda event: event[0])

    # Update the list of notifications
    GAME.notifications_list = [event_id for _, event_id in list_events]
    GAME.notifications_data = {}
    for event_id in GAME.notifications_list:
        choose_notification_data(GAME=GAME, event_id=event_id)

def choose_notification_data(GAME: Game, event_id: str) -> None:
    """
    Save the athlete concerned by an event, if there is one.
    """
    mode_athlete = get_events_dict(dialog_code=event_id).get("pass_athlete_name")
    # This athlete is not in the team anymore
    if mode_athlete == "unpaid_athlete":
        GAME.notifications_data[event_id] = {
            "athlete_id": "",
            "name_athlete": GAME.unpaid_athlete_name
        }
        return
    athlete = choose_athlete_event(GAME=GAME, mode=mode_athlete) if mode_athlete else None
    if athlete is not None:
        GAME.notifications_data[event_id] = {
            "athlete_id": athlete.id,
            "name_athlete": athlete.full_name
        }

def add_immediate_notifications(GAME: Game) -> list[str]:
    """
    Add the events caused by a decision of the user, without waiting for the next trimester.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    list[str]
        Ids of the new events.
    """
    list_events = [
        event_id for event_id, event_dict in EVENTS_DICT["story"].items()
        if event_dict.get("immediate", False) and
        event_id not in GAME.notifications_list and
        is_story_event_possible(GAME=GAME, event_id=event_id) and
        check_event_conditions(GAME=GAME, conditions=event_dict.get("conditions", {}))]
    GAME.notifications_list += list_events
    for event_id in list_events:
        choose_notification_data(GAME=GAME, event_id=event_id)
    return list_events

def add_new_elements(list_to_update: list, new_elements: list) -> None:
    for element in new_elements:
        if element not in list_to_update:
            list_to_update.append(element)

def spread_epidemic(GAME: Game, time_absent: int, probability: float = 1) -> None:
    """
    Make several athletes of the team ill.

    Parameters
    ----------
    GAME : Game
        Current game.
    time_absent : int
        Number of trimesters of the illness.
    probability : float, optional (default is 1)
        Probability for each athlete to be ill.
    """
    for athlete in GAME.team:
        if not athlete.is_hurt and rd.random() < probability:
            GAME.hurt_athlete(
                athlete=athlete, health_type="illness", time_absent=time_absent)

def apply_dialog_effects(GAME: Game, effects: dict, notification_data: dict) -> None:
    """
    Apply the consequences of a dialog on the game.

    Parameters
    ----------
    GAME : Game
        Current game.
    effects : dict
        Effects extracted from the events file.
    notification_data : dict
        Details of the notification, such as the athlete concerned.
    """
    for key_effect, value_effect in effects.items():
        if key_effect == "money":
            GAME.money += value_effect

        elif key_effect == "money_restart":
            # Clear the debts of the team
            GAME.money = max(GAME.money, 0) + value_effect

        elif key_effect in ["unlocked_characters", "unlocked_modes", "unlocked_menus", "unlocked_activities"]:
            add_new_elements(
                list_to_update=getattr(GAME, key_effect),
                new_elements=value_effect)

        elif key_effect == "tutorials":
            GAME.pending_tutorials += value_effect

        elif key_effect == "objectives":
            # Imported here because the missions do not depend on this module
            from tools.goals import generate_objectives
            generate_objectives(GAME=GAME)

        elif key_effect == "recruits":
            add_basic_recruits(GAME=GAME, **value_effect)

        elif key_effect == "epidemic":
            spread_epidemic(GAME=GAME, time_absent=value_effect)

        elif key_effect == "partial_epidemic":
            spread_epidemic(
                GAME=GAME, time_absent=value_effect, probability=0.4)

        elif key_effect == "injured_athlete":
            athlete = GAME.get_athlete_from_id(
                athlete_id=notification_data.get("athlete_id", ""))
            if athlete in GAME.team and not athlete.is_hurt:
                GAME.hurt_athlete(
                    athlete=athlete, health_type="injury", time_absent=value_effect)

        elif key_effect == "fatigue":
            for athlete in GAME.team:
                athlete.fatigue = clamp(athlete.fatigue + value_effect)

        elif key_effect == "experience_bonus":
            GAME.experience_bonus = value_effect
            GAME.update_athletes_bonus()
            GAME.add_to_report("experience_bonus", BONUS=int(100*value_effect))

        elif key_effect == "reveal_traits":
            for athlete in GAME.reveal_traits():
                GAME.add_to_report(
                    "trait_revealed",
                    NAME=athlete.full_name,
                    TRAIT=TEXT.traits[athlete.trait]["name"],
                    DESCRIPTION=get_trait_description(GAME=GAME, trait=athlete.trait))

        elif key_effect == "min_raise":
            raise_salaries(GAME=GAME, min_raise=value_effect)

        elif key_effect == "rivals_malus":
            GAME.rivals_malus = min(GAME.rivals_malus + value_effect, MAX_RIVALS_MALUS)
            GAME.add_to_report("rivals_malus", MALUS=round(100*value_effect))

        elif key_effect == "bankruptcy":
            GAME.has_been_bankrupt = True

        elif key_effect == "ending":
            GAME.ending = value_effect
            # The last FIGHT has just been finished
            GAME.ending_edition = GAME.current_edition
            GAME.pending_tutorials.append("endless")

def finish_dialog(GAME: Game, dialog_code: str) -> None:
    """
    Save that a dialog has been seen and apply its effects.

    Parameters
    ----------
    GAME : Game
        Current game.
    dialog_code : str
        Id of the dialog.
    """
    # Update the USER_DATA
    if dialog_code not in USER_DATA.seen_dialogs:
        USER_DATA.seen_dialogs.append(dialog_code)

    # Update the list of seen dialogs
    if dialog_code not in GAME.seen_dialogs:
        GAME.seen_dialogs.append(dialog_code)
    GAME.dialogs_dates[dialog_code] = GAME.date

    # Apply effects of the dialogs if some
    apply_dialog_effects(
        GAME=GAME,
        effects=get_events_dict(dialog_code=dialog_code).get("effects", {}),
        notification_data=GAME.notifications_data.get(dialog_code, {}))

    begin_sponsors(GAME=GAME)

    # Remove the dialog from the notifications list
    if dialog_code in GAME.notifications_list:
        GAME.notifications_list.remove(dialog_code)

    # Special case for the introduction
    if dialog_code == "introduction":
        launch_new_phase(GAME=GAME)

    update_achievements(GAME=GAME)
    USER_DATA.save_changes()

####################
### Achievements ###
####################

def get_achievements_progress(GAME: Game) -> dict[str, tuple[float, float]]:
    """
    Compute the progress of all the achievements in a game.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    dict[str, tuple[float, float]]
        Current value and value to reach, for each id of achievement.
    """
    gold_categories = [
        SPORTS[medal.sport_id].category for medal in GAME.medals if medal.type_medal == "gold"]
    gold_sports = {medal.sport_id for medal in GAME.medals if medal.type_medal == "gold"}
    # Types of medals won in each event, and sports with a medal in each edition
    types_events, sports_editions = defaultdict(set), defaultdict(set)
    for medal in GAME.medals:
        types_events[(medal.edition, medal.sport_id)].add(medal.type_medal)
        sports_editions[medal.edition].add(medal.sport_id)
    medals_athletes = Counter(medal.athlete_id for medal in GAME.medals)

    victories = {
        activity_id: competition.get("victories", competition.get("titles", 0))
        for activity_id, competition in GAME.competitions.items()}
    types_victories = {
        activity_id.split("_")[1] for activity_id, number in victories.items() if number > 0}

    points_beginners = [
        dict_sport["points"] for athlete in GAME.team for dict_sport in athlete.sports.values()
        if dict_sport.get("is_beginner", False)]
    list_points = [
        skill["points"] for athlete in GAME.team for skill in athlete.get_skills().values()]
    max_reputation = max((athlete.reputation for athlete in GAME.team), default=0)

    return {
        "first_medal": (len(GAME.medals), 1),
        "gold_1": (gold_categories.count(1), 1),
        "gold_2": (gold_categories.count(2), 1),
        "gold_3": (gold_categories.count(3), 1),
        "gold_all": (len(gold_sports), len(SPORTS)),
        "full_podium": (int(any(len(types) == 3 for types in types_events.values())), 1),
        "medals_sports": (max(map(len, sports_editions.values()), default=0), 5),
        "medals_athlete": (max(medals_athletes.values(), default=0), 5),
        "fourth_place": (min(GAME.counters.get("fourth_places", 0), 1), 1),
        "enemy_beaten": (min(GAME.counters.get("enemy_beaten", 0), 1), 1),
        "world_tour": (len(types_victories), 3),
        "title_holder": (max(victories.values(), default=0), 3),
        "season_podiums": (GAME.counters.get("season_podiums", 0), 5),
        "medals_10": (len(GAME.medals), 10),
        "medals_50": (len(GAME.medals), 50),
        "team_5": (GAME.number_athletes, 5),
        "team_20": (GAME.number_athletes, 20),
        "from_zero": (max(points_beginners, default=0), RANKS.index("A") * POINTS_PER_RANK),
        "athlete_sports": (max((len(athlete.sports) for athlete in GAME.team), default=0), 4),
        "retired_champion": (int(any(
            medals_athletes[athlete.id] > 0 for athlete in GAME.retired_team)), 1),
        "hurt_team": (sum(athlete.is_hurt for athlete in GAME.team), 3),
        "all_rooms": (len(GAME.sports_complex.rooms_bought), len(ROOMS_EVOLUTION_DICT)),
        "contracts": (GAME.counters.get("contracts", 0), 5),
        "money": (max(GAME.money, 0), 1000000),
        "sports_10": (len(GAME.unlocked_sports), 10),
        "sports_all": (len(GAME.unlocked_sports), len(SPORTS)),
        "sports_complex": (
            GAME.sports_complex.current_level, len(SPORTS_COMPLEX_EVOLUTION_DICT)),
        "no_athletes": (int(any(
            dialog_id in GAME.seen_dialogs for dialog_id in DIALOGS_NO_ATHLETES)), 1),
        "no_money": (int("hector_no_money" in GAME.seen_dialogs), 1),
        "bad_potion": (int("diana_potions_bad" in GAME.seen_dialogs), 1),
        "icarus": (
            sum(dialog_id in GAME.seen_dialogs for dialog_id in DIALOGS_ICARUS),
            len(DIALOGS_ICARUS)),
        # The dialogs of the decisions are only saved for all the games
        **{
            achievement_id: (int(dialog_id in USER_DATA.seen_dialogs), 1)
            for achievement_id, dialog_id in DIALOGS_DILEMMAS.items()},
        "reputation": (max_reputation, 900),
        "rank_s": (max(list_points, default=0), RANKS.index("S") * POINTS_PER_RANK),
        "secrets": (int(GAME.has_cheated), 1),
        "olympe_ending": (int(GAME.ending == "olympe"), 1),
        "ariane_ending": (int(GAME.ending == "ariane"), 1),
        "difficult": (int(GAME.ending != "" and GAME.difficulty == "difficult"), 1)
    }


def get_unlocked_achievements(GAME: Game) -> list[str]:
    """
    Get the ids of the achievements satisfied by the current state of the game.
    """
    return [
        achievement_id for achievement_id, (value, target)
        in get_achievements_progress(GAME=GAME).items() if value >= target]


def update_achievements(GAME: Game) -> None:
    """
    Unlock the new achievements, whose notifications are displayed as soon as possible.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    for achievement_id in get_unlocked_achievements(GAME=GAME):
        if achievement_id not in USER_DATA.achievements:
            USER_DATA.achievements.append(achievement_id)
            USER_DATA.new_achievements.append(achievement_id)

#############
### Phase ###
#############

def get_number_new_recruits(GAME: Game) -> int:
    # The more sports are unlocked, the more athletes want to join the team
    number_sports_unlocked = len(GAME.unlocked_sports)
    if number_sports_unlocked < 3:
        return rd.randint(0, 2)
    elif number_sports_unlocked < 8:
        return rd.randint(2, 6)
    elif number_sports_unlocked < 13:
        return rd.randint(4, 8)
    elif number_sports_unlocked < 20:
        return rd.randint(6, 10)
    return rd.randint(8, 12)

def launch_new_phase(GAME: Game, is_fight: bool = False) -> str:
    """
    Go to the next trimester and prepare everything that happens at its beginning.

    Parameters
    ----------
    GAME : Game
        Current game.
    is_fight : bool, optional (default is False)
        Whether the FIGHT has just taken place.

    Returns
    -------
    str
        Main action of the new trimester.
    """
    # Imported here because the dilemmas depend on this module
    from tools.dilemmas import choose_dilemma

    previous_sports = GAME.unlocked_sports

    # Go to next trimester
    main_action = GAME.go_to_next_trimester(is_fight=is_fight)

    # Handle recrutements
    if "recruit" in GAME.unlocked_menus:
        previous_recruits = GAME.recrutable_athletes

        # When we just unlock a sport, three new athletes of this sport are added
        new_sports = [
            sport_id for sport_id in GAME.unlocked_sports if sport_id not in previous_sports]
        new_athletes_list = add_recruits_new_sports(
            GAME=GAME, list_sports=new_sports)

        # Classic generation at random when no particular event
        if new_sports == []:
            new_athletes_list = [
                generate_athlete(GAME=GAME) for _ in range(get_number_new_recruits(GAME=GAME))]

        GAME.update_recrutable_athletes(
            new_athletes_list=new_athletes_list)

        # The athletes who are not interested anymore do not need any portrait
        for athlete in previous_recruits:
            if athlete not in GAME.recrutable_athletes:
                delete_portrait(athlete=athlete)

    # Update the salaries at the beginning of the year
    if "salary_augmentation" in GAME.unlocked_modes and GAME.trimester == 1:
        raise_salaries(GAME=GAME)

    # Update the missions of Olympe and the contracts of the sponsors
    update_podium_goals(GAME=GAME)
    update_objectives(GAME=GAME)
    update_contracts(GAME=GAME)

    # Update the list of notifications
    update_notifications(GAME=GAME)
    choose_dilemma(GAME=GAME)

    update_achievements(GAME=GAME)
    USER_DATA.save_changes()

    return main_action
