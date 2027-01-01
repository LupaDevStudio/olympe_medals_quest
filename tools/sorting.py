"""
Module to sort and to filter the lists of athletes.
"""

###############
### Imports ###
###############

### Local imports ###

from tools.data_structures import (
    SPORTS,
    Athlete
)

#################
### Constants ###
#################

# Smallest list for which the sorts and the filters are useful
MIN_ATHLETES_TO_SORT = 4
# Orders beginning with the highest values, contrary to the other ones
DECREASING_ORDERS = ["level", "fatigue", "salary", "reputation"]

#################
### Functions ###
#################


def get_level(athlete: Athlete, sport_id: str = "") -> float:
    """
    Get the points of an athlete in a sport, or in the best one if it is not specified.
    """
    if sport_id != "":
        return athlete.sports.get(sport_id, {"points": 0})["points"]
    return max((sport["points"] for sport in athlete.sports.values()), default=0)


def sort_athletes(
        list_athletes: list[Athlete], order: str, list_sports: list[str],
        sport_id: str = "") -> list[Athlete]:
    """
    Sort athletes, the best ones coming first when they are equal.

    Parameters
    ----------
    list_athletes : list[Athlete]
        Athletes to sort.
    order : str
        "level", "sport", "fatigue", "salary", "reputation", "price", "cheap_salary", "age" or
        "departure".
    list_sports : list[str]
        Sports accepted at the FIGHT, to find the main sport of each athlete.
    sport_id : str, optional (default is "")
        Sport used to compare the levels, the best one of each athlete if it is not specified.

    Returns
    -------
    list[Athlete]
        New sorted list.
    """
    all_sports = list(SPORTS)

    def get_value(athlete: Athlete) -> float:
        if order == "level":
            return get_level(athlete=athlete, sport_id=sport_id)
        if order == "sport":
            # The athletes with the same badge are together
            main_sport = athlete.get_main_sport(list_sports=list_sports)
            return all_sports.index(main_sport) if main_sport != "" else len(all_sports)
        if order == "fatigue":
            return athlete.fatigue
        if order in ["salary", "cheap_salary"]:
            return athlete.salary
        if order == "reputation":
            return athlete.reputation
        if order == "price":
            return athlete.recruit_price
        if order == "age":
            return athlete.age
        if order == "departure":
            return athlete.time_for_recruit
        raise ValueError(f"Unknown order: {order}")

    sign = -1 if order in DECREASING_ORDERS else 1
    return sorted(list_athletes, key=lambda athlete: (
        sign * get_value(athlete), -get_level(athlete=athlete, sport_id=sport_id)))


def get_sports_of_athletes(list_athletes: list[Athlete]) -> list[str]:
    """
    Get the sports practised by at least one athlete, in the usual order of the sports.
    """
    return [
        sport_id for sport_id in SPORTS
        if any(sport_id in athlete.sports for athlete in list_athletes)]


def filter_athletes(list_athletes: list[Athlete], sport_id: str) -> list[Athlete]:
    """
    Keep the athletes who practise a sport, or all of them if it is empty.
    """
    return [
        athlete for athlete in list_athletes if sport_id == "" or sport_id in athlete.sports]
