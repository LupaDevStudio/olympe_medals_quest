"""
Module to create the medals screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.core.window import Window
from kivy.properties import StringProperty
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    CharacterButtonWithIcon,
    MedalSlot,
    OlympeScreen,
    RowLayout
)
from lupa_libraries.custom_widgets.sports_tree import (
    get_sport_state,
    get_sports_by_level
)
from tools.constants import (
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    SHARED_DATA,
    TEXT,
    UNKNOWN_VALUE
)
from tools.data_structures import (
    SPORTS,
    Medal
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    MARGIN
)
from tools.path import (
    PATH_BACKGROUNDS,
    PATH_TITLE_FONT
)

#################
### Constants ###
#################

NUMBER_COLUMNS = 3
HEIGHT_MEDAL_ROW = 46

#############
### Class ###
#############


class MedalsScreen(OlympeScreen):
    """
    Class to manage the medals screen of the game, with a slot for each sport.
    """

    navigation_id = "sports_menu"
    list_tabs = ["sports_menu", "medals"]
    dict_type_screen = {
        SCREEN_TITLE_ICON : "medals",
        SCREEN_BACK_ARROW : "game",
        SCREEN_MONEY_RIGHT : True
    }
    medals_title = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "medals.jpg",
            **kw)

    def reload_language(self):
        super().reload_language()
        sports_with_medal = {medal.sport_id for medal in self.GAME.medals}
        self.medals_title = TEXT.medals["title"].replace(
            "@", str(len(sports_with_medal))).replace("€", str(len(SPORTS)))

    ### Slots ###

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]
        margin = MARGIN * self.font_ratio
        for title, list_sports in zip(TEXT.medals["levels"], get_sports_by_level()):
            scrollview_layout.add_widget(AutoLabel(
                text=title,
                font_ratio=self.font_ratio,
                label_font=PATH_TITLE_FONT,
                label_size=FONTS_SIZES.subtitle,
                color=COLORS.gold))

            grid_layout = GridLayout(cols=NUMBER_COLUMNS, spacing=margin, size_hint=(1, None))
            for sport_id in list_sports:
                grid_layout.add_widget(self.create_medal_slot(sport_id=sport_id))
            # The slots are squares
            number_rows = -(-len(list_sports) // NUMBER_COLUMNS)
            grid_layout.bind(width=partial(self.update_height_grid, number_rows))
            self.update_height_grid(number_rows, grid_layout, grid_layout.width)
            scrollview_layout.add_widget(grid_layout)

    def update_height_grid(self, number_rows: int, grid_layout: GridLayout, width: float) -> None:
        margin = MARGIN * self.font_ratio
        size_slot = (width - (NUMBER_COLUMNS - 1) * margin) / NUMBER_COLUMNS
        grid_layout.height = number_rows * size_slot + (number_rows - 1) * margin

    def is_name_known(self, sport_id: str) -> bool:
        """
        Check that the name of a sport is already displayed in the tree of the sports.
        """
        state = get_sport_state(sport_id)
        can_unlock = SHARED_DATA.god_mode or "unlock_sports" in self.GAME.unlocked_modes
        return state == "unlocked" or (state != "unknown" and can_unlock)

    def create_medal_slot(self, sport_id: str) -> MedalSlot:
        """
        Create the slot with the best medal of a sport.
        """
        medal = self.GAME.get_best_medal_from_sport(sport_id=sport_id)
        return MedalSlot(
            font_ratio=self.font_ratio,
            sport_name=TEXT.sports[sport_id]["name"]
            if medal is not None or self.is_name_known(sport_id=sport_id) else UNKNOWN_VALUE,
            medal_source="" if medal is None else medal.image,
            number_medals=len(self.GAME.get_medals_from_sport(sport_id=sport_id)),
            release_function=partial(self.open_medals_popup, sport_id))

    ### Details of a sport ###

    def open_medals_popup(self, sport_id: str) -> None:
        """
        Display all the medals won in a sport, with the athletes.
        """
        list_medals = self.GAME.get_medals_from_sport(sport_id=sport_id)
        height = (HEIGHT_MEDAL_ROW + MARGIN) * len(list_medals) + 140
        self.create_content_popup(
            title=TEXT.sports[sport_id]["name"],
            list_widgets=[self.create_medal_row(medal=medal) for medal in list_medals],
            popup_height=min(max(height * self.font_ratio / Window.height, 0.3), 0.8),
            confirm_button_text=TEXT.popup["close"])

    def create_medal_row(self, medal: Medal) -> RowLayout:
        size = HEIGHT_MEDAL_ROW * self.font_ratio
        row = RowLayout(font_ratio=self.font_ratio)
        row.add_widget(Image(source=medal.image, size_hint=(None, None), size=(size, size)))

        # The athletes who have left the team are not always known
        athlete = self.GAME.get_athlete_from_id(athlete_id=medal.athlete_id)
        if athlete is not None:
            row.add_widget(CharacterButtonWithIcon(
                # Always smiling next to a medal, even if the athlete is hurt today
                image_source=athlete.get_image(),
                size_hint=(None, None),
                size=(size, size),
                font_ratio=self.font_ratio))
        date = TEXT.medals["date"].replace("@", str(medal.edition)).replace("€", str(medal.year))
        row.add_widget(AutoLabel(
            text=(TEXT.general["retired"] if athlete is None else athlete.full_name) + "\n" + date,
            font_ratio=self.font_ratio,
            pos_hint={"center_y": 0.5}))
        return row
