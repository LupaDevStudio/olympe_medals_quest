"""
Module to handle the decisions that the user has to take between two events of the story.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd

### Local imports ###

from tools.basic_tools import (
    load_json_file
)
from tools.constants import (
    TEXT,
    USER_DATA
)
from tools.data_structures import (
    clamp,
    Athlete,
    Game,
    ILLNESS,
    MAX_RIVALS_MALUS,
    MIN_AGE_ATHLETE
)
from tools.olympe import (
    check_event_conditions,
    generate_athlete,
    update_achievements
)
from tools.path import (
    PATH_DILEMMAS
)

#################
### Constants ###
#################

DILEMMAS_DICT: dict[str, dict] = load_json_file(PATH_DILEMMAS)
YEAR_BEGIN_DILEMMAS = 5
# The probability increases with each trimester since the last dilemma
PROBABILITY_DILEMMA = 0.35
# Number of trimesters before the same dilemma can occur again
TIME_BETWEEN_SAME_DILEMMA = 16
# Effects displayed as percentages
# Effects displayed with a number of followers
REPUTATION_EFFECTS = ("reputation", "athlete_reputation")
PERCENTAGE_EFFECTS = [
    "fatigue", "athlete_fatigue", "experience_bonus", "rivals_malus", "research", "athlete_salary"]

#################
### Functions ###
#################


def get_possible_athletes(GAME: Game, dilemma_id: str) -> list[Athlete]:
    """
    Get the athletes who can be concerned by a dilemma, some texts being only written for a man.
    """
    gender = DILEMMAS_DICT[dilemma_id].get("athlete_gender")
    return [athlete for athlete in GAME.team if gender in (None, athlete.gender)]


def check_dilemma_conditions(GAME: Game, dilemma_id: str) -> bool:
    """
    Check if a dilemma can be proposed to the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    dilemma_id : str
        Id of the dilemma.

    Returns
    -------
    bool
        True if all the conditions are satisfied and it has not been seen recently.
    """
    last_date = GAME.dilemmas_dates.get(dilemma_id)
    if last_date is not None and GAME.date - last_date < TIME_BETWEEN_SAME_DILEMMA:
        return False
    if "athlete" in DILEMMAS_DICT[dilemma_id] and \
            get_possible_athletes(GAME=GAME, dilemma_id=dilemma_id) == []:
        return False
    return check_event_conditions(
        GAME=GAME, conditions=DILEMMAS_DICT[dilemma_id]["conditions"])


def get_probability_dilemma(GAME: Game) -> float:
    """
    Compute the probability that a dilemma occurs, to avoid both long silences and repetitions.
    """
    last_date = max(GAME.dilemmas_dates.values(), default=GAME.date - 2)
    return PROBABILITY_DILEMMA * max(GAME.date - last_date, 1)


def choose_dilemma(GAME: Game) -> None:
    """
    Choose randomly a dilemma, only when the story is quiet and without any competition.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    GAME.dilemma = {}
    if GAME.year < YEAR_BEGIN_DILEMMAS or GAME.notifications_list != [] or \
            GAME.is_protected_trimester() or rd.random() > get_probability_dilemma(GAME=GAME):
        return
    possible_dilemmas = [
        dilemma_id for dilemma_id in DILEMMAS_DICT
        if check_dilemma_conditions(GAME=GAME, dilemma_id=dilemma_id)]
    if possible_dilemmas == []:
        return
    # Prefer those that the user has never seen during the game
    new_dilemmas = [
        dilemma_id for dilemma_id in possible_dilemmas if dilemma_id not in GAME.dilemmas_dates]
    begin_dilemma(GAME=GAME, dilemma_id=rd.choice(new_dilemmas or possible_dilemmas))


def begin_dilemma(GAME: Game, dilemma_id: str) -> None:
    """
    Launch a dilemma and choose the athlete concerned.
    """
    athlete_id = ""
    mode_athlete = DILEMMAS_DICT[dilemma_id].get("athlete")
    list_athletes = get_possible_athletes(GAME=GAME, dilemma_id=dilemma_id)
    if mode_athlete == "best":
        athlete_id = max(list_athletes, key=lambda athlete: athlete.global_score).id
    elif mode_athlete == "random":
        athlete_id = rd.choice(list_athletes).id
    GAME.dilemma = {"id": dilemma_id, "athlete_id": athlete_id}


def is_last_place_reserved(GAME: Game) -> bool:
    """
    Check whether the last place of the team may be taken by a decision still waiting.
    """
    if GAME.dilemma == {}:
        return False
    conditions = DILEMMAS_DICT[GAME.dilemma["id"]]["conditions"]
    return conditions.get("place_in_team", False) and \
        GAME.number_athletes + 1 >= GAME.max_athletes


def get_dilemma_athlete(GAME: Game) -> Athlete | None:
    return GAME.get_athlete_from_id(athlete_id=GAME.dilemma["athlete_id"])


def get_dilemma_dialog(dilemma_id: str, choice_index: int | None = None, is_success: bool = True) -> str:
    """
    Get the id of the dialog introducing a dilemma or following a choice.

    Parameters
    ----------
    dilemma_id : str
        Id of the dilemma.
    choice_index : int | None, optional (default is None)
        Position of the choice, None for the introduction.
    is_success : bool, optional (default is True)
        Whether the choice was a success.

    Returns
    -------
    str
        Id of the dialog.
    """
    dialog_code = f"dilemma_{dilemma_id}"
    if choice_index is not None:
        dialog_code += f"_{choice_index + 1}"
    return dialog_code if is_success else dialog_code + "_failure"


def get_dilemma_athlete_name(GAME: Game) -> str:
    athlete = get_dilemma_athlete(GAME=GAME)
    return "" if athlete is None else athlete.full_name


def get_choice_label(GAME: Game, choice_index: int) -> str:
    label: str = TEXT.dilemmas[GAME.dilemma["id"]]["choices"][choice_index]
    return label.replace("[NAME]", get_dilemma_athlete_name(GAME=GAME))


def get_amount(GAME: Game, effect_id: str, value: float) -> float:
    """
    Adapt an effect to the size of the team, since the amounts of money increase with it.
    """
    if effect_id == "money":
        return int(value * GAME.sports_complex.current_level)
    return value


def get_effects_text(GAME: Game, effects: dict) -> str:
    """
    Describe the consequences of a choice.

    Parameters
    ----------
    GAME : Game
        Current game.
    effects : dict
        Effects of the choice.

    Returns
    -------
    str
        Text to display.
    """
    list_effects = []
    for effect_id, value in effects.items():
        text: str = TEXT.dilemmas["effects"][effect_id]
        value = get_amount(GAME=GAME, effect_id=effect_id, value=value)
        if effect_id in PERCENTAGE_EFFECTS:
            value = round(100 * value)
        sign = "+" if value > 0 else "-"
        if effect_id == "rivals_malus":
            sign = "-"
        number = TEXT.format_followers(abs(value)) if effect_id in REPUTATION_EFFECTS else \
            TEXT.format_number(abs(value))
        # The sign is always before the currency
        list_effects.append(text.replace("$@", sign + "$" + number).replace("@", sign + number))
    if list_effects == []:
        list_effects = [TEXT.dilemmas["effects"]["nothing"]]
    return ", ".join(list_effects)


def capitalize_text(text: str) -> str:
    return text[:1].upper() + text[1:]


def get_choice_price(GAME: Game, choice: dict) -> int:
    """
    Get the price of a choice, which is 0 if it is free or if the loss of money is uncertain.
    """
    if "probability" in choice:
        return 0
    return max(-get_amount(
        GAME=GAME, effect_id="money", value=choice["effects"].get("money", 0)), 0)


def can_afford_choice(GAME: Game, choice: dict) -> bool:
    price = get_choice_price(GAME=GAME, choice=choice)
    return price == 0 or price <= GAME.money


def get_choice_help(GAME: Game, choice: dict) -> str:
    """
    Get the price of a choice. The other consequences are only revealed after the decision.

    Parameters
    ----------
    GAME : Game
        Current game.
    choice : dict
        Choice of a dilemma.

    Returns
    -------
    str
        Text to display, empty if the choice is free.
    """
    price = get_choice_price(GAME=GAME, choice=choice)
    if price == 0:
        return ""
    text_id = "price" if can_afford_choice(GAME=GAME, choice=choice) else "price_too_high"
    return TEXT.dilemmas[text_id].replace("@", TEXT.format_number(price))


def add_talented_recruit(GAME: Game, bonus: float) -> None:
    """
    Add to the team a prodigy, much better than the other recruits.

    Parameters
    ----------
    GAME : Game
        Current game.
    bonus : float
        Difference with the average level of the best athletes, which is the highest level of the
        other recruits.
    """
    athlete = generate_athlete(
        GAME=GAME,
        max_level=GAME.compute_average_level() + bonus,
        main_sport=rd.choice(GAME.unlocked_sports),
        recruit_price=0,
        # The dialogs talk about a young woman
        gender="female",
        is_prodigy=True,
        age=rd.randint(MIN_AGE_ATHLETE, 21))
    GAME.team.append(athlete)
    GAME.update_athletes_bonus()


def apply_dilemma_effects(GAME: Game, effects: dict, athlete: Athlete | None) -> None:
    """
    Apply the consequences of a choice on the game.

    Parameters
    ----------
    GAME : Game
        Current game.
    effects : dict
        Effects of the choice.
    athlete : Athlete | None
        Athlete concerned by the dilemma.
    """
    for effect_id, value in effects.items():
        value = get_amount(GAME=GAME, effect_id=effect_id, value=value)
        if effect_id == "money":
            GAME.money += value
        elif effect_id == "fatigue":
            for member in GAME.team:
                member.fatigue = clamp(member.fatigue + value)
        elif effect_id == "reputation":
            for member in GAME.team:
                member.add_reputation(value)
        elif effect_id == "experience_bonus":
            GAME.experience_bonus += value
            GAME.update_athletes_bonus()
        elif effect_id == "rivals_malus":
            GAME.rivals_malus = min(GAME.rivals_malus + value, MAX_RIVALS_MALUS)
        elif effect_id == "cheating":
            GAME.has_cheated = True
        elif effect_id == "research":
            GAME.progress_in_research(progress=value)
        elif effect_id == "talent":
            add_talented_recruit(GAME=GAME, bonus=value)
        elif effect_id == "ill_athlete":
            healthy_athletes = [member for member in GAME.team if not member.is_hurt]
            if healthy_athletes != []:
                GAME.hurt_athlete(
                    athlete=rd.choice(healthy_athletes), health_type=ILLNESS, time_absent=value)
        elif athlete is None or athlete not in GAME.team:
            continue
        elif effect_id == "athlete_fatigue":
            athlete.fatigue = clamp(athlete.fatigue + value)
        elif effect_id == "athlete_reputation":
            athlete.add_reputation(value)
        elif effect_id == "athlete_salary":
            athlete.set_salary(salary=int(athlete.salary * (1 + value)))
        elif effect_id == "athlete_leaves":
            GAME.remove_from_team(athlete=athlete, new_team=GAME.fired_team)
        else:
            raise ValueError(f"Unknown effect of dilemma: {effect_id}")


def solve_dilemma(GAME: Game, choice_index: int) -> tuple[str, str]:
    """
    Apply the choice of the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    choice_index : int
        Position of the choice.

    Returns
    -------
    tuple[str, str]
        Id of the dialog telling what happened, and text describing the effects.
    """
    dilemma_id = GAME.dilemma["id"]
    choice = DILEMMAS_DICT[dilemma_id]["choices"][choice_index]
    is_success = rd.random() < choice.get("probability", 1)
    effects = choice["effects"] if is_success else choice["failure"]

    # The effects are described before being applied, since they can change the team
    effects_text = capitalize_text(get_effects_text(GAME=GAME, effects=effects))
    apply_dilemma_effects(
        GAME=GAME, effects=effects, athlete=get_dilemma_athlete(GAME=GAME))

    # The dialogs already seen can be skipped during the next games
    dialog_code = get_dilemma_dialog(
        dilemma_id=dilemma_id, choice_index=choice_index, is_success=is_success)
    for code in [get_dilemma_dialog(dilemma_id=dilemma_id), dialog_code]:
        if code not in USER_DATA.seen_dialogs:
            USER_DATA.seen_dialogs.append(code)

    GAME.dilemmas_dates[dilemma_id] = GAME.date
    GAME.dilemma = {}
    update_achievements(GAME=GAME)
    USER_DATA.save_changes()
    return dialog_code, effects_text
