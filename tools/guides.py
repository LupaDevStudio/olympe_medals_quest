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
# Explanations displayed the first time that the user opens a screen, once their tutorials have been
# unlocked by the story. Each step has a message and shows a part of the screen. The place is the
# name of the screen, or the popup used to choose an activity.
PLACE_ACTIVITY_POPUP = "activity_popup"
EXPLANATIONS = {
    "planning": {
        "place": "planification", "character": "hector", "steps": {
            "planning_months": "planning_card", "planning_budget": "budget"}},
    "skills": {
        "place": "schedule", "character": "hector", "steps": {
            "skills_flames": "flames", "skills_performance": "skills"}},
    "fatigue": {
        "place": "schedule", "character": "hector", "steps": {
            "fatigue_effects": "fatigue", "fatigue_rest": "fatigue"}},
    "event": {
        "place": "competition_event", "character": "hector", "steps": {
            "event_rounds": "tactic_card", "event_tactics": "tactics",
            "event_advice": "ranking"}},
    "research": {
        "place": "sports_menu", "character": "narcisse", "steps": {
            "research_duration": "sports_tree", "research_single": "sports_tree"}},
    "learn_sport": {
        "place": PLACE_ACTIVITY_POPUP, "character": "narcisse", "steps": {
            "learn_sport_category": "learn_sport", "learn_sport_level": "learn_sport"}},
    "recruit": {
        "place": "recruit", "character": "hector", "tutorials": ["recruit", "traits"], "steps": {
            "recruit_price": "recruit_price", "recruit_sport": "recruit_portrait",
            "recruit_trait": "recruit_information", "recruit_places": "recruit_card"}},
    "templates": {
        "place": "planification", "character": "simon", "steps": {
            "templates_button": "templates_button"}},
    "transfer": {
        "place": "sports_menu", "character": "narcisse", "steps": {
            "transfer_links": "sport_level_2"}},
    "transfer_steps": {
        "place": PLACE_ACTIVITY_POPUP, "character": "hector", "steps": {
            "transfer_category": "transfer_sport"}},
    "sports_complex": {
        "place": "sports_complex", "character": "ariane", "steps": {
            "sports_complex_room": "room_conference_room",
            "sports_complex_extension": "room_sports_complex"}},
    "reputation": {
        "place": "schedule", "character": "ariane", "steps": {
            "reputation_gain": "reputation", "reputation_effects": "reputation"}},
    "salary": {
        "place": "athlete", "character": "hector", "steps": {
            "salary_raise": "salary", "salary_age": "potential"}},
    "competitions": {
        "place": PLACE_ACTIVITY_POPUP, "character": "hector", "steps": {
            "competitions_category": "competition_category",
            "competitions_details": "competition_details",
            "competitions_unique": "competition_details"}},
    "illness": {
        "place": "schedule", "character": "diana", "steps": {
            "illness_risk": "fatigue", "illness_cure": "fatigue"}},
    "official_sports": {
        "place": "sports_menu", "character": "olympe", "steps": {
            "official_sports_links": "sport_level_3"}},
    "injury": {
        "place": "schedule", "character": "diana", "steps": {
            "injury_risk": "injury_risk", "injury_care": "injury_risk"}},
    "scouting": {
        "place": "competition_inscriptions", "character": "narcisse", "steps": {
            "scouting_button": "scouting"}}
}
# Only tutorial still displayed in a popup, at the end of the story
POPUP_TUTORIALS = ["endless"]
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


def get_pending_explanations(GAME: Game, place: str) -> list[str]:
    """
    Get the explanations which have to be displayed in a place of the game.

    Parameters
    ----------
    GAME : Game
        Current game.
    place : str
        Name of the screen, or popup used to choose an activity.

    Returns
    -------
    list[str]
        Ids of the explanations, in the order of the story.
    """
    return [
        explanation_id for explanation_id, explanation in EXPLANATIONS.items()
        if explanation["place"] == place and any(
            tutorial_id in GAME.pending_tutorials
            for tutorial_id in explanation.get("tutorials", [explanation_id]))]


def finish_explanation(GAME: Game, explanation_id: str) -> None:
    """
    Never display an explanation again during this game.
    """
    tutorials = EXPLANATIONS[explanation_id].get("tutorials", [explanation_id])
    GAME.pending_tutorials = [
        tutorial_id for tutorial_id in GAME.pending_tutorials if tutorial_id not in tutorials]


def get_current_guide(GAME: Game) -> str | None:
    """
    Find the guide to display, according to the state of the game. Each game has its own guides.

    Parameters
    ----------
    GAME : Game
        Current game.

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
        (guide_id for guide_id in candidates if guide_id not in GAME.finished_guides), None)
