"""
Module to create the athlete screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    StringProperty,
    BooleanProperty
)

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    OlympeScreen,
    StackCard,
    CharacterWithMainInfoFireLayout,
    LabelWithTutorial,
    SkillsCard,
    MedalsCard,
    create_button_row
)
from lupa_libraries.custom_widgets.fatigue_bar import UNKNOWN_FATIGUE
from tools.constants import (
    TEXT,
    UNKNOWN_VALUE,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    USER_DATA,
    SHARED_DATA
)
from tools.graphics import (
    SCROLLVIEW_WIDTH,
    HEADER_HEIGHT,
    MARGIN,
    CHARACTER_HEIGHT,
    BUTTON_HEIGHT,
    LABEL_HEIGHT,
    MEDAL_HEIGHT,
    SKILL_HEIGHT,
    COLORS,
    FONTS_SIZES
)
from tools.path import (
    PATH_TITLE_FONT
)
from tools.data_structures import (
    Athlete
)
from tools.olympe import (
    get_potential_text,
    get_health_string
)

#############
### Class ###
#############


class AthleteScreen(OlympeScreen):
    """
    Class to manage the athlete screen of the game.
    """

    navigation_id = "team"
    dict_type_screen = {
        SCREEN_TITLE_ICON: "team",
        SCREEN_BACK_ARROW: "backwards",
        SCREEN_MONEY_RIGHT: True
    }
    athlete_title = StringProperty()
    team_label = StringProperty()
    medals_folded = BooleanProperty(False)
    skills_folded = BooleanProperty(False)
    # Only displayed once the effects of the age are known
    potential_card: StackCard | None = None

    def reload_kwargs(self, dict_kwargs):
        self.athlete: Athlete = dict_kwargs["athlete"]
        self.athlete_title = self.athlete.full_name
        self.medals_folded = False
        self.skills_folded = False

    def reload_language(self):
        super().reload_language()
        self.my_text = TEXT.athlete

    def get_information_skills_card(self):

        if not self.skills_folded:
            athlete_skills = self.athlete.get_skills(
                main_sport=self.athlete.get_main_sport(list_sports=self.GAME.unlocked_sports))
            if len(athlete_skills) > 0:
                height = self.font_ratio * (
                    HEADER_HEIGHT + MARGIN*2 + SKILL_HEIGHT * len(athlete_skills))
            else:
                height = self.font_ratio * HEADER_HEIGHT * 2
        else:
            athlete_skills = {}
            height = self.font_ratio * HEADER_HEIGHT

        return height, athlete_skills

    def get_information_medals_card(self):

        if not self.medals_folded:
            athlete_medals = self.GAME.get_medals_from_athlete(
                athlete_id=self.athlete.id)
            if len(athlete_medals) > 0:
                height = self.font_ratio * (
                    HEADER_HEIGHT + MARGIN*2 + MEDAL_HEIGHT * len(athlete_medals))
            else:
                height = self.font_ratio * HEADER_HEIGHT * 2
        
        else:
            athlete_medals = []
            height = self.font_ratio * HEADER_HEIGHT

        return height, athlete_medals

    def update_skills_card(self):
        
        height, athlete_skills = self.get_information_skills_card()

        self.skills_card.height = height
        self.skills_card.is_folded = self.skills_folded
        self.skills_card.skills_dict = athlete_skills

    def update_medals_card(self):

        height, athlete_medals = self.get_information_medals_card()

        self.medals_card.height = height
        self.medals_card.is_folded = self.medals_folded
        self.medals_card.medals_list = athlete_medals

    def show_potential_details(self) -> None:
        """
        Explain the physical potential in a popup.
        """
        self.create_message_popup(
            title=get_potential_text(GAME=self.GAME, athlete=self.athlete, mode="name"),
            text=get_potential_text(
                GAME=self.GAME, athlete=self.athlete, mode="description"))

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        fire_unlocked = "fire" in self.GAME.unlocked_modes
        reputation_unlocked = "reputation" in self.GAME.unlocked_modes
        health_unlocked = "illness" in self.GAME.unlocked_modes or "injury" in self.GAME.unlocked_modes
        fatigue_unlocked = "fatigue" in self.GAME.unlocked_modes
        if SHARED_DATA.god_mode:
            fire_unlocked = True
            reputation_unlocked = True
            health_unlocked = True
            fatigue_unlocked = True

        ### Main information card ###

        self.main_info_card = CharacterWithMainInfoFireLayout(
            image_source=self.athlete.image,
            main_sport=self.athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
            salary=self.athlete.salary,
            age=TEXT.general["age"].replace("@", str(self.athlete.age)),
            reputation=TEXT.general["reputation"].replace(
                "@", TEXT.format_followers(self.athlete.reputation) if reputation_unlocked else UNKNOWN_VALUE),
            fatigue_text=TEXT.general["fatigue"] if fatigue_unlocked else
            self.my_text["fatigue"].replace("@", UNKNOWN_VALUE),
            fatigue=self.athlete.fatigue if fatigue_unlocked else UNKNOWN_FATIGUE,
            health=get_health_string(athlete=self.athlete) if health_unlocked else
            self.my_text["health"].replace("@", UNKNOWN_VALUE),
            font_ratio=self.font_ratio,
            fire_text=self.my_text["fire"],
            is_hurt=self.athlete.is_hurt,
            fire_athlete_function=self.ask_fire_athlete,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=(MARGIN*3+BUTTON_HEIGHT+CHARACTER_HEIGHT) * self.font_ratio,
            fire_unlocked=fire_unlocked
        )
        scrollview_layout.add_widget(self.main_info_card)

        ### Schedule ###

        if self.can_plan():
            scrollview_layout.add_widget(create_button_row(
                font_ratio=self.font_ratio,
                list_buttons=[{
                    "text": self.my_text["plan"],
                    "release_function": self.go_to_schedule}]))

        ### Trait ###

        # The first athlete does not have any trait before they are introduced
        if self.athlete.trait != "":
            trait_card = StackCard(
                font_ratio=self.font_ratio,
                background_color=COLORS.card_in_card,
                spacing=3*self.font_ratio)
            trait_card.add_widget(AutoLabel(
                text=self.my_text["trait"] + TEXT.colon + TEXT.traits[self.athlete.trait]["name"],
                font_ratio=self.font_ratio,
                label_font=PATH_TITLE_FONT,
                label_size=FONTS_SIZES.button))
            trait_card.add_widget(AutoLabel(
                text=TEXT.traits[self.athlete.trait]["description"],
                font_ratio=self.font_ratio,
                color=COLORS.gray_text))
            scrollview_layout.add_widget(trait_card)

        ### Physical potential ###

        self.potential_card = None
        potential_text = get_potential_text(
            GAME=self.GAME, athlete=self.athlete, mode="name")
        if potential_text != "":
            self.potential_card = StackCard(
                font_ratio=self.font_ratio,
                background_color=COLORS.card_in_card)
            self.potential_card.add_widget(LabelWithTutorial(
                text=potential_text,
                font_ratio=self.font_ratio,
                font_size=FONTS_SIZES.button,
                text_font_name=PATH_TITLE_FONT,
                size_hint=(1, None),
                height=LABEL_HEIGHT * self.font_ratio,
                release_function=self.show_potential_details))
            scrollview_layout.add_widget(self.potential_card)

        ### Skills ###

        height, athlete_skills = self.get_information_skills_card()

        self.skills_card = SkillsCard(
            font_ratio=self.font_ratio,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=height,
            skills_dict=athlete_skills,
            main_sport=self.athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
            is_folded=self.skills_folded
        )
        scrollview_layout.add_widget(self.skills_card)

        ### Medals ###

        athlete_medals = self.GAME.get_medals_from_athlete(
                athlete_id=self.athlete.id)

        # Display the medals card only if the athlete has some
        if athlete_medals != []:
            height, athlete_medals = self.get_information_medals_card()
            
            self.medals_card = MedalsCard(
                font_ratio=self.font_ratio,
                size_hint=(SCROLLVIEW_WIDTH, None),
                height=height,
                medals_list=athlete_medals,
                is_folded=self.medals_folded
            )
            scrollview_layout.add_widget(self.medals_card)

        else:
            self.medals_card = None

    def can_plan(self) -> bool:
        return "planification" in self.GAME.unlocked_modes and \
            self.GAME.get_main_action() == "plan" and self.athlete in self.GAME.team

    def go_to_schedule(self) -> None:
        if self.check_waiting_character():
            return
        kwargs = {"athlete": self.athlete}
        self.go_to_next_screen(
            screen_name="schedule", current_dict_kwargs=kwargs, next_dict_kwargs=kwargs)

    def ask_fire_athlete(self):
        # The team would be empty
        if self.GAME.number_athletes <= 1:
            self.create_message_popup(code="last_athlete")
            return
        self.create_yes_no_popup(
            code="fire_athlete",
            confirm_function=self.fire_athlete
        )

    def fire_athlete(self):
        self.GAME.fire_athlete(athlete_id=self.athlete.id)
        USER_DATA.save_changes()
        self.go_backwards()

    def ask_redraw(self, widget):
        if widget == self.medals_card:
            self.medals_folded = not self.medals_folded
            self.update_medals_card()
        elif widget == self.skills_card:
            self.skills_folded = not self.skills_folded
            self.update_skills_card()
