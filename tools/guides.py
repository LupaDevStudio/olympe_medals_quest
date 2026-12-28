"""
Module to guide the user during the first uses of each feature.

A guide only depends on the state of the game, so that it can be resumed after having closed the
application. The display is managed by `lupa_libraries/guide`.
"""

###############
### Imports ###
###############

### Local imports ###

from tools.data_structures import (
    ACTIVITIES,
    SPORTS,
    Athlete,
    Game
)
from tools.navigation import must_choose_sport

#################
### Constants ###
#################

# Plannings asked at the beginning of the story: dialog and date, category of the activity to
# choose (nothing to change if it is None) and position in the planning. The activity must be
# chosen for the three months if the position is None.
PLANNING_GUIDES = {
    "training": {"dialog": "hector_sports_activities", "date": (3, 1), "category": None},
    "skills": {
        "dialog": "hector_skills_activities", "date": (3, 2), "category": "stats",
        "position": None},
    "job": {
        "dialog": "hector_jobs_activities", "date": (3, 3), "category": "job", "position": 0},
    "vacation": {
        "dialog": "hector_fatigue", "date": (4, 1), "category": "break", "position": None}
}
# Dialog of the first character who wants to talk to the user
FIRST_MEETING = "olympe_first_donation"
# Menus to discover, once the dialog introducing them has been seen
MENU_GUIDES = {
    "recruit": {"dialog": "hector_recruit", "date": (5, 1), "menu": "team", "tab": "recruit"},
    "objectives": {"dialog": "olympe_missions", "date": (5, 2), "menu": "objectives"},
    "templates": {"dialog": "simon_planning_board", "date": (5, 2)},
    "sports_complex": {
        "dialog": "ariane_interviews", "date": (5, 3), "menu": "sports_complex"}
}
# Tutorials whose popup is useless, since the guide with the same id follows the dialog
TUTORIALS_WITH_GUIDE = ("templates", "sports_complex")
# Guides finished when the state of the game changes, and not when a screen is displayed
STATE_GUIDES = ["talk", *PLANNING_GUIDES, "inscription", "sport"]

#################
### Functions ###
#################


def get_guided_athlete(GAME: Game) -> Athlete | None:
    """
    Get the athlete whose planning is explained, if the athlete is able to follow it.
    """
    if len(GAME.team) != 1 or GAME.team[0].is_hurt:
        return None
    return GAME.team[0]


def get_guided_activity(guide_id: str, athlete: Athlete) -> str | None:
    """
    Get the exact activity asked by a guide, None if the whole category is allowed.
    """
    if guide_id != "skills":
        return None
    # The dialog advises the first skill of the sport
    sport_id = next(iter(athlete.sports))
    return f"stats_{SPORTS[sport_id].stats[0]}_1"


def is_planning_ready(guide_id: str, athlete: Athlete) -> bool:
    """
    Check whether the planning of an athlete follows the instructions of a guide.
    """
    category = PLANNING_GUIDES[guide_id]["category"]
    if category is None:
        return True
    guided_activity = get_guided_activity(guide_id=guide_id, athlete=athlete)
    list_matches = [
        ACTIVITIES[activity_id].category == category and guided_activity in (None, activity_id)
        for activity_id in athlete.current_planning]
    return all(list_matches) if PLANNING_GUIDES[guide_id]["position"] is None else \
        any(list_matches)


def is_tutorial_replaced(GAME: Game, tutorial_id: str, finished_guides: list[str]) -> bool:
    """
    Check whether the popup of a tutorial is replaced by a guide.

    Parameters
    ----------
    GAME : Game
        Current game.
    tutorial_id : str
        Id of the tutorial.
    finished_guides : list[str]
        Ids of the guides that the user has already followed.

    Returns
    -------
    bool
        False if the guide will never be displayed, since its dialog has been seen too late.
    """
    return tutorial_id in TUTORIALS_WITH_GUIDE and (
        tutorial_id in finished_guides or
        MENU_GUIDES[tutorial_id]["date"] == (GAME.year, GAME.trimester))


def get_current_guide(GAME: Game, finished_guides: list[str]) -> str | None:
    """
    Find the guide to display, according to the state of the game.

    Parameters
    ----------
    GAME : Game
        Current game.
    finished_guides : list[str]
        Ids of the guides that the user has already followed, even during another game.

    Returns
    -------
    str | None
        Id of the guide, None if the user is free.
    """
    date = (GAME.year, GAME.trimester)
    candidates = []

    # Only the first character to meet: the user knows what to do for the next ones
    if FIRST_MEETING in GAME.notifications_list:
        candidates.append("talk")

    # The characters and the decisions come before the planning
    is_free = GAME.notifications_list == [] and GAME.dilemma == {}
    is_fight = GAME.get_main_action() != "plan"
    if is_free:
        for guide_id, guide in PLANNING_GUIDES.items():
            if date == guide["date"] and guide["dialog"] in GAME.seen_dialogs and \
                    get_guided_athlete(GAME=GAME) is not None:
                candidates.append(guide_id)
        if is_fight and GAME.current_edition == 1 and GAME.fight_state == {} and \
                GAME.fight_results == {}:
            candidates.append("inscription")
        if must_choose_sport(GAME=GAME):
            candidates.append("sport")

    # A new menu is shown just after its dialog, even if someone else is waiting
    for guide_id, guide in MENU_GUIDES.items():
        if date == guide["date"] and guide["dialog"] in GAME.seen_dialogs and not is_fight and (
                is_free or "menu" in guide):
            candidates.append(guide_id)
    if not is_fight:
        candidates += GAME.pending_guides

    return next(
        (guide_id for guide_id in candidates if guide_id not in finished_guides), None)
