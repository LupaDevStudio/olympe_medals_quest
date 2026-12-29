"""
Module to create the team screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.clock import Clock
from kivy.properties import (
    StringProperty
)

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    SportsTreeContent
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    SHARED_DATA
)

#############
### Class ###
#############


class SportsMenuScreen(OlympeScreen):
    """
    Class to manage the team screen of the game.
    """

    navigation_id = "sports_menu"
    list_tabs = ["sports_menu", "medals"]
    dict_type_screen = {
        SCREEN_TITLE_ICON: "sports_menu",
        SCREEN_BACK_ARROW: "game",
        SCREEN_MONEY_RIGHT: True
    }
    sports_menu_title = StringProperty()
    # Parameters of the tree already created
    tree_configuration: tuple | None = None

    strength_label = StringProperty()
    speed_label = StringProperty()
    technique_label = StringProperty()
    precision_label = StringProperty()
    charm_label = StringProperty()

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.sports_menu
        self.sports_menu_title = my_text["title"]
        self.strength_label = TEXT.stats["strength"].upper()
        self.speed_label = TEXT.stats["speed"].upper()
        self.technique_label = TEXT.stats["technique"].upper()
        self.precision_label = TEXT.stats["precision"].upper()
        self.charm_label = TEXT.stats["charm"].upper()

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)

        # Wait for the size of the card
        Clock.schedule_once(self.show_main_sport)

    def show_main_sport(self, *_) -> None:
        """
        Begin with the sport in negotiation, or with the first sport of the team.
        """
        self.sports_tree_content.show_sport(
            sport_id=self.GAME.get_current_unlocking_sport() or self.GAME.first_sport)

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        unlock_sport_mode = "unlock_sports" in self.GAME.unlocked_modes
        if SHARED_DATA.god_mode:
            unlock_sport_mode = True

        # The tree is long to create, so it is kept as long as only the states of the sports change
        configuration = (self.font_ratio, unlock_sport_mode, TEXT.language)
        if configuration == self.tree_configuration:
            self.sports_tree_content.update_all_sports_cards()
        else:
            self.tree_configuration = configuration
            self.sports_tree_content = SportsTreeContent(
                font_ratio=self.font_ratio,
                unlock_sport_mode=unlock_sport_mode
            )
            self.sports_tree_content.build_tree()
        scrollview_layout.add_widget(self.sports_tree_content)
