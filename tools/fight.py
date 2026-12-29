"""
Module to handle the FIGHT: rivals, rounds of each event, medals and rewards.
"""

###############
### Imports ###
###############

### Python imports ###

import random as rd

### Local imports ###

from tools.constants import (
    USER_DATA
)
from tools.data_structures import (
    clamp,
    Athlete,
    Country,
    Game,
    COUNTRIES_STRENGTH,
    COUNTRY_NAME,
    FACTOR_RIVALS_DIFFICULTY,
    FACTOR_RIVALS_ENDLESS,
    FATIGUE_FIGHT,
    INJURY,
    COUNTRY_ENEMY,
    FACTORS_RIVALS_FIRST_EDITIONS,
    LEVELS_RIVALS_FIGHT,
    MAX_XP,
    NB_YEARS_BETWEEN_EDITION,
    NUMBER_RIVALS,
    RATIO_REPUTATION_POSITION,
    REPUTATION_FIGHT,
    REWARD_FIGHT,
    SPORTS
)
from tools.olympe import (
    delete_portrait,
    generate_rival,
    launch_new_phase
)

#################
### Constants ###
#################

### Medals ###

TYPES_MEDALS = {
    1: "gold",
    2: "silver",
    3: "bronze"
}

### Rounds ###

NUMBER_ROUNDS = 3
CAREFUL = "careful"
BALANCED = "balanced"
RISKY = "risky"
# Consequences of each tactic. The deviation of a whole event with balanced rounds is about 5 %
TACTICS = {
    CAREFUL: {"bonus": -0.03, "deviation": 0.04, "effort": -1, "injury": 0},
    BALANCED: {"bonus": 0, "deviation": 0.085, "effort": 0, "injury": 0},
    RISKY: {"bonus": 0.05, "deviation": 0.14, "effort": 1, "injury": 0.04}
}
WEIGHTS_TACTICS_RIVALS = [0.25, 0.5, 0.25]
MAX_EFFORT = 2
# Performance lost for each level of effort during the next rounds
EFFORT_PERFORMANCE_FACTOR = 0.04
INJURY_PERFORMANCE_FACTOR = 0.2
# Worst position of our best athlete after each round of the first FIGHT
MAX_POSITIONS_FIRST_FIGHT = (5, 4, 3)
NUMBER_DRAWS_FIRST_FIGHT = 50
# Performance of our athlete compared to the third rival during the first FIGHT, at least
MIN_LEVEL_FIRST_FIGHT = 1.05
# Points displayed for a perfect round
MAX_POINTS_ROUND = 1000

### Recurring rivals ###

NUMBER_CHAMPIONS = 2
AGE_CHAMPION_PROGRESS = 28
AGE_CHAMPION_DECLINE = 32
AGE_CHAMPION_RETIREMENT = 38
DIALOG_SCOUTING = "narcisse_scouting"
PRICE_SCOUTING = {1: 3000, 2: 10000, 3: 25000}
NUMBER_SIMULATIONS = 300

#################
### Functions ###
#################

### Rivals ###


def get_country_team(GAME: Game, country_id: str) -> list[Athlete]:
    if country_id not in GAME.countries:
        GAME.countries[country_id] = Country(dict_to_load={"id": country_id})
    return GAME.countries[country_id].team


def prepare_rivals(GAME: Game) -> None:
    """
    Choose the athletes of the other countries for the sports where they are not known yet.

    The champions of the previous editions always come back, until they retire.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    for sport_id in GAME.unlocked_sports:
        if sport_id in GAME.fight_rivals:
            continue
        list_rivals = [
            Athlete(dict_to_load=champion["athlete"])
            for champion in GAME.champions.get(sport_id, [])]
        used_countries = [rival.nationality for rival in list_rivals]
        other_countries = [
            country_id for country_id in COUNTRIES_STRENGTH if country_id not in used_countries]
        for country_id in rd.sample(other_countries, k=NUMBER_RIVALS - len(list_rivals)):
            list_rivals.append(
                generate_rival(GAME=GAME, country=country_id, sport_id=sport_id))
        for rival in list_rivals:
            get_country_team(GAME=GAME, country_id=rival.nationality).append(rival)
        GAME.fight_rivals[sport_id] = [rival.id for rival in list_rivals]


def get_rivals(GAME: Game, sport_id: str) -> list[Athlete]:
    """
    Get the rivals taking part in an event, some of them giving their place to our athletes.
    """
    number_places = NUMBER_RIVALS + 1 - len(GAME.selected_athletes_summer[sport_id])
    return [
        GAME.get_athlete_from_id(athlete_id=athlete_id)
        for athlete_id in GAME.fight_rivals.get(sport_id, [])[:number_places]]


def get_champion_medals(GAME: Game, sport_id: str, athlete_id: str) -> list[dict]:
    """
    Get the medals won by a rival during the previous editions.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    athlete_id : str
        Id of the rival.

    Returns
    -------
    list[dict]
        Medals with their "edition" and their "type", empty if the rival is a newcomer.
    """
    for champion in GAME.champions.get(sport_id, []):
        if champion["athlete"]["id"] == athlete_id:
            return champion["medals"]
    return []


def update_champions(GAME: Game, sport_id: str, ranking: list[str]) -> None:
    """
    Remember the best rivals of an event, and make them older for the next edition.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    ranking : list[str]
        Ids of the athletes sorted by position.
    """
    list_champions = []
    category = SPORTS[sport_id].category
    min_level, max_level = LEVELS_RIVALS_FIGHT[category]
    for position, athlete_id in enumerate(ranking, start=1):
        if len(list_champions) == NUMBER_CHAMPIONS:
            break
        rival = GAME.get_athlete_from_id(athlete_id=athlete_id)
        if rival is None or rival.nationality == COUNTRY_NAME:
            continue
        medals = list(get_champion_medals(
            GAME=GAME, sport_id=sport_id, athlete_id=athlete_id))
        if position in TYPES_MEDALS:
            medals.append({"edition": GAME.current_edition, "type": TYPES_MEDALS[position]})

        rival.age += NB_YEARS_BETWEEN_EDITION
        if rival.age >= AGE_CHAMPION_RETIREMENT:
            continue
        # The young champions become stronger, and the old ones begin to decline
        points = rival.sports[sport_id]["points"]
        if rival.age <= AGE_CHAMPION_PROGRESS:
            points *= 1.1
        elif rival.age > AGE_CHAMPION_DECLINE:
            points *= 0.9
        # A champion stays among the best athletes of the world
        strength = MAX_XP * COUNTRIES_STRENGTH[rival.nationality] * \
            get_rivals_factor(GAME=GAME) * GAME.get_prestige_factor(sport_id=sport_id) * \
            FACTORS_RIVALS_FIRST_EDITIONS.get(GAME.current_edition + 1, 1)
        points = min(
            max(points, strength * rd.uniform((min_level + max_level) / 2, max_level)),
            1.1 * strength * max_level, MAX_XP)
        rival.sports[sport_id]["points"] = round(points, 2)
        for stat in SPORTS[sport_id].stats:
            rival.stats[stat]["points"] = round(points, 2)
        list_champions.append({"athlete": rival.export_dict(), "medals": medals})
    GAME.champions[sport_id] = list_champions


def get_rivals_factor(GAME: Game) -> float:
    """
    Get the multiplier of the level of the rivals, increasing after the end of the story.
    """
    number_editions = GAME.current_edition - GAME.ending_edition if GAME.ending != "" else 0
    return FACTOR_RIVALS_DIFFICULTY[GAME.difficulty] * (
        1 + FACTOR_RIVALS_ENDLESS * number_editions)



def get_first_fight_factor(GAME: Game, sport_id: str, list_athletes: list[Athlete]) -> float:
    """
    Get the multiplier of the performances of the rivals during the first FIGHT.

    Elysia chooses a sport unknown to the great nations, so our athlete is always at the level of
    the podium, whatever the first plannings of the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    list_athletes : list[Athlete]
        Athletes of the user taking part in the event.

    Returns
    -------
    float
        Multiplier, equal to 1 if the athletes are strong enough and for the other editions.
    """
    if GAME.current_edition != 1 or list_athletes == []:
        return 1
    best_performance = max(
        athlete.compute_performance(sport_id=sport_id, with_random=False)
        for athlete in list_athletes)
    rivals_performances = sorted((
        rival.compute_performance(sport_id=sport_id, with_random=False)
        for rival in get_rivals(GAME=GAME, sport_id=sport_id)), reverse=True)
    third_performance = rivals_performances[len(TYPES_MEDALS) - 1]
    return min(1, best_performance / (MIN_LEVEL_FIRST_FIGHT * third_performance))

### Scouting ###


def is_scouting_unlocked(GAME: Game) -> bool:
    """
    Check that Narcisse has introduced his files on the rivals.
    """
    return DIALOG_SCOUTING in GAME.seen_dialogs


def can_scout(GAME: Game, sport_id: str) -> bool:
    price = PRICE_SCOUTING[SPORTS[sport_id].category]
    return is_scouting_unlocked(GAME=GAME) and sport_id not in GAME.scouted_sports and \
        GAME.money - GAME.compute_total_spent_money_selection() >= price


def scout_sport(GAME: Game, sport_id: str) -> None:
    """
    Pay to discover the level of the rivals in a sport.
    """
    if can_scout(GAME=GAME, sport_id=sport_id):
        GAME.money -= PRICE_SCOUTING[SPORTS[sport_id].category]
        GAME.scouted_sports.append(sport_id)


def estimate_probabilities(GAME: Game, sport_id: str, athlete: Athlete) -> tuple[float, float]:
    """
    Estimate the chances of an athlete against the rivals, with the balanced tactic.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    athlete : Athlete
        Athlete of the user.

    Returns
    -------
    tuple[float, float]
        Probabilities to win any medal and to win the gold one.
    """
    malus = (1 - GAME.rivals_malus) * get_first_fight_factor(
        GAME=GAME, sport_id=sport_id, list_athletes=[athlete])
    rivals = get_rivals(GAME=GAME, sport_id=sport_id)
    number_medals, number_gold = 0, 0
    for _ in range(NUMBER_SIMULATIONS):
        performance = athlete.compute_performance(sport_id=sport_id)
        position = 1 + sum(
            rival.compute_performance(sport_id=sport_id) * malus > performance
            for rival in rivals)
        number_medals += position in TYPES_MEDALS
        number_gold += position == 1
    return number_medals / NUMBER_SIMULATIONS, number_gold / NUMBER_SIMULATIONS

### Automatic inscriptions ###


def select_best_athletes(GAME: Game) -> int:
    """
    Register each athlete still available in the best possible sport, within the budget.

    Parameters
    ----------
    GAME : Game
        Current game.

    Returns
    -------
    int
        Number of athletes registered.
    """
    selected_ids = {
        athlete_id for list_ids in GAME.selected_athletes_summer.values()
        for athlete_id in list_ids}
    list_choices = [
        (athlete.sports[sport_id]["points"], athlete, sport_id)
        for athlete in GAME.team for sport_id in GAME.unlocked_sports
        if sport_id in athlete.sports]

    number_athletes = 0
    for _, athlete, sport_id in sorted(
            list_choices, key=lambda choice: choice[0], reverse=True):
        if athlete.id not in selected_ids and \
                GAME.can_select_athlete(athlete=athlete, sport_id=sport_id)["can_select"]:
            GAME.select_unselect_athlete(athlete_id=athlete.id, sport_id=sport_id)
            selected_ids.add(athlete.id)
            number_athletes += 1
    return number_athletes

### Rounds ###


def start_fight(GAME: Game) -> None:
    """
    Pay the inscriptions and prepare all the events of the FIGHT.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    # The FIGHT has already begun
    if GAME.fight_state != {} or GAME.fight_results != {}:
        return

    GAME.money -= GAME.compute_total_spent_money_selection()
    prepare_rivals(GAME=GAME)
    for sport_id in GAME.unlocked_sports:
        participants = GAME.selected_athletes_summer[sport_id] + [
            rival.id for rival in get_rivals(GAME=GAME, sport_id=sport_id)]
        GAME.fight_state[sport_id] = {
            # Points of each athlete for each round
            "rounds": [],
            "efforts": {athlete_id: 0 for athlete_id in participants},
            "injured": [],
            "rivals_factor": get_first_fight_factor(
                GAME=GAME, sport_id=sport_id, list_athletes=[
                    GAME.get_athlete_from_id(athlete_id=athlete_id)
                    for athlete_id in GAME.selected_athletes_summer[sport_id]])
        }
        # The other events take place without the user
        if GAME.selected_athletes_summer[sport_id] == []:
            finish_event(GAME=GAME, sport_id=sport_id)
    USER_DATA.save_changes()


def is_event_finished(GAME: Game, sport_id: str) -> bool:
    return sport_id in GAME.fight_results


def get_next_event(GAME: Game) -> str | None:
    """
    Get the id of the first sport whose event is not finished.
    """
    for sport_id in GAME.fight_state:
        if not is_event_finished(GAME=GAME, sport_id=sport_id):
            return sport_id
    return None


def is_fight_finished(GAME: Game) -> bool:
    return GAME.fight_results != {} and get_next_event(GAME=GAME) is None


def get_ranking(GAME: Game, sport_id: str) -> list[tuple[Athlete, int]]:
    """
    Get the provisional ranking of an event.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.

    Returns
    -------
    list[tuple[Athlete, int]]
        Athletes sorted by position, with their total of points.
    """
    state = GAME.fight_state[sport_id]
    totals = {
        athlete_id: sum(scores[athlete_id] for scores in state["rounds"])
        for athlete_id in state["efforts"]}
    return [
        (GAME.get_athlete_from_id(athlete_id=athlete_id), totals[athlete_id])
        for athlete_id in sorted(totals, key=totals.get, reverse=True)]


def compute_score_round(GAME: Game, sport_id: str, athlete: Athlete, tactic: str) -> int:
    """
    Compute the points won by an athlete during a round.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    athlete : Athlete
        Athlete of the user or rival.
    tactic : str
        "careful", "balanced" or "risky".

    Returns
    -------
    int
        Points won.
    """
    state = GAME.fight_state[sport_id]
    performance = athlete.compute_performance(sport_id=sport_id, with_random=False)
    performance *= 1 + TACTICS[tactic]["bonus"]
    performance *= 1 - EFFORT_PERFORMANCE_FACTOR * state["efforts"][athlete.id]
    if athlete.id in state["injured"]:
        performance *= 1 - INJURY_PERFORMANCE_FACTOR
    if athlete.nationality != COUNTRY_NAME:
        performance *= (1 - GAME.rivals_malus) * state.get("rivals_factor", 1)
    performance *= rd.gauss(
        1, TACTICS[tactic]["deviation"] * athlete.get_trait_factor("deviation"))
    return max(round(performance * MAX_POINTS_ROUND), 0)


def draw_round(
        GAME: Game, sport_id: str, tactics: dict[str, str]) -> tuple[dict[str, int], dict[str, str]]:
    """
    Draw the points of all the athletes for the next round, without modifying the event.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    tactics : dict[str, str]
        Tactic of each athlete of the user, balanced if it is not specified.

    Returns
    -------
    tuple[dict[str, int], dict[str, str]]
        Points and tactic of each athlete.
    """
    scores, all_tactics = {}, {}
    for athlete_id in GAME.fight_state[sport_id]["efforts"]:
        athlete = GAME.get_athlete_from_id(athlete_id=athlete_id)
        if athlete.nationality == COUNTRY_NAME:
            tactic = tactics.get(athlete_id, BALANCED)
        else:
            tactic = rd.choices(list(TACTICS), weights=WEIGHTS_TACTICS_RIVALS)[0]
        all_tactics[athlete_id] = tactic
        scores[athlete_id] = compute_score_round(
            GAME=GAME, sport_id=sport_id, athlete=athlete, tactic=tactic)
    return scores, all_tactics


def draw_first_fight_round(
        GAME: Game, sport_id: str, tactics: dict[str, str]) -> tuple[dict[str, int], dict[str, str]]:
    """
    Draw a round of the first FIGHT, during which the story needs a medal.

    The points are never modified: the round is drawn again until our best athlete is close enough
    to the podium, so that the ranking stays believable from the first round to the last one.
    """
    state = GAME.fight_state[sport_id]
    totals = {
        athlete_id: sum(scores[athlete_id] for scores in state["rounds"])
        for athlete_id in state["efforts"]}
    max_position = MAX_POSITIONS_FIRST_FIGHT[len(state["rounds"])]
    while True:
        for _ in range(NUMBER_DRAWS_FIRST_FIGHT):
            scores, all_tactics = draw_round(GAME=GAME, sport_id=sport_id, tactics=tactics)
            best_total = max(
                totals[athlete_id] + scores[athlete_id]
                for athlete_id in GAME.selected_athletes_summer[sport_id])
            position = 1 + sum(
                total + scores[athlete_id] > best_total
                for athlete_id, total in totals.items())
            if position <= max_position:
                return scores, all_tactics
        # The rivals become slightly weaker if there is almost no chance
        state["rivals_factor"] = 0.97 * state.get("rivals_factor", 1)


def play_round(GAME: Game, sport_id: str, tactics: dict[str, str]) -> None:
    """
    Play the next round of an event.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport.
    tactics : dict[str, str]
        Tactic of each athlete of the user, balanced if it is not specified.
    """
    if is_event_finished(GAME=GAME, sport_id=sport_id):
        return

    state = GAME.fight_state[sport_id]
    is_first_fight = GAME.current_edition == 1 and GAME.selected_athletes_summer[sport_id] != []
    draw = draw_first_fight_round if is_first_fight else draw_round
    scores, all_tactics = draw(GAME=GAME, sport_id=sport_id, tactics=tactics)
    for athlete_id, tactic in all_tactics.items():
        athlete = GAME.get_athlete_from_id(athlete_id=athlete_id)
        state["efforts"][athlete_id] = int(clamp(
            state["efforts"][athlete_id] + TACTICS[tactic]["effort"], max_value=MAX_EFFORT))
        if athlete.nationality == COUNTRY_NAME and INJURY in GAME.unlocked_modes and \
                athlete_id not in state["injured"] and \
                rd.random() < TACTICS[tactic]["injury"] * athlete.get_trait_factor("health_risk"):
            state["injured"].append(athlete_id)
    state["rounds"].append(scores)

    if len(state["rounds"]) >= NUMBER_ROUNDS:
        GAME.fight_results[sport_id] = [
            athlete.id for athlete, _ in get_ranking(GAME=GAME, sport_id=sport_id)]


def finish_event(GAME: Game, sport_id: str) -> None:
    """
    Play all the remaining rounds of an event with the balanced tactic.
    """
    while not is_event_finished(GAME=GAME, sport_id=sport_id):
        play_round(GAME=GAME, sport_id=sport_id, tactics={})


def simulate_fight(GAME: Game) -> None:
    """
    Play all the events of the FIGHT without any decision of the user.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    start_fight(GAME=GAME)
    for sport_id in GAME.fight_state:
        finish_event(GAME=GAME, sport_id=sport_id)
    USER_DATA.save_changes()

### Results ###


def count_special_results(GAME: Game, sport_id: str, ranking: list[str]) -> None:
    """
    Count the results rewarded by an achievement, that the medals do not tell.

    Parameters
    ----------
    GAME : Game
        Current game.
    sport_id : str
        Id of the sport of the event.
    ranking : list[str]
        Ids of the athletes of the event, sorted by position.
    """
    nationalities = [
        GAME.get_athlete_from_id(athlete_id=athlete_id).nationality for athlete_id in ranking]
    number_medals = len(TYPES_MEDALS)
    if nationalities[number_medals:number_medals + 1] == [COUNTRY_NAME]:
        GAME.increase_counter("fourth_places")
    # The enemy only cares about the official sports
    podium = nationalities[:number_medals]
    if SPORTS[sport_id].category == 3 and COUNTRY_NAME in podium and COUNTRY_ENEMY in podium[podium.index(COUNTRY_NAME):]:
        GAME.increase_counter("enemy_beaten")


def finish_fight(GAME: Game) -> None:
    """
    Give the medals and the rewards of the FIGHT, then go to the next trimester.

    Parameters
    ----------
    GAME : Game
        Current game.
    """
    if not is_fight_finished(GAME=GAME):
        return

    edition = GAME.current_edition
    set_participants = set()
    list_rewards = []
    for sport_id, list_ids in GAME.fight_results.items():
        category = SPORTS[sport_id].category
        for position, athlete_id in enumerate(list_ids, start=1):
            athlete = GAME.get_athlete_from_id(athlete_id=athlete_id)
            if athlete.nationality != COUNTRY_NAME:
                continue
            set_participants.add(athlete)
            if position in TYPES_MEDALS:
                type_medal = TYPES_MEDALS[position]
                GAME.win_medal(
                    sport_id=sport_id,
                    athlete_id=athlete_id,
                    type=type_medal,
                    edition=edition)
                list_rewards.append(REWARD_FIGHT[category][type_medal])
                GAME.money += list_rewards[-1]
                athlete.add_reputation(
                    REPUTATION_FIGHT[category] * RATIO_REPUTATION_POSITION[position])
        count_special_results(GAME=GAME, sport_id=sport_id, ranking=list_ids)
        update_champions(GAME=GAME, sport_id=sport_id, ranking=list_ids)

    for athlete in set_participants:
        athlete.fatigue = clamp(
            athlete.fatigue + FATIGUE_FIGHT * athlete.get_trait_factor("fatigue"))
    set_injured_ids = {
        athlete_id for state in GAME.fight_state.values() for athlete_id in state["injured"]}

    GAME.number_fight_participants = len(set_participants)

    # Prepare the next edition
    for country in GAME.countries.values():
        for athlete in country.team:
            delete_portrait(athlete=athlete)
    GAME.countries = {}
    GAME.fight_results = {}
    GAME.fight_state = {}
    GAME.fight_rivals = {}
    GAME.scouted_sports = []
    GAME.rivals_malus = 0
    for sport_id in GAME.selected_athletes_summer:
        GAME.selected_athletes_summer[sport_id] = []

    launch_new_phase(GAME=GAME, is_fight=True)

    # The rewards and the injuries of the FIGHT are part of the report of the new trimester
    if list_rewards != []:
        GAME.add_to_report(
            "fight_rewards", NUMBER=len(list_rewards), MONEY=sum(list_rewards))
        GAME.trimester_report.insert(0, GAME.trimester_report.pop())
    for athlete in GAME.team:
        if athlete.id in set_injured_ids and not athlete.is_hurt:
            GAME.hurt_athlete(athlete=athlete, health_type=INJURY)
    USER_DATA.save_changes()
