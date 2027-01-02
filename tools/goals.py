"""
Module to handle the missions given by Olympe and the contracts signed with the sponsors.

Both of them are goals, stored in the game as dictionaries with the following keys:
"type", "target", "baseline" (value of the counter when the goal has been given) and "done".
"""

###############
### Imports ###
###############

### Python imports ###

import math
import random as rd

### Local imports ###

from tools.basic_tools import (
    load_json_file
)
from tools.constants import (
    TEXT
)
from tools.data_structures import (
    Game,
    NB_YEARS_BETWEEN_EDITION,
    POINTS_PER_RANK,
    RANKS,
    SPORTS,
    SPORTS_COMPLEX_EVOLUTION_DICT,
    convert_points_to_tier_rank
)
from tools.path import (
    PATH_SPONSORS
)

#################
### Constants ###
#################

SPONSORS_DICT: dict[str, dict] = load_json_file(PATH_SPONSORS)

# Goals counted from the moment when they are given, contrary to the other ones
CUMULATIVE_GOALS = ["medals", "gold", "podiums", "interviews", "rooms", "sports"]
# Reputation from which another goal of reputation would be almost impossible or already reached
MAX_REPUTATION_GOAL = 900

# Number of athletes asked in the first sports complex
SMALL_TEAM_SIZE = 3

### Missions of Olympe ###

NUMBER_OBJECTIVES = 3
# Rewards multiplied by the level of the sports complex
REWARD_OBJECTIVE = 15000
REWARD_ALL_OBJECTIVES = 30000

### Sponsors ###

MAX_CONTRACTS = 2
NUMBER_SPONSOR_OFFERS = 3
# Minimum and maximum advances, multiplied by the level of the sports complex
ADVANCE_CONTRACT = (15000, 30000)
RATIO_BONUS_CONTRACT = 1
# The best rank asked for a skill, S
MAX_SKILL_GOAL = (len(RANKS) - 1) * POINTS_PER_RANK
RATIO_PENALTY_CONTRACT = 1.25
# Part of the advance given for each type of goal, some of them being much easier than others
FACTORS_GOALS = {
    "medals": 1.2,
    "gold": 1.5,
    "podiums": 0.8,
    "interviews": 0.5,
    "sports": 1,
    "team_size": 0.4,
    "money": 0.7,
    "reputation": 0.8,
    "skill_rank": 0.8
}
# Part of the athletes who should be on a podium at each season of competitions
RATIO_PODIUMS = 0.2
# Minimum and maximum durations in trimesters
DURATION_CONTRACT = (5, 8)
# For the contracts about the podiums of the competitions
MAX_SEASONS_CONTRACT = 2

#################
### Functions ###
#################

### Goals ###


def get_goal_value(GAME: Game, type_goal: str) -> int:
    """
    Compute the current value of the quantity followed by a type of goal.

    Parameters
    ----------
    GAME : Game
        Current game.
    type_goal : str
        Type of the goal.

    Returns
    -------
    int
        Current value.
    """
    if type_goal == "medals":
        return len(GAME.medals)
    if type_goal == "gold":
        return sum(medal.type_medal == "gold" for medal in GAME.medals)
    if type_goal in ["podiums", "interviews"]:
        return GAME.counters.get(type_goal, 0)
    if type_goal == "complex_level":
        return GAME.sports_complex.current_level
    # Only in the old saves
    if type_goal == "rooms":
        return GAME.sports_complex.current_level + sum(
            room.current_level for room in GAME.sports_complex.rooms_bought.values())
    if type_goal == "sports":
        return len(GAME.unlocked_sports)
    if type_goal == "team_size":
        return GAME.number_athletes
    if type_goal == "money":
        return GAME.money
    if type_goal == "reputation":
        return int(max((athlete.reputation for athlete in GAME.team), default=0))
    if type_goal == "skill_rank":
        return int(max((
            skill["points"] for athlete in GAME.team
            for skill in athlete.get_skills().values()), default=0))
    raise ValueError(f"Unknown type of goal: {type_goal}")


def get_goal_progress(GAME: Game, goal: dict) -> int:
    """
    Get the progress of a goal, between 0 and its target.
    """
    if goal["done"]:
        return goal["target"]
    progress = get_goal_value(GAME=GAME, type_goal=goal["type"]) - goal["baseline"]
    return min(max(progress, 0), goal["target"])


def is_goal_available(GAME: Game, type_goal: str) -> bool:
    """
    Check that the user already has what is needed to reach a type of goal.
    """
    if type_goal == "podiums":
        return GAME.are_competitions_unlocked() and \
            GAME.get_number_competition_seasons(
                number_trimesters=GAME.get_number_trimesters_before_fight()) > 0
    if type_goal == "interviews":
        return "interview" in GAME.unlocked_activities
    if type_goal == "reputation":
        return "interview" in GAME.unlocked_activities and \
            get_goal_value(GAME=GAME, type_goal=type_goal) < MAX_REPUTATION_GOAL
    if type_goal == "complex_level":
        return GAME.is_room_introduced(room_id="sports_complex") and \
            GAME.sports_complex.current_level < len(SPORTS_COMPLEX_EVOLUTION_DICT)
    if type_goal == "team_size":
        return "recruit" in GAME.unlocked_menus and GAME.number_athletes < GAME.max_athletes
    if type_goal == "sports":
        return "narcisse" in GAME.unlocked_characters and len(GAME.unlocked_sports) < len(SPORTS)
    if type_goal == "skill_rank":
        return get_goal_value(GAME=GAME, type_goal=type_goal) < MAX_SKILL_GOAL
    return True


def generate_goal(
        GAME: Game, type_goal: str, difficulty: float = 1, duration: int | None = None) -> dict:
    """
    Create a goal adapted to the current state of the team.

    Parameters
    ----------
    GAME : Game
        Current game.
    type_goal : str
        Type of the goal.
    difficulty : float, optional (default is 1)
        Multiplier of the progress asked to the user.
    duration : int | None, optional (default is None)
        Number of trimesters to reach the goal, until the next FIGHT if not specified.

    Returns
    -------
    dict
        Goal, always harder than the current state of the team.
    """
    value = get_goal_value(GAME=GAME, type_goal=type_goal)
    if type_goal == "medals":
        last_medals = GAME.get_medals_from_edition(edition=GAME.current_edition - 1)
        target = min(1 + len(last_medals), 3 * len(GAME.unlocked_sports))
    elif type_goal == "gold":
        target = 1
    elif type_goal == "podiums":
        # The competitions only take place once a year
        number_seasons = GAME.get_number_competition_seasons(
            number_trimesters=GAME.get_number_trimesters_before_fight()
            if duration is None else duration)
        target = math.ceil(
            max(RATIO_PODIUMS * GAME.number_athletes * difficulty, 1) * max(number_seasons, 1))
    elif type_goal == "interviews":
        target = math.ceil(max(3, GAME.number_athletes) * difficulty)
    elif type_goal == "complex_level":
        target = value + 1
    elif type_goal == "sports":
        target = 1
    elif type_goal == "team_size":
        # A few athletes are enough at the beginning of the game, when the money is rare
        target = max(value + 1, SMALL_TEAM_SIZE) if GAME.sports_complex.current_level == 1 else \
            min(value + 1 + math.ceil(difficulty), GAME.max_athletes)
    elif type_goal == "money":
        # Round to the upper 50 000 $
        target = 50000 * (1 + max(GAME.money, 50000) * 1.5 // 50000)
    elif type_goal == "reputation":
        target = min(50 * math.ceil((value + 60 * difficulty) / 50), 950)
    else:
        # Reach the next rank, or the one after if it is too close
        target = min(
            POINTS_PER_RANK * math.ceil((value + 5 * difficulty) / POINTS_PER_RANK),
            MAX_SKILL_GOAL)
    return {
        "type": type_goal,
        "target": int(target),
        "baseline": value if type_goal in CUMULATIVE_GOALS else 0,
        "done": False
    }


def format_goal_value(type_goal: str, value: int) -> str:
    if type_goal == "money":
        return TEXT.add_currency(TEXT.format_number(value))
    if type_goal == "skill_rank":
        return convert_points_to_tier_rank(points=value)[0]
    if type_goal == "reputation":
        return TEXT.format_followers(value)
    return str(value)


def get_goal_text(goal: dict) -> str:
    """
    Get the sentence describing a goal.
    """
    key = "one" if goal["target"] == 1 and "one" in TEXT.goals[goal["type"]] else "text"
    return TEXT.goals[goal["type"]][key].replace(
        "@", format_goal_value(type_goal=goal["type"], value=goal["target"]))


def get_goal_progress_text(GAME: Game, goal: dict) -> str:
    if goal["done"]:
        return TEXT.goals["done"]
    progress = get_goal_progress(GAME=GAME, goal=goal)
    return format_goal_value(type_goal=goal["type"], value=progress) + " / " + \
        format_goal_value(type_goal=goal["type"], value=goal["target"])

### Rewards ###


def add_reward(GAME: Game, money: int, goal: dict | None = None, sponsor: str = "") -> None:
    """
    Keep a reward until the user takes it.

    Parameters
    ----------
    GAME : Game
        Current game.
    money : int
        Amount of the reward.
    goal : dict | None, optional (default is None)
        Goal reached, None for the bonus when all the missions are accomplished.
    sponsor : str, optional (default is "")
        Id of the sponsor of the contract, empty for the missions of Olympe.
    """
    GAME.pending_rewards.append({
        "money": money,
        "goal": None if goal is None else {"type": goal["type"], "target": goal["target"]},
        "sponsor": sponsor
    })


def check_goals(GAME: Game) -> None:
    """
    Add the rewards of the missions and of the contracts which have just been fulfilled.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    for objective in GAME.objectives:
        if objective["done"] or get_goal_progress(
                GAME=GAME, goal=objective) < objective["target"]:
            continue
        objective["done"] = True
        add_reward(GAME=GAME, money=get_reward_objective(GAME=GAME), goal=objective)
        if all(other_objective["done"] for other_objective in GAME.objectives):
            add_reward(GAME=GAME, money=get_reward_all_objectives(GAME=GAME))

    for contract in GAME.contracts.copy():
        if get_goal_progress(GAME=GAME, goal=contract) >= contract["target"]:
            add_reward(
                GAME=GAME, money=contract["bonus"], goal=contract, sponsor=contract["sponsor"])
            GAME.increase_counter("contracts")
            GAME.contracts.remove(contract)


def get_reward_text(reward: dict) -> str:
    """
    Describe the goal at the origin of a reward.
    """
    if reward["goal"] is None:
        return TEXT.objectives["all_missions"]
    text = get_goal_text(goal=reward["goal"])
    if reward["sponsor"] != "":
        text = SPONSORS_DICT[reward["sponsor"]]["name"] + TEXT.colon + text
    return text


def get_pending_rewards(GAME: Game, from_sponsors: bool | None = None) -> list[dict]:
    """
    Get the rewards waiting for the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    from_sponsors : bool | None, optional (default is None)
        Whether to get those of the sponsors or those of Olympe, all of them if not specified.

    Returns
    -------
    list[dict]
        Rewards.
    """
    return [
        reward for reward in GAME.pending_rewards
        if from_sponsors is None or (reward["sponsor"] != "") == from_sponsors]


def claim_rewards(GAME: Game, from_sponsors: bool | None = None) -> int:
    """
    Give the pending rewards to the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    from_sponsors : bool | None, optional (default is None)
        Whether to give those of the sponsors or those of Olympe, all of them if not specified.

    Returns
    -------
    int
        Money received.
    """
    list_rewards = get_pending_rewards(GAME=GAME, from_sponsors=from_sponsors)
    money = sum(reward["money"] for reward in list_rewards)
    GAME.money += money
    GAME.pending_rewards = [
        reward for reward in GAME.pending_rewards if reward not in list_rewards]
    return money

### Missions of Olympe ###


def get_next_edition(GAME: Game) -> int:
    """
    Get the number of the edition to prepare, which changes just after each FIGHT.
    """
    is_fight_over = GAME.year % NB_YEARS_BETWEEN_EDITION == 0 and GAME.trimester == 4
    return GAME.current_edition + int(is_fight_over)


def get_reward_objective(GAME: Game) -> int:
    return REWARD_OBJECTIVE * GAME.sports_complex.current_level


def get_reward_all_objectives(GAME: Game) -> int:
    return REWARD_ALL_OBJECTIVES * GAME.sports_complex.current_level


def generate_objectives(GAME: Game) -> None:
    """
    Choose the missions of Olympe for the next edition of the FIGHT.
    """
    has_gold = any(medal.type_medal == "gold" for medal in GAME.medals)
    first_type = rd.choice(["medals", "gold"]) if has_gold else "medals"
    other_types = [
        type_goal for type_goal in [
            "podiums", "interviews", "complex_level", "sports", "team_size", "money", "reputation", "skill_rank"]
        if is_goal_available(GAME=GAME, type_goal=type_goal)]
    list_types = [first_type] + rd.sample(
        other_types, k=min(NUMBER_OBJECTIVES - 1, len(other_types)))

    GAME.objectives = [
        generate_goal(GAME=GAME, type_goal=type_goal, difficulty=2) for type_goal in list_types]

    GAME.objectives_edition = get_next_edition(GAME=GAME)


def replace_old_objectives(GAME: Game) -> None:
    """
    Replace the missions about the rooms of the old saves, which could be impossible.
    """
    if not is_goal_available(GAME=GAME, type_goal="complex_level"):
        return
    GAME.objectives = [
        generate_goal(GAME=GAME, type_goal="complex_level")
        if objective["type"] == "rooms" and not objective["done"] else objective
        for objective in GAME.objectives]


def update_objectives(GAME: Game) -> None:
    """
    Check the missions, and give new ones after each FIGHT.

    The first ones are given by Olympe in a dialog.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    if GAME.objectives == []:
        return

    check_goals(GAME=GAME)
    replace_old_objectives(GAME=GAME)
    if GAME.objectives_edition != get_next_edition(GAME=GAME):
        GAME.add_to_report(
            "objectives_end",
            NUMBER=sum(objective["done"] for objective in GAME.objectives),
            TOTAL=len(GAME.objectives))
        generate_objectives(GAME=GAME)

### Sponsors ###


def are_sponsors_unlocked(GAME: Game) -> bool:
    """
    Check that the sponsors can be received, or that some contracts have already been signed.
    """
    return GAME.can_receive_sponsors() or GAME.contracts != [] or \
        get_pending_rewards(GAME=GAME, from_sponsors=True) != []


def generate_sponsor_offers(GAME: Game) -> None:
    """
    Choose the contracts proposed by the sponsors during the year.
    """
    current_sponsors = [contract["sponsor"] for contract in GAME.contracts]
    list_sponsors = [
        sponsor_id for sponsor_id in SPONSORS_DICT if sponsor_id not in current_sponsors]
    rd.shuffle(list_sponsors)

    GAME.sponsor_offers = []
    for sponsor_id in list_sponsors:
        list_types = [
            type_goal for type_goal in SPONSORS_DICT[sponsor_id]["goals"]
            if is_goal_available(GAME=GAME, type_goal=type_goal)]
        if list_types == []:
            continue
        type_goal = rd.choice(list_types)
        # The medals can only be won during the FIGHT
        if type_goal == "medals":
            duration = GAME.get_number_trimesters_before_fight() + 1
        else:
            duration = rd.randint(*DURATION_CONTRACT)
        # The competitions only take place once a year
        if type_goal == "podiums":
            number_seasons = rd.randint(1, MAX_SEASONS_CONTRACT)
            duration = GAME.get_number_trimesters_for_seasons(number_seasons=number_seasons)
        offer = generate_goal(
            GAME=GAME, type_goal=type_goal, difficulty=rd.choice([1, 1.5]), duration=duration)
        advance = 1000 * round(
            rd.uniform(*ADVANCE_CONTRACT) * GAME.sports_complex.current_level *
            FACTORS_GOALS[type_goal] / 1000)
        offer.update({
            "sponsor": sponsor_id,
            "duration": duration,
            "advance": advance,
            "bonus": int(advance * RATIO_BONUS_CONTRACT),
            "penalty": int(advance * RATIO_PENALTY_CONTRACT)
        })
        if type_goal == "podiums":
            offer["number_seasons"] = number_seasons
        GAME.sponsor_offers.append(offer)
        if len(GAME.sponsor_offers) == NUMBER_SPONSOR_OFFERS:
            break


def can_sign_contract(GAME: Game) -> bool:
    return len(GAME.contracts) < MAX_CONTRACTS


def sign_contract(GAME: Game, offer: dict) -> None:
    """
    Accept the offer of a sponsor and receive the advance.

    Parameters
    ----------
    GAME : Game
        Current game.
    offer : dict
        Offer to accept.
    """
    if not can_sign_contract(GAME=GAME) or offer not in GAME.sponsor_offers:
        return
    GAME.sponsor_offers.remove(offer)
    # The progress is counted from the signature
    if offer["type"] in CUMULATIVE_GOALS:
        offer["baseline"] = get_goal_value(GAME=GAME, type_goal=offer["type"])
    offer["deadline"] = GAME.date + offer.pop("duration")
    GAME.contracts.append(offer)
    GAME.money += offer["advance"]


def update_podium_goals(GAME: Game) -> None:
    """
    Keep the goals about the podiums possible, whatever the date of the next competitions.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    # The offers can be signed after the competitions of the year
    for offer in GAME.sponsor_offers:
        if offer["type"] == "podiums":
            offer["duration"] = GAME.get_number_trimesters_for_seasons(
                number_seasons=offer.setdefault("number_seasons", 1))

    # In the old saves, the competitions took place at each trimester
    if "competition_season" in GAME.counters:
        return
    GAME.increase_counter("competition_season")
    for goal in GAME.objectives + GAME.contracts + GAME.sponsor_offers:
        if goal["type"] != "podiums" or goal["done"]:
            continue
        duration = goal.get("duration", GAME.get_number_trimesters_before_fight())
        if "deadline" in goal:
            goal["deadline"] = max(
                goal["deadline"],
                GAME.date + GAME.get_number_trimesters_for_seasons(number_seasons=1))
            duration = goal["deadline"] - GAME.date
        new_goal = generate_goal(
            GAME=GAME, type_goal="podiums", difficulty=1.5, duration=duration)
        goal["target"] = min(
            goal["target"], get_goal_progress(GAME=GAME, goal=goal) + new_goal["target"])


def update_contracts(GAME: Game) -> None:
    """
    Check the contracts at the beginning of the trimester, then renew the offers each year.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    check_goals(GAME=GAME)
    for contract in GAME.contracts.copy():
        if GAME.date >= contract["deadline"]:
            GAME.money -= contract["penalty"]
            GAME.add_to_report(
                "contract_failed",
                SPONSOR=SPONSORS_DICT[contract["sponsor"]]["name"],
                MONEY=contract["penalty"])
            GAME.contracts.remove(contract)

    # The offers of the first year are created when the room of the sponsors is extended
    if GAME.can_receive_sponsors() and GAME.trimester == 1:
        generate_sponsor_offers(GAME=GAME)


def get_time_left_text(GAME: Game, contract: dict) -> str:
    """
    Describe the number of trimesters left to fulfil a contract.
    """
    time_left = contract["deadline"] - GAME.date
    return TEXT.objectives["time_left_one" if time_left <= 1 else "time_left"].replace(
        "@", str(time_left))


def get_contracts_warnings(GAME: Game, final_money: int | None = None) -> list[str]:
    """
    List the contracts which have to be fulfilled before the next trimester.

    Parameters
    ----------
    GAME : Game
        Current game.
    final_money : int | None, optional (default is None)
        Money expected at the end of the trimester, None if it cannot be known.

    Returns
    -------
    list[str]
        Penalty of each contract, and debt that they would cause.
    """
    my_text = TEXT.planification
    list_contracts = [
        contract for contract in GAME.contracts
        if GAME.date + 1 >= contract["deadline"] and
        get_goal_progress(GAME=GAME, goal=contract) < contract["target"]]
    list_warnings = [
        my_text["warning_contract"].replace(
            "[SPONSOR]", SPONSORS_DICT[contract["sponsor"]]["name"]).replace(
            "[GOAL]", get_goal_progress_text(GAME=GAME, goal=contract)).replace(
            "[PENALTY]", TEXT.format_number(contract["penalty"]))
        for contract in list_contracts]
    if final_money is None:
        return list_warnings
    # A debt without the penalties is already announced
    final_money_penalties = final_money - sum(contract["penalty"] for contract in list_contracts)
    if final_money_penalties < 0 <= final_money:
        list_warnings.append(my_text["warning_penalty_debt"].replace(
            "@", TEXT.format_number(final_money_penalties)))
    return list_warnings


def begin_sponsors(GAME: Game) -> None:
    """
    Create the first offers, as soon as the room of the sponsors is extended.
    """
    if GAME.can_receive_sponsors() and "sponsors" not in GAME.counters:
        GAME.increase_counter("sponsors")
        generate_sponsor_offers(GAME=GAME)
        GAME.pending_guides.append("sponsors")
