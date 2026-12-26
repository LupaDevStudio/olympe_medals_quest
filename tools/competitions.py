"""
Module to describe the rivals of the competitions organised every trimester.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd
from statistics import NormalDist

### Local imports ###

from tools.constants import (
    TEXT
)
from tools.data_structures import (
    ACTIVITIES,
    COUNTRIES_STRENGTH,
    NUMBER_RIVALS,
    RANDOM_PERFORMANCE_DEVIATION,
    RATIO_FAVOURITE,
    MAX_LEVEL_RIVALS_COMPETITION,
    Athlete,
    CompetitionActivity,
    Game
)
from tools.olympe import (
    COUNTRY_NAME,
    first_names_dict,
    names_dict
)

#################
### Constants ###
#################

# Number of trimesters during which the same athlete is the favourite
CAREER_FAVOURITE = (12, 24)
# Many favourites come from the main enemies of Elysia
COUNTRY_ENEMY = "hesperia"
PROBABILITY_ENEMY = 0.4
# Number of performances considered to compute the chances
NUMBER_QUANTILES = 41

#################
### Functions ###
#################


def get_favourite(GAME: Game, activity: CompetitionActivity) -> dict:
    """
    Get the best rival of a competition, who comes back during several years.

    Parameters
    ----------
    GAME : Game
        Current game.
    activity : CompetitionActivity
        Competition concerned.

    Returns
    -------
    dict
        "name" and "country" of the favourite, and "end_date" of the career.
    """
    competition = GAME.get_competition(activity_id=activity.id)
    favourite = competition.get("favourite")
    if favourite is None or favourite["end_date"] <= GAME.date:
        if activity.type_competition == "national":
            country = COUNTRY_NAME
        elif rd.random() < PROBABILITY_ENEMY:
            country = COUNTRY_ENEMY
        else:
            country = rd.choice(list(COUNTRIES_STRENGTH))
        gender = rd.choice(["male", "female"])
        favourite = {
            "name": rd.choice(first_names_dict[country][gender]) + " " +
            rd.choice(names_dict[country]),
            "country": country,
            "end_date": GAME.date + rd.randint(*CAREER_FAVOURITE)
        }
        competition["favourite"] = favourite
    return favourite


def get_probability_to_beat(performance: float, min_level: float, max_level: float) -> float:
    """
    Compute the probability to beat a rival whose level is uniformly chosen.
    """
    if performance >= min(max_level, MAX_LEVEL_RIVALS_COMPETITION):
        return 1
    return max(performance - min_level, 0) / (max_level - min_level)


def estimate_competition(GAME: Game, activity: CompetitionActivity, athlete: Athlete) -> tuple[float, float]:
    """
    Compute the chances of an athlete in a competition.

    Parameters
    ----------
    GAME : Game
        Current game.
    activity : CompetitionActivity
        Competition concerned.
    athlete : Athlete
        Athlete of the user.

    Returns
    -------
    tuple[float, float]
        Probabilities to be on the podium and to win.
    """
    min_level, max_level = activity.get_rivals_levels(game=GAME)
    average = athlete.compute_performance(sport_id=activity.sport_id, with_random=False)
    deviation = RANDOM_PERFORMANCE_DEVIATION * athlete.get_trait_factor("deviation")

    podium, victory = 0, 0
    for index in range(NUMBER_QUANTILES):
        performance = average * NormalDist(1, deviation).inv_cdf(
            (index + 0.5) / NUMBER_QUANTILES)
        beat_rival = get_probability_to_beat(performance, min_level, max_level)
        beat_favourite = get_probability_to_beat(
            performance, max_level, max_level * RATIO_FAVOURITE)

        # Probabilities to have 0, 1 or 2 of the other rivals ahead
        number_others = NUMBER_RIVALS - 1
        ahead = [
            beat_rival ** number_others,
            number_others * (1 - beat_rival) * beat_rival ** (number_others - 1),
            number_others * (number_others - 1) / 2 *
            (1 - beat_rival) ** 2 * beat_rival ** (number_others - 2)]
        victory += beat_favourite * ahead[0]
        podium += ahead[0] + ahead[1] + beat_favourite * ahead[2]
    return podium / NUMBER_QUANTILES, victory / NUMBER_QUANTILES


def get_competition_text(GAME: Game, activity_id: str, athlete: Athlete) -> str:
    """
    Describe the rivals of a competition and the chances of an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    activity_id : str
        Id of the competition.
    athlete : Athlete
        Athlete of the user.

    Returns
    -------
    str
        Text to display before the registration.
    """
    activity: CompetitionActivity = ACTIVITIES[activity_id]
    favourite = get_favourite(GAME=GAME, activity=activity)
    podium, victory = estimate_competition(GAME=GAME, activity=activity, athlete=athlete)
    my_text = TEXT.competitions
    list_lines = [
        my_text["chances"].replace("[PODIUM]", str(round(100 * podium))).replace(
            "[VICTORY]", str(round(100 * victory))),
        my_text["favourite"].replace("[NAME]", favourite["name"]).replace(
            "[COUNTRY]", TEXT.countries[favourite["country"]])]
    title_factor = GAME.get_title_factor(activity_id=activity_id)
    if title_factor > 1:
        list_lines.append(my_text["title"].replace("@", str(round(100 * (title_factor - 1)))))
    return "\n".join(list_lines)
