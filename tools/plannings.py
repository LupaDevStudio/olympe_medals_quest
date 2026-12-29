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
    "sport": ["sport", "sport", "sport"],
    "skills": ["skill", "skill", "skill"],
    "balanced": ["sport", "skill", "vacation"],
    "work": ["job", "job", "job"],
    "interview": ["interview", "interview", "vacation"],
    "rest": ["vacation", "vacation", "vacation"]
}
# Template choosing the best treatment for the ill and injured athletes, and the ones they can follow
CARE_TEMPLATE = "care"
TEMPLATES_HURT = [CARE_TEMPLATE, "rest"]
# Order of the groups in the popup
GROUPS = ["fit", "tired", "hurt"]
# The other elements of the templates are the ids of activities
GENERIC_ACTIVITIES = ["sport", "skill", "job"]
MAX_PLANNING_TEMPLATES = 10
# Part of the money that the team can spend for the activities chosen automatically
RATIO_MONEY_ACTIVITIES = 0.25
# Part of the money that can be spent for the treatment of each athlete
RATIO_MONEY_CARE = 0.25

#################
### Functions ###
#################


def get_main_sport(GAME: Game, athlete: Athlete) -> str | None:
    """
    Get the best sport of the athlete, among those accepted at the FIGHT if possible.
    """
    return athlete.get_main_sport(list_sports=GAME.unlocked_sports) or None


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
        if GAME.is_activity_open(activity_id=activity_id, athlete=athlete)]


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


def get_unlocked_templates(GAME: Game) -> list[str]:
    """
    Get the ids of the templates whose activities have already been introduced.
    """
    return [
        template_id for template_id, list_types in TEMPLATES_DICT.items()
        if all(type_activity in GENERIC_ACTIVITIES or type_activity in GAME.unlocked_activities
               for type_activity in list_types)]


def get_group_templates(GAME: Game, group: Literal["fit", "tired", "hurt"]) -> list[str | list[str]]:
    """
    Get the templates that can be given to a group, beginning with the ones saved by the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    group : Literal["fit", "tired", "hurt"]
        Group of athletes.

    Returns
    -------
    list[str | list[str]]
        Generic activities saved by the user, and ids of the templates of the game.
    """
    if group != "hurt":
        return GAME.planning_templates + get_unlocked_templates(GAME=GAME)
    # The trainings saved by the user are impossible for these athletes
    list_athletes = get_athletes_from_group(GAME=GAME, group=group)
    custom_templates = [
        template for template in GAME.planning_templates
        if any(get_planning_from_template(GAME=GAME, athlete=athlete, template=template)
               for athlete in list_athletes)]
    return custom_templates + [
        template_id for template_id in TEMPLATES_HURT
        if (template_id in get_unlocked_templates(GAME=GAME) if template_id != CARE_TEMPLATE
            else any(ACTIVITIES[activity_id].healed_health_type is not None
                     for activity_id in GAME.unlocked_activities if activity_id in ACTIVITIES))]


def get_care_planning(GAME: Game, athlete: Athlete) -> list[str] | None:
    """
    Choose the best treatment that the team can afford, or some rest if nothing is useful.
    """
    time_absent = athlete.health["time_absent"]
    max_price = max(GAME.money, 0) * RATIO_MONEY_CARE
    treatments = [
        activity for activity in get_available_activities(GAME=GAME, athlete=athlete)
        if activity.healed_health_type is not None and activity.price <= max_price]

    # The athlete is already available next trimester without any treatment
    if time_absent <= 1 or treatments == []:
        return get_planning_from_template(GAME=GAME, athlete=athlete, template="rest")

    # The cheapest treatment is enough for the short absences
    choose = min if time_absent == 2 else max
    treatment = choose(treatments, key=lambda activity: activity.price)
    return [treatment.id] * NUMBER_ACTIVITIES_PER_TRIMESTER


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
    if template == CARE_TEMPLATE:
        return get_care_planning(GAME=GAME, athlete=athlete)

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


def get_groups(GAME: Game) -> dict[str, str]:
    """
    Get the name of the groups of athletes, without the ones not introduced yet.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    dict[str, str]
        Name of each group.
    """
    dict_groups = {group: TEXT.plannings["groups"][group] for group in GROUPS}
    if "injury" not in GAME.unlocked_modes:
        dict_groups["hurt"] = TEXT.plannings["groups"]["ill"]
        if "illness" not in GAME.unlocked_modes:
            del dict_groups["hurt"]
    return dict_groups


def get_athletes_from_group(GAME: Game, group: Literal["fit", "tired", "hurt"]) -> list[Athlete]:
    """
    Get the athletes concerned by a group of the planning popup.
    """
    mood = "normal" if group == "fit" else group
    return [athlete for athlete in GAME.team if athlete.mood == mood]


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


def are_templates_full(GAME: Game) -> bool:
    """
    Check whether the user has to delete a planning before saving another one.
    """
    return len(GAME.planning_templates) >= MAX_PLANNING_TEMPLATES


def save_template(GAME: Game, planning: list[str]) -> None:
    """
    Save a planning to reuse it later, if there is still some space.
    """
    if can_save_template(GAME=GAME, planning=planning) and not are_templates_full(GAME=GAME):
        GAME.planning_templates.append(convert_planning_to_template(planning=planning))


def delete_template(GAME: Game, template: list[str]) -> None:
    """
    Forget a planning saved by the user. The current plannings of the athletes do not change.
    """
    GAME.planning_templates.remove(template)
