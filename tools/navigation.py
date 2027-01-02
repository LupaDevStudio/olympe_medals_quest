"""
Module to know which menus are available, and what the user should do in each of them.
"""

###############
### Imports ###
###############

### Local imports ###

from tools.constants import (
    CHARACTERS_DICT,
    DIALOGS_DICT,
    SHARED_DATA,
    TEXT,
    UNKNOWN_VALUE
)
from tools.data_structures import (
    ACTIVITIES,
    MIN_FATIGUE_TIRED_PORTRAIT,
    ROOMS_EVOLUTION_DICT,
    SPORTS_COMPLEX_EVOLUTION_DICT,
    Game
)
from tools.dilemmas import (
    DILEMMAS_DICT
)
from tools.goals import (
    are_sponsors_unlocked,
    can_sign_contract,
    get_pending_rewards
)

#################
### Constants ###
#################

# Icon of each item of the navigation bar
NAVIGATION_ICONS = {
    "game": "home",
    "team": "team",
    "sports_complex": "sports_complex",
    "sports_menu": "sports_menu",
    "objectives": "objectives"
}

# Shortcuts displayed at the same time on the main screen
MAX_NUMBER_TASKS = 4

#################
### Functions ###
#################


def is_menu_unlocked(GAME: Game, screen_name: str) -> bool:
    if SHARED_DATA.god_mode or screen_name == "game":
        return True
    if screen_name == "objectives":
        return GAME.objectives != [] or are_sponsors_unlocked(GAME=GAME)
    if screen_name == "sponsors":
        return are_sponsors_unlocked(GAME=GAME)
    return screen_name in GAME.unlocked_menus


def get_number_offers(GAME: Game) -> int:
    return len(GAME.sponsor_offers) if can_sign_contract(GAME=GAME) else 0


def get_number_goals_reached(GAME: Game, from_sponsors: bool | None = None) -> int:
    """
    Get the number of goals whose reward is waiting, without the bonus for all the missions.
    """
    return sum(
        reward["goal"] is not None
        for reward in get_pending_rewards(GAME=GAME, from_sponsors=from_sponsors))


def get_tab_badges(GAME: Game) -> dict[str, int]:
    """
    Get the number of things to see in the tabs which have some.
    """
    return {
        "objectives": get_number_goals_reached(GAME=GAME, from_sponsors=False),
        "sponsors": get_number_goals_reached(GAME=GAME, from_sponsors=True) +
        get_number_offers(GAME=GAME)
    }


def get_number_affordable_rooms(GAME: Game) -> int:
    """
    Get the number of rooms that can be bought without endangering the salaries.
    """
    budget = GAME.money - GAME.total_salaries
    list_prices = [
        ROOMS_EVOLUTION_DICT[room_id][str(room.current_level)]["price"]
        for room_id, room in GAME.available_rooms.items()]

    next_level = str(GAME.sports_complex.current_level + 1)
    if next_level in SPORTS_COMPLEX_EVOLUTION_DICT and \
            GAME.is_room_introduced(room_id="sports_complex"):
        list_prices.append(SPORTS_COMPLEX_EVOLUTION_DICT[next_level]["price"])

    return sum(price <= budget for price in list_prices)


def needs_research(GAME: Game) -> bool:
    """
    Check that a sport could be negotiated but that the user has not chosen any.
    """
    return "unlock_sports" in GAME.unlocked_modes and \
        GAME.get_current_unlocking_sport() is None and \
        any(sport_id not in GAME.unlocked_sports
            for sport_id in GAME.get_all_sports_from_current_category_or_less())


def must_choose_sport(GAME: Game) -> bool:
    """
    Check that the user has to choose the first sport to negotiate before the next trimester.

    The first recruits are looking for a second sport, so the story needs this choice.
    """
    return needs_research(GAME=GAME) and len(GAME.unlocked_sports) == 1


def must_recruit(GAME: Game) -> bool:
    """
    Check that the team is empty and that the user has to recruit before the next trimester.

    The game is not blocked if all the athletes available are too expensive, since Olympe helps the
    team again during the next trimester.
    """
    return GAME.team == [] and GAME.fight_state == {} and \
        "recruit" in GAME.unlocked_menus and \
        any(GAME.can_recruit_athlete(athlete=athlete) for athlete in GAME.recrutable_athletes)


def is_dialog_waiting_at_fight(GAME: Game) -> bool:
    """
    Check whether one of the next dialogs begins at the FIGHT, where the team still is.
    """
    return any(
        DIALOGS_DICT[TEXT.language][dialog_id][0].get("background", "").startswith("fight_")
        for dialog_id in GAME.notifications_list if dialog_id in DIALOGS_DICT[TEXT.language])


def get_waiting_character(GAME: Game) -> str | None:
    """
    Get the character to listen to before planning anything.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    str | None
        Id of the first character with a dialog or a dilemma, None if nobody is waiting.
    """
    if GAME.notifications_list != []:
        return GAME.notifications_list[0].split("_")[0]
    if GAME.dilemma != {}:
        return DILEMMAS_DICT[GAME.dilemma["id"]]["character"]
    return None


def get_navigation_menus(GAME: Game) -> dict[str, int]:
    """
    Get the items of the navigation bar, with their number of things to see.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    dict[str, int]
        Number to display on each item.
    """
    badges = {
        "game": len(GAME.notifications_list) + (GAME.dilemma != {}),
        "team": 0,
        "sports_complex": 0,
        "sports_menu": int(needs_research(GAME=GAME)),
        "objectives": sum(get_tab_badges(GAME=GAME).values())
    }
    return {
        screen_name: number for screen_name, number in badges.items()
        if is_menu_unlocked(GAME=GAME, screen_name=screen_name)}


def get_character_name(character_id: str) -> str:
    return CHARACTERS_DICT[TEXT.language][character_id]["name"]


def is_character_known(GAME: Game, character_id: str) -> bool:
    """
    Check that the user has already met a character, to avoid revealing who is arriving.

    Parameters
    ----------
    GAME : Game
        Current game.
    character_id : str
        Id of the character.

    Returns
    -------
    bool
        Whether the character has been introduced, or has already led a dialog.
    """
    return character_id in GAME.unlocked_characters or any(
        dialog_id.split("_")[0] == character_id for dialog_id in GAME.seen_dialogs)


def get_waiting_character_name(GAME: Game) -> str:
    """
    Get the name of the character who is waiting, hidden before the first meeting.
    """
    character_id = get_waiting_character(GAME=GAME)
    if not is_character_known(GAME=GAME, character_id=character_id):
        return UNKNOWN_VALUE
    return get_character_name(character_id=character_id)


def get_tasks(GAME: Game) -> list[dict]:
    """
    List what deserves the attention of the user before the next trimester.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    list[dict]
        Id of each task with the number to display, the menu to open and if it is urgent.
    """
    tasks = []

    def add_task(task_id: str, screen_name: str, number: int | str = 0, is_urgent: bool = False):
        # Some menus are unlocked later in the story
        if screen_name == "planification" or is_menu_unlocked(GAME=GAME, screen_name=screen_name):
            tasks.append({
                "id": task_id,
                "number": number,
                "screen_name": screen_name,
                "is_urgent": is_urgent})

    if GAME.dilemma != {}:
        character_id = DILEMMAS_DICT[GAME.dilemma["id"]]["character"]
        tasks.append({
            "id": "dilemma",
            "number": get_character_name(character_id=character_id),
            "screen_name": "dilemma",
            "character": character_id,
            "is_urgent": True})

    if get_number_goals_reached(GAME=GAME) > 0:
        # The missions first, then the sponsors
        has_missions = get_number_goals_reached(GAME=GAME, from_sponsors=False) > 0
        add_task(
            "rewards", "objectives" if has_missions else "sponsors",
            get_number_goals_reached(GAME=GAME))

    # The planning is not useful during the FIGHT, and the characters have to be listened to before
    can_plan = GAME.get_main_action() == "plan" and get_waiting_character(GAME=GAME) is None

    if GAME.money + GAME.get_trimester_gained_total_money() < 0 and can_plan:
        add_task("money", "planification", is_urgent=True)

    number_tired = sum(
        athlete.fatigue >= MIN_FATIGUE_TIRED_PORTRAIT and not athlete.is_hurt
        for athlete in GAME.team)
    if number_tired > 0 and can_plan and "fatigue" in GAME.unlocked_modes:
        add_task("tired", "planification", number_tired, is_urgent=True)

    # The competitions only take place once a year
    if can_plan and GAME.team != [] and GAME.is_competition_season() and GAME.are_competitions_unlocked() and not any(
            ACTIVITIES[athlete.current_planning[0]].category == "competition"
            for athlete in GAME.team):
        add_task("season", "planification", is_urgent=True)

    number_hurt = sum(athlete.is_hurt for athlete in GAME.team)
    if number_hurt > 0:
        add_task("hurt", "team", number_hurt, is_urgent=True)

    if any(GAME.can_recruit_athlete(athlete=athlete) for athlete in GAME.recrutable_athletes):
        add_task("recruit", "recruit", GAME.max_athletes - GAME.number_athletes)

    if get_number_offers(GAME=GAME) > 0:
        add_task("offers", "sponsors", get_number_offers(GAME=GAME))

    if needs_research(GAME=GAME):
        add_task("research", "sports_menu")

    if get_number_affordable_rooms(GAME=GAME) > 0:
        add_task("rooms", "sports_complex", get_number_affordable_rooms(GAME=GAME))

    return tasks[:MAX_NUMBER_TASKS]
