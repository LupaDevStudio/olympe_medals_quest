"""
Module to create the achievements screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    StringProperty
)

### Local imports ###

from lupa_libraries import (
    AchievementCard,
    AutoLabel,
    GoalRow,
    OlympeScreen
)
from tools.path import (
    PATH_BACKGROUNDS,
    PATH_ICONS,
    PATH_TITLE_FONT
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_TITLE_ICON,
    USER_DATA
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.olympe import (
    DIALOGS_DILEMMAS,
    get_achievements_progress
)

#################
### Constants ###
#################

# Achievements of each category, with their icon
CATEGORIES_ACHIEVEMENTS = {
    "fight": {
        "first_medal": "medals",
        "gold_1": "achievements/gold_1",
        "gold_2": "achievements/gold_2",
        "gold_3": "achievements/gold_3",
        "gold_all": "achievements/gold_all",
        "full_podium": "achievements/full_podium",
        "medals_sports": "achievements/medals_sports",
        "medals_athlete": "achievements/medals_athlete",
        "enemy_beaten": "achievements/enemy_beaten",
        "fourth_place": "achievements/fourth_place",
        "medals_10": "achievements",
        "medals_50": "achievements/medals_50"
    },
    "competitions": {
        "world_tour": "achievements/world_tour",
        "title_holder": "achievements/title_holder",
        "season_podiums": "categories/competition"
    },
    "team": {
        "team_5": "team",
        "team_20": "achievements/team_20",
        "rank_s": "achievements/rank_s",
        "from_zero": "level_up",
        "athlete_sports": "achievements/athlete_sports",
        "reputation": "categories/press",
        "retired_champion": "achievements/retired_champion",
        "hurt_team": "achievements/hurt_team"
    },
    "island": {
        "sports_10": "sports_menu",
        "sports_all": "achievements/sports_all",
        "sports_complex": "sports_complex",
        "all_rooms": "achievements/all_rooms",
        "money": "money",
        "contracts": "achievements/contracts"
    },
    "story": {
        "no_athletes": "achievements/no_athletes",
        "no_money": "achievements/no_money",
        "bad_potion": "achievements/bad_potion",
        "cooking_contest": "achievements/cooking_contest",
        "sandcastle": "achievements/sandcastle",
        "honour_bet": "achievements/honour_bet",
        "fake_athletes": "achievements/fake_athletes",
        "speech": "achievements/speech",
        "icarus": "categories/job",
        "secrets": "categories/secrets",
        "olympe_ending": "achievements/olympe_ending",
        "ariane_ending": "achievements/ariane_ending",
        "difficult": "flame"
    }
}
# Achievements whose description would reveal the story
SECRET_ACHIEVEMENTS = [
    "no_athletes", "no_money", "bad_potion", "icarus", "hurt_team", "secrets", "olympe_ending",
    "ariane_ending", *DIALOGS_DILEMMAS]
# Achievements whose values are not meaningful for the user
PERCENTAGE_ACHIEVEMENTS = ["rank_s", "from_zero"]

#################
### Functions ###
#################


def get_best_progress() -> dict[str, tuple[float, float]]:
    """
    Get the best progress of each achievement among all the games of the user.

    Returns
    -------
    dict[str, tuple[float, float]]
        Current value and value to reach, for each id of achievement. Empty without any game.
    """
    best_progress = {}
    for game in (USER_DATA.game_1, USER_DATA.game_2, USER_DATA.game_3):
        if game is None:
            continue
        for achievement_id, progress in get_achievements_progress(GAME=game).items():
            best_progress[achievement_id] = max(
                progress, best_progress.get(achievement_id, progress))
    return best_progress


def get_progress_text(achievement_id: str, value: float, target: float) -> str:
    """
    Describe the progress of an achievement, with an empty text if there are no steps.
    """
    if target == 1:
        return ""
    if achievement_id in PERCENTAGE_ACHIEVEMENTS:
        return TEXT.achievements_menu["percentage"].replace("@", str(int(100 * value / target)))
    if achievement_id == "money":
        return TEXT.format_short_money(value) + " / " + \
            TEXT.add_currency(TEXT.format_short_money(target))
    if achievement_id == "reputation":
        return TEXT.format_followers(value) + " / " + TEXT.format_followers(target)
    return f"{int(value)} / {int(target)}"

#############
### Class ###
#############


class AchievementsScreen(OlympeScreen):
    """
    Class to manage the screen with the list of the achievements.
    """

    dict_type_screen = {
        SCREEN_TITLE_ICON: "achievements",
        SCREEN_BACK_ARROW: "home"
    }
    card_title = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "medals.jpg",
            **kw)

    def reload_language(self):
        super().reload_language()
        self.card_title = TEXT.achievements_menu["title"]

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]
        self.best_progress = get_best_progress()
        self.is_reputation_known = any(
            "reputation" in game.unlocked_modes
            for game in (USER_DATA.game_1, USER_DATA.game_2, USER_DATA.game_3)
            if game is not None)

        ### Global progress ###

        number_unlocked = sum(
            achievement_id in USER_DATA.achievements for achievement_id in TEXT.achievements)
        number_achievements = len(TEXT.achievements)
        scrollview_layout.add_widget(GoalRow(
            font_ratio=self.font_ratio,
            text=TEXT.achievements_menu["unlocked"],
            progress_text=f"{number_unlocked} / {number_achievements}",
            progress=number_unlocked / number_achievements,
            is_done=number_unlocked == number_achievements))

        ### Categories ###

        for category, icons in CATEGORIES_ACHIEVEMENTS.items():
            scrollview_layout.add_widget(AutoLabel(
                text=TEXT.achievements_menu["categories"][category],
                font_ratio=self.font_ratio,
                label_font=PATH_TITLE_FONT,
                label_size=FONTS_SIZES.subtitle,
                color=COLORS.gold))
            for achievement_id, icon in icons.items():
                scrollview_layout.add_widget(
                    self.create_achievement_card(achievement_id=achievement_id, icon=icon))

    def create_achievement_card(self, achievement_id: str, icon: str) -> AchievementCard:
        """
        Create the card of an achievement, with the progress if it is still locked.
        """
        is_unlocked = achievement_id in USER_DATA.achievements
        value, target = self.best_progress.get(achievement_id, (0, 1))
        is_secret = not is_unlocked and (
            achievement_id in SECRET_ACHIEVEMENTS or
            achievement_id == "reputation" and not self.is_reputation_known)
        return AchievementCard(
            font_ratio=self.font_ratio,
            icon_source=PATH_ICONS + icon + ".png",
            title=TEXT.achievements[achievement_id]["name"],
            subtitle=TEXT.achievements_menu["secret"] if is_secret else
            TEXT.achievements[achievement_id]["description"],
            is_unlocked=is_unlocked,
            # The steps of a secret achievement would reveal it
            progress_text="" if is_unlocked or is_secret else get_progress_text(
                achievement_id=achievement_id, value=value, target=target),
            progress=min(value / target, 1))
