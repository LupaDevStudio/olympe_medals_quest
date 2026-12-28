"""
Module to create the recruit screen.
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
from kivy.uix.label import Label

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    RecruitCard
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    USER_DATA,
    SHARED_DATA
)
from tools.olympe import (
    get_potential_text
)
from tools.path import (
    PATH_TEXT_FONT
)
from tools.graphics import (
    MARGIN,
    BUTTON_HEIGHT,
    HEADER_HEIGHT,
    CHARACTER_HEIGHT,
    BIG_HEADER_HEIGHT,
    SKILL_HEIGHT,
    INFORMATION_HEIGHT,
    TRAIT_HEIGHT,
    SCROLLVIEW_WIDTH,
    COLORS,
    FONTS_SIZES,
    LABEL_HEIGHT
)
from tools.data_structures import (
    Athlete
)

#############
### Class ###
#############


class RecruitScreen(OlympeScreen):
    """
    Class to manage the recruit screen of the game.
    """

    navigation_id = "team"
    list_tabs = ["team", "recruit", "activities_menu"]
    dict_type_screen = {
        SCREEN_TITLE_ICON : "recruit",
        SCREEN_BACK_ARROW : "game",
        SCREEN_MONEY_RIGHT : True
    }
    recruit_title = StringProperty()
    folded_dict = {}

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.recruit

        number_athletes_current = self.GAME.number_athletes
        self.recruit_title = str(number_athletes_current) + " / " + str(
            self.GAME.max_athletes) + my_text["athletes"]

    def add_no_athlete_to_recruit_label(self, scrollview_layout):

        label = Label(
            text=TEXT.recruit["no_athlete"],
            font_size=FONTS_SIZES.label * self.font_ratio,
            font_name=PATH_TEXT_FONT,
            color=COLORS.white,
            size_hint=(0.9, None),
            height=1.5*LABEL_HEIGHT*self.font_ratio,
            halign="left",
            valign="middle"
        )
        label.bind(size=label.setter('text_size'))
        scrollview_layout.add_widget(label)

    def get_information_recruit_card(self, athlete: Athlete):

        if self.folded_dict[athlete.id][0]:
            athlete_skills = athlete.get_best_sports()
            height = self.font_ratio * (
                BIG_HEADER_HEIGHT + len(athlete_skills) * SKILL_HEIGHT + MARGIN*2 +
                2*INFORMATION_HEIGHT)

        else:
            athlete_skills = athlete.get_skills()
            if len(athlete_skills) > 0:
                height = self.font_ratio * (
                    HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*4 + BUTTON_HEIGHT + TRAIT_HEIGHT + SKILL_HEIGHT * len(athlete_skills))
            else:
                height = self.font_ratio * (
                    HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*3 + BUTTON_HEIGHT + TRAIT_HEIGHT)

        return height

    def update_recruit_card(self, athlete: Athlete):

        height = self.get_information_recruit_card(athlete=athlete)

        self.folded_dict[athlete.id][1].height = height
        self.folded_dict[athlete.id][1].is_folded = self.folded_dict[athlete.id][0]

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        # No athlete to recruit
        if len(self.GAME.recrutable_athletes) == 0:
            self.add_no_athlete_to_recruit_label(scrollview_layout=scrollview_layout)

        def create_recruit_card(athlete: Athlete) -> RecruitCard:

            if athlete.id not in self.folded_dict:
                self.folded_dict[athlete.id] = [True, None]

            # Display reputation or not
            reputation_unlocked = "reputation" in self.GAME.unlocked_modes
            if SHARED_DATA.god_mode:
                reputation_unlocked = True

            # Get the height of the widget
            height = self.get_information_recruit_card(athlete=athlete)

            character_card = RecruitCard(
                athlete=athlete,
                main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                size_hint=(SCROLLVIEW_WIDTH, None),
                height=height,
                reputation_unlocked=reputation_unlocked,
                potential_text="" if athlete.get_physical_potential() == 1 else
                get_potential_text(GAME=self.GAME, athlete=athlete, mode="short"),
                is_folded=self.folded_dict[athlete.id][0],
                font_ratio=self.font_ratio,
                recruit_release_function=partial(self.ask_recruit_athlete, athlete),
                can_recruit_athlete=self.GAME.can_recruit_athlete(athlete=athlete)
            )

            self.folded_dict[athlete.id][1] = character_card
            return character_card

        self.fill_progressively(
            list_items=list(self.GAME.recrutable_athletes), create_widget=create_recruit_card)

    def ask_redraw(self, widget):
        for athlete_id in self.folded_dict:
            if widget == self.folded_dict[athlete_id][1]:
                self.folded_dict[athlete_id][0] = not self.folded_dict[athlete_id][0]
                athlete: Athlete = self.GAME.get_athlete_from_id(athlete_id=athlete_id)
                self.update_recruit_card(athlete=athlete)
                break

    def on_leave(self, *args):
        super().on_leave(*args)
        # Only remember which cards are folded
        for value in self.folded_dict.values():
            value[1] = None

    def ask_recruit_athlete(self, athlete: Athlete):
        self.create_yes_no_popup(
            title=TEXT.popup["recruit_athlete"]["title"],
            text=TEXT.popup["recruit_athlete"]["text"].replace(
                "[NAME]", athlete.full_name).replace(
                "[PRICE]", TEXT.format_number(athlete.recruit_price)).replace(
                "[SALARY]", TEXT.format_number(athlete.salary)),
            confirm_function=partial(self.recruit_athlete, athlete)
        )

    def recruit_athlete(self, athlete: Athlete):
        self.GAME.recruit_athlete(athlete=athlete)
        USER_DATA.save_changes()

        # Reset scrollview
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()
        self.reload_language()

        self.launch_immediate_dialog()
