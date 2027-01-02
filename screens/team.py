"""
Module to create the team screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    ListProperty,
    StringProperty
)
from kivy.core.window import Window
from kivy.uix.widget import Widget

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    CharacterInfoButton,
    CharacterNameButton
)
from lupa_libraries.custom_widgets.fatigue_bar import UNKNOWN_FATIGUE
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON
)
from tools.graphics import (
    SCROLLVIEW_WIDTH,
    BIG_HEADER_HEIGHT,
    SKILL_HEIGHT,
    INFORMATION_HEIGHT,
    MARGIN
)
from tools.data_structures import (
    Athlete
)
from tools.olympe import (
    get_potential_text
)
from tools.sorting import (
    MIN_ATHLETES_TO_SORT,
    sort_athletes
)

#############
### Class ###
#############


class TeamScreen(OlympeScreen):
    """
    Class to manage the team screen of the game.
    """

    navigation_id = "team"
    list_tabs = ["team", "recruit", "activities_menu"]
    dict_type_screen = {
        SCREEN_TITLE_ICON : "team",
        SCREEN_BACK_ARROW : "game",
        SCREEN_MONEY_RIGHT : True
    }
    team_title = StringProperty()
    grid_view = BooleanProperty(False) # detailed view by default
    sort_label = StringProperty()
    sort_values = ListProperty([])
    sort_text = StringProperty()
    sort_key = StringProperty("level")
    can_sort = BooleanProperty(False)

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.team

        self.can_sort = self.GAME.number_athletes >= MIN_ATHLETES_TO_SORT
        self.sort_label = my_text["sort_by"]
        dict_sorts = self.get_sorts()
        # This sort may come from another game
        if self.sort_key not in dict_sorts:
            self.sort_key = "level"
        self.sort_values = list(dict_sorts.values())
        self.sort_text = my_text["sort"][self.sort_key]

        number_athletes_current = self.GAME.number_athletes
        self.team_title = str(number_athletes_current) + " / " + str(
            self.GAME.max_athletes) + my_text["athletes"]

    def get_sorts(self) -> dict[str, str]:
        """
        Get the text of each possible sort. The reputation and the fatigue are introduced
        during the story.
        """
        return {
            sort_key: text for sort_key, text in TEXT.team["sort"].items()
            if sort_key not in ("reputation", "fatigue") or sort_key in self.GAME.unlocked_modes}

    def sort_athletes(self, sort_text: str) -> None:
        """
        Change the order of the athletes, from the text chosen in the list.
        """
        self.sort_key = next(
            key for key, text in TEXT.team["sort"].items() if text == sort_text)
        self.sort_text = sort_text
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def get_information(self, athlete: Athlete) -> str:
        """
        Get the line summarizing the state and the trait of an athlete.
        """
        list_information = []
        # The first athlete does not have any trait before they are introduced
        if athlete.trait != "":
            list_information.append(TEXT.traits[athlete.trait]["name"])
        # Display the value used to sort the athletes
        if self.sort_key == "reputation":
            list_information.append(
                TEXT.general["reputation"].replace("@", TEXT.format_followers(athlete.reputation)))
        else:
            list_information.append(
                TEXT.general["salary"] +
                TEXT.add_currency(TEXT.format_short_money(athlete.salary)))
        if athlete.is_hurt:
            list_information.insert(0, TEXT.team["available_in"])
        information = "  -  ".join(list_information)

        # The effects of the age are on their own line
        if athlete.get_physical_potential() < 1:
            potential_text = get_potential_text(GAME=self.GAME, athlete=athlete, mode="name")
            if potential_text != "":
                information += "\n" + potential_text
        return information

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        def create_athlete_button(athlete: Athlete) -> Widget:

            # Display the characters in a grid
            if self.grid_view:
                width = (Window.size[0]*SCROLLVIEW_WIDTH - \
                    2*scrollview_layout.spacing[0] - \
                    2*scrollview_layout.padding[0]) / 3
                athlete_button = CharacterNameButton(
                    image_source=athlete.image,
                    main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                    icon_mode=athlete.is_hurt,
                    character_name=athlete.first_name,
                    size_hint=(None, None),
                    height=width,
                    width=width,
                    font_ratio=self.font_ratio,
                    release_function=partial(self.go_to_athlete, athlete)
                )

            # Display the characters in a list
            else:
                skills_dict = athlete.get_best_sports()
                information = self.get_information(athlete=athlete)
                # The time of absence is more important than the fatigue
                has_fatigue = "fatigue" in self.GAME.unlocked_modes and not athlete.is_hurt
                number_lines = 1 + information.count("\n") + has_fatigue
                height = self.font_ratio * (
                    BIG_HEADER_HEIGHT + len(skills_dict) * SKILL_HEIGHT + MARGIN*2 +
                    number_lines * INFORMATION_HEIGHT)

                athlete_button = CharacterInfoButton(
                    image_source=athlete.image,
                    main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                    image_release_function=partial(self.go_to_athlete, athlete),
                    is_hurt=athlete.is_hurt,
                    title_card=athlete.first_name + "\n" + athlete.name,
                    salary=athlete.salary,
                    information=information,
                    fatigue_name=TEXT.general["fatigue"],
                    fatigue=athlete.fatigue if has_fatigue else UNKNOWN_FATIGUE,
                    skills_dict=skills_dict,
                    font_ratio=self.font_ratio,
                    size_hint=(0.9, None),
                    height=height,
                    arrow_mode=True,
                    release_function=partial(self.go_to_athlete, athlete)
                )
            
            return athlete_button

        self.fill_progressively(
            list_items=sort_athletes(
                list_athletes=self.GAME.team, order=self.sort_key,
                list_sports=self.GAME.unlocked_sports),
            create_widget=create_athlete_button)

    def change_view_mode(self):
        self.grid_view = not self.grid_view

        # Reset scrollview
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def go_to_athlete(self, athlete: Athlete):
        self.go_to_next_screen(
            screen_name="athlete",
            next_dict_kwargs={"athlete": athlete}
        )
