"""
Module to build the plannings of several athletes at the same time.
"""

###############
### Imports ###
###############

### Python imports ###

from typing import Literal

### Local imports ###

from tools.constants import (
    TEXT
)
from tools.data_structures import (
    Activity,
    Athlete,
    CompetitionActivity,
    Game,
    JobActivity,
    LearnSportActivity,
    SportsActivity,
    StatsActivity,
    ACTIVITIES,
    MIN_FATIGUE_TIRED_PORTRAIT,
    NUMBER_ACTIVITIES_PER_TRIMESTER,
    SPORTS
)
from tools.olympe import (
    get_activity_name_or_description,
    get_list_full_activity_ids
)

#################
### Constants ###
#################

# Content of the plannings proposed to the user
TEMPLATES_DICT: dict[str, list[str]] = {
    "auto": [],
    "sport": ["sport", "sport", "sport"],
    "skills": ["skill", "skill", "skill"],
    "balanced": ["sport", "skill", "vacation"],
    "work": ["job", "job", "job"],
    "interview": ["interview", "interview", "vacation"],
    "rest": ["vacation", "vacation", "vacation"]
}
MAX_PLANNING_TEMPLATES = 3
# Fatigue from which the automatic planning is lighter
FATIGUE_BALANCED_PLANNING = 0.4
# Part of the money that the team can spend for the activities chosen automatically
RATIO_MONEY_ACTIVITIES = 0.25

#################
### Functions ###
#################


def get_main_sport(GAME: Game, athlete: Athlete) -> str | None:
    """
    Get the best sport of the athlete, among those accepted at the FIGHT if possible.
    """
    list_sports = [
        sport_id for sport_id in athlete.sports if sport_id in GAME.unlocked_sports]
    if list_sports == []:
        list_sports = list(athlete.sports)
    return max(
        list_sports, key=lambda sport_id: athlete.sports[sport_id]["points"], default=None)


def get_max_price_activity(GAME: Game) -> int:
    """
    Compute the price of the activities that all the team can afford.
    """
    number_activities = NUMBER_ACTIVITIES_PER_TRIMESTER * max(GAME.number_athletes, 1)
    return int(max(GAME.money, 0) * RATIO_MONEY_ACTIVITIES / number_activities)


def get_available_activities(GAME: Game, athlete: Athlete) -> list[Activity]:
    """
    Get all the activities unlocked that the athlete is able to perform.
    """
    return [
        ACTIVITIES[activity_id] for activity_id in get_list_full_activity_ids(
            list_activities=GAME.unlocked_activities,
            list_sports=list(athlete.sports),
            athlete=athlete)
        if not GAME.is_competition_taken(activity_id=activity_id, athlete=athlete)]


def choose_activity(GAME: Game, athlete: Athlete, type_activity: str, position: int = 0) -> str | None:
    """
    Choose the most efficient activity of a type for an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    athlete : Athlete
        Athlete who will perform the activity.
    type_activity : str
        "sport", "skill", "job", or the id of an activity.
    position : int, optional (default is 0)
        Position in the planning, used to train several skills one after the other.

    Returns
    -------
    str | None
        Id of the activity, None if nothing is suitable.
    """
    max_price = get_max_price_activity(GAME=GAME)
    list_activities = [
        activity for activity in get_available_activities(GAME=GAME, athlete=athlete)
        if activity.price <= max_price and not activity.all_trimester]
    main_sport = get_main_sport(GAME=GAME, athlete=athlete)

    if type_activity == "sport":
        gains = {
            activity.id: activity.get_gain_sports(
                athlete=athlete, activity_pos_in_planning=0)[main_sport]
            for activity in list_activities
            if isinstance(activity, SportsActivity) and activity.sport_id == main_sport}
    elif type_activity == "skill" and main_sport is not None:
        # Begin with the weakest skill needed by the sport
        list_stats = sorted(
            SPORTS[main_sport].stats, key=lambda stat: athlete.stats[stat]["points"])
        stat = list_stats[position % len(list_stats)]
        gains = {
            activity.id: activity.get_gain_stats(
                athlete=athlete, activity_pos_in_planning=0)[stat]
            for activity in list_activities
            if isinstance(activity, StatsActivity) and activity.first_stat == stat}
    elif type_activity == "job":
        gains = {
            activity.id: activity.get_gain(athlete=athlete, activity_pos_in_planning=0)
            for activity in list_activities if isinstance(activity, JobActivity)}
    else:
        gains = {
            activity.id: 1 for activity in list_activities if activity.id == type_activity}

    if gains == {} or max(gains.values()) <= 0:
        return None
    return max(gains, key=gains.get)


def get_automatic_template(athlete: Athlete) -> str:
    """
    Choose the most suitable template for an athlete according to its fatigue.
    """
    if athlete.fatigue >= MIN_FATIGUE_TIRED_PORTRAIT:
        return "rest"
    if athlete.fatigue >= FATIGUE_BALANCED_PLANNING:
        return "balanced"
    return "sport"


def get_planning_from_template(GAME: Game, athlete: Athlete, template: str | list[str]) -> list[str] | None:
    """
    Adapt a template to an athlete.

    Parameters
    ----------
    GAME : Game
        Current game.
    athlete : Athlete
        Athlete concerned.
    template : str | list[str]
        Id of a template, or generic activities saved by the user.

    Returns
    -------
    list[str] | None
        Planning, None if the athlete can not follow it.
    """
    if template == "auto":
        if athlete.is_hurt:
            return None
        template = get_automatic_template(athlete=athlete)
    if isinstance(template, str):
        planning = [
            choose_activity(
                GAME=GAME, athlete=athlete, type_activity=type_activity, position=position)
            for position, type_activity in enumerate(TEMPLATES_DICT[template])]
        # The best trainings can be too expensive or not unlocked yet
        planning = [
            activity_id or choose_activity(GAME=GAME, athlete=athlete, type_activity="sport")
            for activity_id in planning]
        return None if None in planning else planning

    main_sport = get_main_sport(GAME=GAME, athlete=athlete)
    planning = [
        generic_id if main_sport is None else generic_id.replace(
            "[SPORT]", main_sport).replace("[CATEGORY]", str(SPORTS[main_sport].category))
        for generic_id in template]
    available_ids = [
        activity.id for activity in get_available_activities(GAME=GAME, athlete=athlete)]
    return planning if all(activity_id in available_ids for activity_id in planning) else None


def apply_template(GAME: Game, list_athletes: list[Athlete], template: str | list[str]) -> int:
    """
    Give the same type of planning to several athletes.

    Parameters
    ----------
    GAME : Game
        Current game.
    list_athletes : list[Athlete]
        Athletes concerned.
    template : str | list[str]
        Id of a template, or generic activities saved by the user.

    Returns
    -------
    int
        Number of athletes whose planning has been replaced.
    """
    number_athletes = 0
    for athlete in list_athletes:
        planning = get_planning_from_template(
            GAME=GAME, athlete=athlete, template=template)
        if planning is not None:
            athlete.current_planning = planning
            number_athletes += 1
    return number_athletes


def get_athletes_from_group(GAME: Game, group: Literal["all", "fit", "tired"]) -> list[Athlete]:
    """
    Get the athletes concerned by a group of the planning popup, without the unavailable ones.
    """
    return [
        athlete for athlete in GAME.team
        if not athlete.is_hurt and (
            group == "all" or (athlete.mood == "tired") == (group == "tired"))]


def get_gain_from_planning(athlete: Athlete, planning: list[str]) -> int:
    """
    Compute the money won or spent with the activities of a planning, without the salary.
    """
    gain = 0
    for position, activity_id in enumerate(planning):
        activity = ACTIVITIES[activity_id]
        gain += activity.get_gain(
            athlete=athlete, activity_pos_in_planning=position) - activity.price
        if activity.all_trimester:
            break
    return gain


def get_template_text(template: list[str]) -> str:
    """
    Describe a planning saved by the user.
    """
    list_names = []
    for activity_id in template:
        if "[SPORT]" in activity_id:
            # "sports_[CATEGORY]_[SPORT]_training_2" or "competition_world_[SPORT]_[CATEGORY]"
            category, detail, *_, level = activity_id.split("_")
            text_id = f"sports_training_{level}" if category == "sports" \
                else f"competition_{detail}_1"
            name = TEXT.activities[text_id]["name"].replace(
                "[SPORT]", TEXT.plannings["main_sport"])
        else:
            name = get_activity_name_or_description(full_activity_id=activity_id)
        list_names.append(name)
    return ", ".join(list_names)


def convert_planning_to_template(planning: list[str]) -> list[str]:
    """
    Make a planning independent of the sport of the athlete.

    Parameters
    ----------
    planning : list[str]
        Ids of the activities.

    Returns
    -------
    list[str]
        Generic activities, the sport and its category being replaced by codes.
    """
    template = []
    for activity_id in planning:
        activity = ACTIVITIES[activity_id]
        if isinstance(activity, SportsActivity):
            activity_id = f"sports_[CATEGORY]_[SPORT]_training_{activity.level}"
        elif isinstance(activity, CompetitionActivity):
            activity_id = f"competition_{activity.type_competition}_[SPORT]_[CATEGORY]"
        template.append(activity_id)
    return template


def can_save_template(GAME: Game, planning: list[str]) -> bool:
    """
    Check that a planning can be useful for the other athletes and is not already saved.
    """
    return convert_planning_to_template(planning=planning) not in GAME.planning_templates and \
        not any(isinstance(ACTIVITIES[activity_id], LearnSportActivity) for activity_id in planning)


def save_template(GAME: Game, planning: list[str]) -> None:
    """
    Save a planning to reuse it later, the oldest one being forgotten if there are too many.
    """
    if can_save_template(GAME=GAME, planning=planning):
        GAME.planning_templates.append(convert_planning_to_template(planning=planning))
        GAME.planning_templates = GAME.planning_templates[-MAX_PLANNING_TEMPLATES:]
