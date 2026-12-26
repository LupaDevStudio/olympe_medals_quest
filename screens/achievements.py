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

#################
### Constants ###
#################

TITLE_COLOR = "7fd4f0"
LOCKED_TITLE_COLOR = "bed0dc"

#############
### Class ###
#############


class AchievementsScreen(OlympeScreen):
    """
    Class to manage the screen with the list of the achievements.
    """

    dict_type_screen = {
        SCREEN_TITLE_ICON: "achievements",
        SCREEN_BACK_ARROW: "settings"
    }
    card_title = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "office.jpg",
            **kw)

    def reload_language(self):
        super().reload_language()
        number_unlocked = len(USER_DATA.achievements)
        self.card_title = f"{number_unlocked} / {len(TEXT.achievements)}"

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        # The achievements already unlocked are displayed first
        list_achievements = sorted(
            TEXT.achievements,
            key=lambda achievement_id: achievement_id not in USER_DATA.achievements)

        for achievement_id in list_achievements:
            is_unlocked = achievement_id in USER_DATA.achievements
            achievement = TEXT.achievements[achievement_id]
            label = create_information_label(
                text=f"[font={PATH_TITLE_FONT}][color={TITLE_COLOR if is_unlocked else LOCKED_TITLE_COLOR}]{achievement['name']}[/color][/font]\n{achievement['description']}",
                font_ratio=self.font_ratio)
            label.markup = True
            label.opacity = 1 if is_unlocked else 0.75
            scrollview_layout.add_widget(label)
