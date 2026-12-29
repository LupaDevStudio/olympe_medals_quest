"""
Module to create the tutorial screen.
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
    OlympeScreen,
    create_information_label
)
from tools.path import (
    PATH_BACKGROUNDS,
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

TITLE_COLOR = "7fd4f0"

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

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "office.jpg",
            **kw)

    def reload_language(self):
        super().reload_language()
        self.card_title = TEXT.settings["tutorial"]

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        list_games = [
            game for game in (USER_DATA.game_1, USER_DATA.game_2, USER_DATA.game_3)
            if game is not None]
        list_tutorials = get_known_tutorials(list_games=list_games)
        if list_tutorials == []:
            scrollview_layout.add_widget(create_information_label(
                text=TEXT.settings["no_tutorial"], font_ratio=self.font_ratio))

        for tutorial_id in list_tutorials:
            tutorial = TEXT.tutorial[tutorial_id]
            label = create_information_label(
                text=f"[font={PATH_TITLE_FONT}][color={TITLE_COLOR}]{tutorial['title']}[/color][/font]\n{tutorial['text']}",
                font_ratio=self.font_ratio)
            label.markup = True
            scrollview_layout.add_widget(label)
