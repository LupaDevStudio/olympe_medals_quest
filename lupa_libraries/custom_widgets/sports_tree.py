"""
Module to create the tree of sports.
"""

###############
### Imports ###
###############

# Python imports #

from typing import Literal

# Kivy imports #

from kivy.uix.widget import Widget
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty,
    BooleanProperty
)

# Local imports #

from tools.path import (
    PATH_TITLE_FONT,
    PATH_SPORTS_ICONS
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    BUTTON_LINE_WIDTH
)
from tools.data_structures import (
    PRICE_FIGHT_SELECTION,
    SPORTS,
    Sport
)
from tools.constants import (
    TEXT,
    SHARED_DATA,
    USER_DATA
)
from tools.olympe import (
    format_money,
    unlock_official_sport
)
from ._common import hide_widget
from .olympe_panels import AutoLabel
from .pictogram import Pictogram

#################
### Constants ###
#################

X_SPACING_SPORT_CARDS = 25
Y_SPACING_SPORT_CARDS = 30
X_SIZE_SPORT_CARD = 200
Y_SIZE_SPORT_CARD = 120
PICTOGRAM_HEIGHT = 200

#################
### Functions ###
#################


def compute_sport_card_position(sport_class_id: int, sport_id_in_class: int, font_ratio: float):
    x = sport_class_id * (X_SIZE_SPORT_CARD + X_SPACING_SPORT_CARDS) / \
        2 + sport_id_in_class * (X_SIZE_SPORT_CARD +
                                 X_SPACING_SPORT_CARDS) + X_SPACING_SPORT_CARDS
    y = sport_class_id * (Y_SPACING_SPORT_CARDS +
                          Y_SIZE_SPORT_CARD) + Y_SPACING_SPORT_CARDS
    return x * font_ratio, y * font_ratio


def get_sport_state(sport_id):
    if sport_id not in SHARED_DATA.GAME.sports_unlocking_progress:
        unlocking_progress = 0
    else:
        unlocking_progress = SHARED_DATA.GAME.sports_unlocking_progress[sport_id]
    if unlocking_progress == 1:
        return "unlocked"
    elif unlocking_progress > 0:
        return "in_research"
    else:
        # List the requirements
        requirements = SPORTS[sport_id].requirements
        for requirement in requirements:
            if requirement not in SHARED_DATA.GAME.sports_unlocking_progress or SHARED_DATA.GAME.sports_unlocking_progress[requirement] < 1:
                return "unknown"
        return "locked"

###############
### Classes ###
###############


class SportCard(RelativeLayout):
    """
    Sport card for the sport tree.
    """

    sport_id: str
    state = StringProperty()
    sport_skills: list
    sport_class = NumericProperty()
    first_skill_color = ColorProperty(COLORS.blue_olympe)
    second_skill_color = ColorProperty(COLORS.blue_olympe)
    third_skill_color = ColorProperty(COLORS.blue_olympe)
    sport_icon_source = StringProperty()
    research_progress = NumericProperty()
    unlock_sport_mode = BooleanProperty(True)

    # Text
    unlock_button_text = StringProperty()
    sport_name_text = StringProperty()
    unlocked_text = StringProperty()
    unlocking_text = StringProperty()

    # Font
    font_size = FONTS_SIZES.button
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)
    font_ratio = NumericProperty(1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)

    def __init__(
            self,
            sport_id: str,
            sport_skills: list[str],
            **kwargs):
        super().__init__(**kwargs)

        # Store the parameters
        self.sport_id = sport_id
        self.sport_skills = sport_skills
        self.sport_class: Literal[1, 2, 3] = len(sport_skills)

        # Set the colors for the skill rectangles
        self.first_skill_color = COLORS.__getattribute__(
            f"stats_{sport_skills[0]}")
        if self.sport_class >= 2:
            self.second_skill_color = COLORS.__getattribute__(
                f"stats_{sport_skills[1]}")
        if self.sport_class == 3:
            self.third_skill_color = COLORS.__getattribute__(
                f"stats_{sport_skills[2]}")

        self.unlock_button_text = TEXT.general["unlock"]
        self.unlocked_text = TEXT.general["unlocked"]
        self.unlocking_text = TEXT.general["unlocking"]
        self.sport_icon_source = PATH_SPORTS_ICONS + sport_id + ".png"

        self.update_display()

    def get_current_screen(self):
        screen_manager = self.get_root_window().children[0]
        return screen_manager.get_screen(screen_manager.current)

    def start_researching(self):
        GAME = SHARED_DATA.GAME

        # The official sports do not need any lobbying
        if SPORTS[self.sport_id].category == 3:
            if GAME.can_unlock_official_sports():
                unlock_official_sport(GAME=GAME, sport_id=self.sport_id)
                self.parent.update_all_sports_cards()
            else:
                self.get_current_screen().create_message_popup(
                    title=TEXT.sports[self.sport_id]["name"],
                    text=TEXT.sports_menu["official_locked"])
            return

        # Check if a sport is already in research
        if GAME.get_current_unlocking_sport() is not None:
            self.get_current_screen().create_yes_no_popup(
                title=TEXT.sports_menu["cancel_research_title"],
                text=TEXT.sports_menu["cancel_research_text"].replace(
                    "@", TEXT.sports[self.sport_id]["the_name"]),
                confirm_function=self.research
            )
        else:
            self.research()

    def research(self):
        # Reset the progress of the current research
        sport_in_research = SHARED_DATA.GAME.get_current_unlocking_sport()
        # Delete the progress in the current sport
        if sport_in_research is not None:
            del SHARED_DATA.GAME.sports_unlocking_progress[sport_in_research]
        SHARED_DATA.GAME.sports_unlocking_progress[self.sport_id] = 0.001
        self.parent.update_all_sports_cards()
        USER_DATA.save_changes()

    def update_display(self):
        self.update_state()
        self.update_research_progress()
        self.update_sport_name_text()
        self.update_display_buttons()

    def update_sport_name_text(self):
        if self.state == "unknown" or (not self.unlock_sport_mode and self.state != "unlocked"):
            self.sport_name_text = "???"
        else:
            self.sport_name_text = TEXT.sports[self.sport_id]["name"]

    def update_research_progress(self):
        if self.sport_id in SHARED_DATA.GAME.sports_unlocking_progress:
            self.research_progress = SHARED_DATA.GAME.sports_unlocking_progress[self.sport_id]
        else:
            self.research_progress = 0

    def update_state(self):
        self.state = get_sport_state(self.sport_id)

    def update_display_buttons(self):
        if self.state == "unknown" or (not self.unlock_sport_mode and self.state != "unlocked"):
            hide_widget(self.ids.unlock_button, do_hide=True)
            hide_widget(self.ids.info_button, do_hide=True)
            hide_widget(self.ids.sport_icon, do_hide=True)
        else:
            if self.state == "unlocked" or self.state == "in_research":
                hide_widget(self.ids.unlock_button, do_hide=True)
            else:
                hide_widget(self.ids.unlock_button, do_hide=False)
            hide_widget(self.ids.info_button, do_hide=False)
            hide_widget(self.ids.sport_icon, do_hide=False)

    def open_info(self):
        sport: Sport = SPORTS[self.sport_id]
        list_stats = [TEXT.stats[stat] for stat in sport.stats]
        list_lines = [
            TEXT.sports[self.sport_id]["description"],
            TEXT.sports_menu["stats"].replace("[STATS]", ", ".join(list_stats))
        ]

        if sport.requirements != []:
            list_requirements = [
                TEXT.sports[sport_id]["name"] for sport_id in sport.requirements]
            list_lines.append(TEXT.sports_menu["requirements"].replace(
                "[SPORTS]", ", ".join(list_requirements)))

        price = PRICE_FIGHT_SELECTION[sport.category]
        if price > 0:
            list_lines.append(TEXT.sports_menu["price_inscription"].replace(
                "[PRICE]", format_money(price)))

        if self.state == "in_research":
            list_lines.append(TEXT.sports_menu["progress"].replace(
                "[PROGRESS]", str(int(self.research_progress * 100))))

        self.get_current_screen().create_content_popup(
            title=TEXT.sports[self.sport_id]["name"],
            list_widgets=[
                Pictogram(
                    sport_id=self.sport_id,
                    size_hint=(1, None),
                    height=PICTOGRAM_HEIGHT * self.font_ratio,
                    font_ratio=self.font_ratio),
                AutoLabel(text="\n\n".join(list_lines), font_ratio=self.font_ratio)],
            popup_height=0.75,
            confirm_button_text=TEXT.popup["close"])


class SportCardLink(Widget):
    font_ratio = NumericProperty(1)
    mode = StringProperty("right")


class SportsScrollView(ScrollView):
    """
    Class containing the scrollview to scroll over the tree.
    """

    sports_unlocking_progress = ObjectProperty({})
    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs):

        super().__init__(**kwargs)
        self.bar_color = COLORS.blue_olympe
        # The bar is always clearly visible, to show that the tree continues
        self.bar_inactive_color = COLORS.light_blue_olympe

    def reset_scrollview(self):
        list_widgets = self.children[:]
        for element in list_widgets:
            self.remove_widget(element)

class SportsTreeContent(Widget):
    sports_unlocking_progress = ObjectProperty({})
    font_ratio = NumericProperty(1)
    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    unlock_sport_mode = BooleanProperty(True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.sport_cards_dict = {}

    def build_tree(self, sports_unlocking_progress: dict):
        self.sport_cards_dict = {}
        self.sports_unlocking_progress = sports_unlocking_progress

        # Iterate over the sports to divide them in the categories
        sport_classes = [[]]
        for sport in SPORTS:
            if len(SPORTS[sport].requirements) == 0:
                sport_classes[0].append(sport)
            else:
                requirement = SPORTS[sport].requirements[0]
                for i in range(len(sport_classes)):
                    if requirement in sport_classes[i]:
                        class_id = i + 1
                if class_id > len(sport_classes) - 1:
                    sport_classes.append([])
                sport_classes[class_id].append(sport)

        # Duplicate the first and last sport of each category except the last one
        for i in range(len(sport_classes) - 1):
            sport_classes[i].append(sport_classes[i][0])

        # Create the sport cards
        for i in range(len(sport_classes)):
            for j, sport in enumerate(sport_classes[i]):
                if sport not in self.sport_cards_dict:
                    self.sport_cards_dict[sport] = []
                pos = compute_sport_card_position(i, j, self.font_ratio)
                size = (X_SIZE_SPORT_CARD * self.font_ratio,
                        Y_SIZE_SPORT_CARD * self.font_ratio)

                # Create the widget and add it
                current_sport_card = SportCard(
                    sport_skills=SPORTS[sport].stats,
                    pos=pos,
                    size=size,
                    font_ratio=self.font_ratio,
                    sport_id=sport,
                    unlock_sport_mode=self.unlock_sport_mode
                )
                self.sport_cards_dict[sport].append(current_sport_card)
                self.add_widget(current_sport_card)

                # Add the links if needed
                if i != len(sport_classes) - 1:
                    if not (len(sport_classes[i]) != len(sport_classes[i + 1]) and j == len(sport_classes[i]) - 1):
                        right_link = SportCardLink(
                            font_ratio=self.font_ratio,
                            pos=(pos[0] + X_SIZE_SPORT_CARD*self.font_ratio /
                                 2, pos[1] + Y_SIZE_SPORT_CARD*self.font_ratio),
                            size=(
                                (X_SPACING_SPORT_CARDS + X_SIZE_SPORT_CARD)*self.font_ratio / 2, Y_SPACING_SPORT_CARDS*self.font_ratio)
                        )
                        self.add_widget(right_link)
                    if j != 0:
                        left_link = SportCardLink(
                            font_ratio=self.font_ratio,
                            mode="left",
                            pos=(pos[0] - X_SPACING_SPORT_CARDS*self.font_ratio /
                                 2, pos[1] + Y_SIZE_SPORT_CARD*self.font_ratio),
                            size=(
                                (X_SPACING_SPORT_CARDS + X_SIZE_SPORT_CARD)*self.font_ratio / 2, Y_SPACING_SPORT_CARDS*self.font_ratio)
                        )
                        self.add_widget(left_link)

        # Set the size of the widget
        x_size, _ = compute_sport_card_position(
            sport_class_id=0, sport_id_in_class=len(sport_classes[0]), font_ratio=self.font_ratio)
        _, y_size = compute_sport_card_position(
            sport_class_id=len(sport_classes), sport_id_in_class=0, font_ratio=self.font_ratio)
        self.size = (x_size + (X_SIZE_SPORT_CARD +
                     X_SPACING_SPORT_CARDS) * self.font_ratio / 2, y_size - Y_SPACING_SPORT_CARDS * self.font_ratio / 2)

    def update_all_sports_cards(self):
        for sport_id in self.sport_cards_dict:
            # When there are several cards for the same sport (extremities sports like cheese-rolling)
            for card in self.sport_cards_dict[sport_id]:
                card.update_display()


class SportTree(Widget):
    """
    Class to create the entire sports tree.
    """

    sports_unlocking_progress: dict

    # Font
    font_size = FONTS_SIZES.button
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)
    font_ratio = NumericProperty(1)

    def __init__(self, sports_unlocking_progress: dict, **kwargs):
        super().__init__(**kwargs)
        self.sports_unlocking_progress = sports_unlocking_progress
