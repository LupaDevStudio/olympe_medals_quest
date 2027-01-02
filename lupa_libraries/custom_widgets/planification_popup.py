"""
Module to create the popup used to choose an activity of a planning.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial
import math
from typing import Callable

### Kivy imports ###

from kivy.properties import (
    ListProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty
)
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget

### Local imports ###

from lupa_libraries.custom_widgets.custom_scrollview import (
    CustomScrollview
)
from lupa_libraries.custom_widgets.olympe_panels import (
    AutoLabel,
    IconOption,
    OptionsGrid
)
from lupa_libraries.custom_widgets.olympe_popups import (
    OlympePopup
)
from tools.competitions import (
    get_competition_text
)
from tools.constants import (
    TEXT
)
from tools.data_structures import (
    ACTIVITIES,
    Activity,
    Athlete,
    Game
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.olympe import (
    get_activity_effects_text,
    get_activity_name_or_description,
    get_default_group,
    get_default_option,
    group_activities
)
from tools.path import (
    PATH_CATEGORIES_ICONS,
    PATH_SPORTS_ICONS,
    PATH_TITLE_FONT
)

#################
### Constants ###
#################

SPACING_ICONS = 6
# Buttons of the categories, which fill the width of the popup
CATEGORY_HEIGHT = 46
MAX_CATEGORIES_ROW = 4
MIN_COLUMNS_CATEGORIES = 3
# Buttons of the sports
NUMBER_VISIBLE_SPORTS = 5
MAX_SPORTS_ROW = 12

###############
### Classes ###
###############


class OlympePlanificationPopup(OlympePopup):
    """
    Popup to choose an activity, with all the possibilities displayed at once.
    """

    GAME: Game = ObjectProperty()
    athlete: Athlete = ObjectProperty()

    ### Money options ###

    gain = NumericProperty(0)

    ### Texts options ###

    activity_name = StringProperty()
    effects_text = StringProperty()
    description_text = StringProperty()

    ### Choices ###

    selected_category = StringProperty()
    list_categories = ListProperty()
    # Ids of all the activities available for the athlete
    all_unlocked_activities = ListProperty()
    selected_activity = StringProperty()
    # Activities of the category, with their levels
    activity_groups = ListProperty()

    ### Button options ###

    number_activity = NumericProperty()
    cancel_button_text = StringProperty()
    confirm_button_text = StringProperty()
    confirm_all_button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.confirm_button_text = TEXT.popup["validate"]
        self.cancel_button_text = TEXT.popup["cancel"]
        self.confirm_all_button_text = TEXT.schedule["three_times"]
        self.black_background.money_mode = True
        # Buttons of the current choices, by id of category and by name of group
        self.category_buttons: dict[str, Widget] = {}
        self.activity_buttons: dict[str, Widget] = {}
        # The position in the list of the sports is lost with another category
        self.displayed_category = ""

        self.build_groups()
        self.update_activity()
        self.build_choices()
        # The size of the icons depends on the size of the popup
        self.bind(width=self.build_choices)

    ### Choices ###

    def build_groups(self) -> None:
        """
        Gather the activities of the current category, whose levels are chosen below.
        """
        self.activity_groups = group_activities(list_full_ids=[
            activity_id for activity_id in self.all_unlocked_activities
            if ACTIVITIES[activity_id].category == self.selected_category])

    def get_group(self) -> dict:
        """
        Get the group containing the current activity.
        """
        return next(
            group for group in self.activity_groups
            if self.selected_activity in [option[0] for option in group["options"]])

    def choose_category(self, category: str) -> None:
        """
        Display the activities of a category, with the most useful one for the athlete.
        """
        self.selected_category = category
        self.build_groups()
        self.choose_group(group=get_default_group(
            GAME=self.GAME, athlete=self.athlete, list_groups=self.activity_groups))

    def choose_group(self, group: dict) -> None:
        """
        Choose an activity, with its most useful level.
        """
        self.choose_activity(activity_id=get_default_option(
            athlete=self.athlete, group=group, activity_pos_in_planning=self.number_activity))

    def choose_group_from_name(self, name: str) -> None:
        self.choose_group(
            group=next(group for group in self.activity_groups if group["name"] == name))

    def choose_activity(self, activity_id: str) -> None:
        self.selected_activity = activity_id
        self.update_activity()
        self.build_choices()

    ### Display ###

    def create_buttons(self, dict_icons: dict[str, str], selected_id: str, release_function: Callable, size: tuple[float, float]) -> dict[str, IconOption]:
        """
        Create the buttons of several options.

        Parameters
        ----------
        dict_icons : dict[str, str]
            Path of the icon of each option.
        selected_id : str
            Option currently selected.
        release_function : Callable
            Function called with the id of the option.
        size : tuple[float, float]
            Size of each button.

        Returns
        -------
        dict[str, IconOption]
            Button of each option.
        """
        return {
            option_id: IconOption(
                font_ratio=self.font_ratio,
                size_hint=(None, None),
                size=size,
                icon_source=icon_source,
                is_selected=option_id == selected_id,
                release_function=partial(release_function, option_id))
            for option_id, icon_source in dict_icons.items()}

    def create_categories_grid(self) -> GridLayout:
        """
        Create the buttons of the categories, on two rows if they are numerous.
        """
        number_categories = len(self.list_categories)
        number_rows = 1 if number_categories <= MAX_CATEGORIES_ROW else 2
        number_columns = max(
            math.ceil(number_categories / number_rows), MIN_COLUMNS_CATEGORIES)
        spacing, height = SPACING_ICONS * self.font_ratio, CATEGORY_HEIGHT * self.font_ratio
        width = (self.ids.choices_layout.width + spacing) / number_columns - spacing
        self.category_buttons = self.create_buttons(
            dict_icons={
                category: PATH_CATEGORIES_ICONS + category + ".png"
                for category in self.list_categories},
            selected_id=self.selected_category,
            release_function=self.choose_category,
            size=(width, height))
        grid = GridLayout(
            cols=number_columns, spacing=spacing, size_hint=(1, None),
            height=number_rows * (height + spacing) - spacing)
        for button in self.category_buttons.values():
            grid.add_widget(button)
        return grid

    def create_sports_list(self, selected_name: str, scroll_x: float) -> CustomScrollview:
        """
        Create the buttons of the sports, in a list which can be scrolled horizontally.

        Parameters
        ----------
        selected_name : str
            Name of the current activity.
        scroll_x : float
            Position of the list, kept when the user chooses another sport.

        Returns
        -------
        CustomScrollview
            List to display.
        """
        # All the sports that can be learned are too numerous for a single row
        number_rows = 1 if len(self.activity_groups) <= MAX_SPORTS_ROW else 2
        can_scroll = math.ceil(len(self.activity_groups) / number_rows) > NUMBER_VISIBLE_SPORTS
        spacing = SPACING_ICONS * self.font_ratio
        # A part of the next sport is visible if there are others
        size = (self.ids.choices_layout.width + spacing) / (
            NUMBER_VISIBLE_SPORTS + 0.5 * can_scroll) - spacing
        self.activity_buttons = self.create_buttons(
            dict_icons={
                group["name"]: PATH_SPORTS_ICONS + group["sport_id"] + ".png"
                for group in self.activity_groups},
            selected_id=selected_name,
            release_function=self.choose_group_from_name,
            size=(size, size))
        grid = GridLayout(
            rows=number_rows, orientation="tb-lr", spacing=spacing, size_hint=(None, None),
            height=number_rows * (size + spacing) - spacing)
        grid.bind(minimum_width=grid.setter("width"))
        for button in self.activity_buttons.values():
            grid.add_widget(button)
        scrollview = CustomScrollview(
            size_hint=(1, None),
            # Space for the bar below the buttons
            height=grid.height + 1.5*spacing*can_scroll,
            do_scroll_x=can_scroll, do_scroll_y=False,
            bar_width=3*self.font_ratio, bar_color=COLORS.blue_olympe,
            bar_inactive_color=COLORS.blue_pressed_olympe, scroll_x=scroll_x)
        grid.pos_hint = {"top": 1}
        scrollview.add_widget(grid)
        return scrollview

    def build_choices(self, *args) -> None:
        """
        Display the categories, the activities of the current one and their levels.
        """
        layout = self.ids.choices_layout
        # The position in the list of the sports is kept
        scroll_x = next(
            (widget.scroll_x for widget in layout.children
             if isinstance(widget, CustomScrollview)), 0) \
            if self.displayed_category == self.selected_category else 0
        self.displayed_category = self.selected_category
        layout.clear_widgets()

        layout.add_widget(self.create_categories_grid())
        layout.add_widget(AutoLabel(
            text=TEXT.activity_categories[self.selected_category]["name"],
            font_ratio=self.font_ratio,
            label_size=FONTS_SIZES.label,
            label_font=PATH_TITLE_FONT,
            halign="center"))

        group = self.get_group()
        if all(other_group["sport_id"] != "" for other_group in self.activity_groups):
            layout.add_widget(
                self.create_sports_list(selected_name=group["name"], scroll_x=scroll_x))
        else:
            grid = OptionsGrid(
                font_ratio=self.font_ratio,
                options=[
                    (other_group["name"], other_group["name"])
                    for other_group in self.activity_groups],
                selected_id=group["name"],
                select_function=self.choose_group_from_name)
            layout.add_widget(grid)
            self.activity_buttons = {
                option.text: option for option in grid.walk(restrict=True)
                if getattr(option, "text", "") != ""}

        # Levels of the activity, or types of competitions
        if len(group["options"]) > 1:
            layout.add_widget(OptionsGrid(
                font_ratio=self.font_ratio,
                options=group["options"],
                selected_id=self.selected_activity,
                select_function=self.choose_activity))

    def update_activity(self) -> None:
        """
        Describe the current activity.
        """
        activity: Activity = ACTIVITIES[self.selected_activity]
        self.activity_name = get_activity_name_or_description(
            full_activity_id=self.selected_activity)
        self.description_text = get_activity_name_or_description(
            full_activity_id=self.selected_activity, mode="description")

        self.gain = activity.get_gain(
            athlete=self.athlete,
            activity_pos_in_planning=self.number_activity) - activity.price
        self.black_background.money_amount = abs(self.gain)
        self.black_background.money_minus_mode = self.gain < 0
        self.black_background.money_plus_mode = self.gain > 0

        list_texts = []
        if activity.all_trimester:
            list_texts.append(TEXT.schedule["take_all_trimester"])
        # The user knows the risks before the registration
        if activity.category == "competition":
            list_texts.append(get_competition_text(
                GAME=self.GAME, activity_id=activity.id, athlete=self.athlete))
        list_texts.append(get_activity_effects_text(
            GAME=self.GAME,
            athlete=self.athlete,
            activity=activity,
            activity_pos_in_planning=self.number_activity) or TEXT.schedule["no_effect"])
        self.effects_text = "\n\n".join(list_texts)
        self.ids.description_scrollview.scroll_y = 1

    ### Buttons ###

    def confirm(self) -> None:
        if not self.close():
            return
        self.confirm_function(self.number_activity, self.selected_activity)

    def confirm_all(self) -> None:
        """
        Choose the same activity for the whole trimester.
        """
        if not self.close():
            return
        for number_activity in range(len(self.athlete.current_planning)):
            self.confirm_function(number_activity, self.selected_activity)

    def cancel(self) -> None:
        if not self.close():
            return
