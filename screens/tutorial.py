"""
Module to create the tutorial screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    StringProperty
)

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    IconOption,
    OlympeScreen,
    StackCard,
    create_information_label
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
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
from tools.olympe import (
    get_known_tutorials
)

#################
### Constants ###
#################

CATEGORY_HEIGHT = 58
# Icon and tutorials of each category
CATEGORIES_TUTORIALS: dict[str, tuple[str, list[str]]] = {
    "planning": ("calendar", ["planning", "templates", "fatigue", "illness", "injury"]),
    "athletes": ("team", ["skills", "traits", "recruit", "salary", "fire", "retirement"]),
    "sports": (
        "sports_menu",
        ["learn_sport", "research", "transfer", "transfer_steps", "official_sports"]),
    "fight": ("medals", ["event", "competitions", "scouting", "endless"]),
    "money": ("money", ["money", "objectives", "reputation", "contracts"]),
    "facilities": ("sports_complex", ["sports_complex", "expansion", "secrets"])
}

#############
### Class ###
#############


class TutorialScreen(OlympeScreen):
    """
    Class to manage the screen with the tutorial of the game.
    """

    dict_type_screen = {
        SCREEN_TITLE_ICON: "tutorial",
        SCREEN_BACK_ARROW: "settings"
    }
    card_title = StringProperty()
    selected_category = ""

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "office.jpg",
            **kw)

    def reload_language(self):
        super().reload_language()
        self.card_title = TEXT.settings["tutorial"]

    def get_categories(self) -> dict[str, list[str]]:
        """
        Get the tutorials already discovered in each category, without the empty ones.
        """
        list_games = [
            game for game in (USER_DATA.game_1, USER_DATA.game_2, USER_DATA.game_3)
            if game is not None]
        known_tutorials = get_known_tutorials(list_games=list_games)
        dict_categories = {
            category: [
                tutorial_id for tutorial_id in list_tutorials if tutorial_id in known_tutorials]
            for category, (_, list_tutorials) in CATEGORIES_TUTORIALS.items()}
        return {
            category: list_tutorials
            for category, list_tutorials in dict_categories.items() if list_tutorials != []}

    def fill_scrollview(self):
        dict_categories = self.get_categories()
        if self.selected_category not in dict_categories:
            self.selected_category = next(iter(dict_categories), "")
        self.fill_categories(list_categories=list(dict_categories))

        scrollview_layout = self.ids["scrollview_layout"]
        if dict_categories == {}:
            scrollview_layout.add_widget(create_information_label(
                text=TEXT.settings["no_tutorial"], font_ratio=self.font_ratio))
            return

        for tutorial_id in dict_categories[self.selected_category]:
            tutorial = TEXT.tutorial[tutorial_id]
            card = StackCard(
                font_ratio=self.font_ratio,
                background_color=COLORS.card_in_card,
                border_color=COLORS.border)
            card.add_widget(AutoLabel(
                text=tutorial["title"],
                font_ratio=self.font_ratio,
                label_font=PATH_TITLE_FONT,
                label_size=FONTS_SIZES.button,
                color=COLORS.gold))
            card.add_widget(AutoLabel(text=tutorial["text"], font_ratio=self.font_ratio))
            scrollview_layout.add_widget(card)

    def fill_categories(self, list_categories: list[str]) -> None:
        """
        Display the buttons of the categories which contain something.
        """
        categories_layout = self.ids["categories_layout"]
        categories_layout.clear_widgets()
        for category in list_categories:
            categories_layout.add_widget(IconOption(
                font_ratio=self.font_ratio,
                size_hint=(1, None),
                height=CATEGORY_HEIGHT * self.font_ratio,
                icon_source=PATH_ICONS + CATEGORIES_TUTORIALS[category][0] + ".png",
                text=TEXT.settings["tutorial_categories"][category],
                is_selected=category == self.selected_category,
                release_function=partial(self.choose_category, category)))

    def choose_category(self, category: str) -> None:
        self.selected_category = category
        self.ids["scrollview_layout"].reset_scrollview()
        self.ids["scrollview"].scroll_y = 1
        self.fill_scrollview()
