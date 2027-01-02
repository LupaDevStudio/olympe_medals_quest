"""
Module to describe the rivals of the competitions organised every trimester.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd
import uuid
from statistics import NormalDist

### Local imports ###

from tools.constants import (
    TEXT
)
from tools.data_structures import (
    ACTIVITIES,
    COUNTRIES_STRENGTH,
    COUNTRY_ENEMY,
    NUMBER_RIVALS,
    RANDOM_PERFORMANCE_DEVIATION,
    RATIO_FAVOURITE,
    REPUTATION_COMPETITION,
    REPUTATION_LOST_DEFEAT,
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
PROBABILITY_ENEMY = 0.4
# Number of performances considered to compute the chances
NUMBER_QUANTILES = 41
# Only for the portraits
AGE_RIVALS = 25
# Points given for a performance of 1
MAX_POINTS = 1000
# Number of athletes displayed during the animation of the results
NUMBER_DISPLAYED = 6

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
    if "reputation" in GAME.unlocked_modes:
        list_lines.append(my_text["reputation"].replace(
            "@", TEXT.format_followers(REPUTATION_COMPETITION[activity.category_sport])).replace(
            "€", TEXT.format_followers(REPUTATION_LOST_DEFEAT)))
    return "\n".join(list_lines)


def create_rival(country: str, name: tuple[str, str] | None = None) -> Athlete:
    """
    Create a rival of a competition, only to display the name and the portrait.

    Parameters
    ----------
    country : str
        Id of the country.
    name : tuple[str, str] | None, optional (default is None)
        First name and name, chosen randomly if not specified.

    Returns
    -------
    Athlete
        Rival, who always has the same portrait with the same name.
    """
    if name is None:
        gender = rd.choice(["male", "female"])
        name = (rd.choice(first_names_dict[country][gender]), rd.choice(names_dict[country]))
    else:
        gender = "female" if name[0] in first_names_dict[country]["female"] else "male"
    return Athlete(dict_to_load={
        "id": uuid.uuid5(uuid.NAMESPACE_DNS, " ".join(name)).hex,
        "first_name": name[0],
        "name": name[1],
        "gender": gender,
        "nationality": country,
        "age": AGE_RIVALS
    })


def get_competition_ranking(GAME: Game, result: dict) -> list[tuple[Athlete, int]] | None:
    """
    Get the ranking of a competition of the last trimester.

    Parameters
    ----------
    GAME : Game
        Current game.
    result : dict
        One of the "competition_results" of the game.

    Returns
    -------
    list[tuple[Athlete, int]] | None
        Athletes with their points, from the first to the last one. None if the athlete of the
        user has left the team since the competition.
    """
    our_athlete = next(
        (athlete for athlete in GAME.team if athlete.id == result["athlete_id"]), None)
    if our_athlete is None:
        return None

    # Only one athlete from each country, except in the national competitions
    activity: CompetitionActivity = ACTIVITIES[result["activity_id"]]
    favourite = GAME.get_competition(activity_id=activity.id).get("favourite")
    number_rivals = len(result["rivals"])
    if activity.type_competition == "national":
        countries = [COUNTRY_NAME] * number_rivals
    else:
        countries = rd.sample(
            [country for country in COUNTRIES_STRENGTH
             if favourite is None or country != favourite["country"]], k=number_rivals)
    rivals = [create_rival(country=country) for country in countries]
    if favourite is not None:
        first_name = max((
            first_name for list_names in first_names_dict[favourite["country"]].values()
            for first_name in list_names if favourite["name"].startswith(first_name + " ")),
            key=len)
        rivals[-1] = create_rival(
            country=favourite["country"],
            name=(first_name, favourite["name"][len(first_name) + 1:]))

    # Our athlete is before the rivals with the same performance
    competitors = [(our_athlete, result["performance"])] + list(zip(rivals, result["rivals"]))
    competitors.sort(key=lambda competitor: competitor[1], reverse=True)

    # The rounding must not create a tie
    ranking = []
    for athlete, performance in competitors:
        points = round(MAX_POINTS * performance)
        if ranking != []:
            points = min(points, ranking[-1][1] - 1)
        ranking.append((athlete, max(points, 0)))
    return ranking


def get_displayed_ranking(ranking: list[tuple[Athlete, int]], athlete_id: str) -> list[dict]:
    """
    Keep the best athletes and the one of the user, in a random order to keep the suspense.

    Parameters
    ----------
    ranking : list[tuple[Athlete, int]]
        Athletes with their points, from the first to the last one.
    athlete_id : str
        Id of the athlete of the user.

    Returns
    -------
    list[dict]
        "athlete", "points" and "position" of the athletes to display.
    """
    list_competitors = [
        {"athlete": athlete, "points": points, "position": position}
        for position, (athlete, points) in enumerate(ranking, start=1)]
    is_ours = [competitor["athlete"].id == athlete_id for competitor in list_competitors]
    rivals = [
        competitor for competitor, ours in zip(list_competitors, is_ours) if not ours]
    displayed = rivals[:NUMBER_DISPLAYED - 1] + [list_competitors[is_ours.index(True)]]
    rd.shuffle(displayed)
    return displayed
