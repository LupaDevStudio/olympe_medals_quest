"""
Module to create popups for the game.
"""

##############
### Import ###
##############

### Kivy imports ###

from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.properties import (
    BooleanProperty,
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty,
    ListProperty
)

### Local imports ###

from tools.constants import (
    TEXT
)
from tools.graphics import (
    FONTS_SIZES,
    COLORS,
    SCROLLVIEW_WIDTH,
    HEADER_HEIGHT,
    LARGE_LINE_WIDTH,
    BUTTON_LINE_WIDTH,
    SUBTITLE_HEIGHT,
    LABEL_HEIGHT,
    MEDAL_HEIGHT,
    BIG_HEADER_HEIGHT,
    CHARACTER_HEIGHT,
    SKILL_HEIGHT,
    MARGIN,
    BUTTON_HEIGHT
)
from tools.path import (
    PATH_TITLE_FONT,
    PATH_TEXT_FONT,
    PATH_BACKGROUNDS
)
from tools.data_structures import (
    Athlete,
    Activity,
    Game,
    ACTIVITIES
)
from tools.olympe import (
    get_activity_effects_text,
    get_activity_name_or_description,
    group_activities,
    split_activity_name
)
from tools.competitions import (
    get_competition_text
)
from tools.sounds import play_effect
from lupa_libraries.custom_widgets import (
    OlympeCard,
    SeparationLine,
    CharacterSkillsLayout
)

#################
### Constants ###
#################

POPUP_PADDING = 12

###############
### Classes ###
###############


class OlympePopup(Popup):
    # Colors
    border_color = ColorProperty(COLORS.gold)

    popup_size_hint = ObjectProperty((SCROLLVIEW_WIDTH, 0.8))

    # Font
    font_color = ColorProperty(COLORS.white)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    title_font_name = StringProperty(PATH_TITLE_FONT)
    font_size = NumericProperty(FONTS_SIZES.subtitle)

    # Font ratio
    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # The default margin of Kivy depends on the density of the screen of the phone
        self.children[0].padding = POPUP_PADDING * self.font_ratio

        self.black_background = OlympeCard(
            font_ratio=self.font_ratio,
            header_mode=True,
            size_hint=(None, None),
            size=(self.popup_size_hint[0]*Window.size[0], self.popup_size_hint[1]*Window.size[1]),
            x=(1-self.popup_size_hint[0])/2*Window.size[0],
            y=(1-self.popup_size_hint[1])/2*Window.size[1],
            header_text=self.title,
            background_color=COLORS.popup,
            line_color=self.border_color
        )
        self.ids.popup_layout.add_widget(self.black_background, 100)

        buttons_separation_line = SeparationLine(
            font_ratio=self.font_ratio,
            size_hint=(None, None),
            width=self.popup_size_hint[0]*Window.size[0]-16*self.font_ratio,
            x=((1-self.popup_size_hint[0])/2)*Window.size[0]+8*self.font_ratio,
            y=(1-self.popup_size_hint[1])/2*Window.size[1]+(BUTTON_HEIGHT+2*MARGIN)*self.font_ratio,
            line_width=LARGE_LINE_WIDTH
        )
        self.ids.popup_layout.add_widget(buttons_separation_line)

    def on_open(self) -> None:
        play_effect("popup")

    def press_back(self) -> None:
        """
        Handle the back button of the phone, without confirming anything.
        """
        if hasattr(self, "cancel"):
            self.cancel()

class OlympeMessagePopup(OlympePopup):
    """
    Class to create a popup with a message and a confirm button.
    """

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    button_text = StringProperty()

    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["close"]

    def press_back(self):
        self.confirm()

    def confirm(self):
        self.dismiss()
        self.confirm_function()

class OlympeYesNoPopup(OlympePopup):
    """
    Class to create a popup with a message and two buttons.
    """

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    cancel_button_text = StringProperty()
    confirm_button_text = StringProperty()

    cancel_function = ObjectProperty(lambda: 1 + 1)
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.confirm_button_text = TEXT.popup["yes"]
        self.cancel_button_text = TEXT.popup["no"]

    def confirm(self):
        self.dismiss()
        self.confirm_function()

    def cancel(self):
        self.dismiss()
        self.cancel_function()

class OlympeSpinnerPopup(OlympePopup):
    """
    Class to create a popup with a message, a spinner and a confirm button.
    """

    ### Text options ###

    text = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    text_filling_ratio = NumericProperty(0.98)

    ### Spinner options ###

    default_value = StringProperty()
    values = ListProperty()

    ### Button options ###

    button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["validate"]

    def confirm(self):
        self.dismiss()
        self.confirm_function(self.ids.spinner.text)

class OlympePlanificationPopup(OlympePopup):
    """
    Class to create a popup for the planification.
    """

    GAME: Game = ObjectProperty()
    athlete: Athlete = ObjectProperty()

    ### Money options ###

    gain = NumericProperty(0)
    money_amount = NumericProperty(0)
    money_minus_mode = BooleanProperty(False)
    money_plus_mode = BooleanProperty(False)

    ### Texts options ###

    category_title = StringProperty()
    activity_title = StringProperty()
    font_size_text = StringProperty(FONTS_SIZES.label)
    take_all_trimester_text = StringProperty()
    effects_text = StringProperty()

    ### Spinners options ###

    code_default_category = StringProperty() # code of the default category
    default_category = StringProperty() # name of the default category
    code_values_category = ListProperty() # code values of the categories
    values_category = ListProperty() # name values of the categories

    all_unlocked_activities = ListProperty() # code of all unlocked activities
    code_default_activity = StringProperty() # code of the default activity
    default_activity = StringProperty() # name of the default activity
    values_activity = ListProperty() # name values of the activities
    activity_groups = ListProperty() # activities of the category, with their levels
    level_options = ListProperty() # ids and texts of the levels, empty if there is only one
    selected_activity = StringProperty() # code of the current activity

    create_message_popup_function = ObjectProperty(lambda : 1 + 1) # function to open a message popup like in the Olympe screen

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

        # Update the values of the spinners

        self.default_category = TEXT.activity_categories[self.code_default_category]["name"]
        self.values_category = []
        for id in self.code_values_category:
            self.values_category.append(TEXT.activity_categories[id]["name"])

        self.build_values_activity()
        self.default_activity = next(
            group["name"] for group in self.activity_groups
            if self.code_default_activity in [option[0] for option in group["options"]])
        self.selected_activity = self.code_default_activity
        self.update_levels()
        self.update_activity()

        # Update the money

        self.black_background.money_mode = True
        self.update_cost()

    def build_values_activity(self):
        """
        Gather the activities of the current category, whose levels are chosen below.
        """
        self.activity_groups = group_activities(list_full_ids=[
            activity_id for activity_id in self.all_unlocked_activities
            if ACTIVITIES[activity_id].category == self.code_default_category])
        self.values_activity = [group["name"] for group in self.activity_groups]

    def update_cost(self):
        self.money_amount = abs(self.gain)
        if self.gain > 0:
            self.money_minus_mode = False
            self.money_plus_mode = True
        elif self.gain < 0:
            self.money_minus_mode = True
            self.money_plus_mode = False
        else:
            self.money_minus_mode = False
            self.money_plus_mode = False

        self.black_background.money_amount = self.money_amount
        self.black_background.money_minus_mode = self.money_minus_mode
        self.black_background.money_plus_mode = self.money_plus_mode

    def open_details_category(self):
        category_index = self.values_category.index(self.ids.category_spinner.text)
        category_id: str = self.code_values_category[category_index]
        self.create_message_popup_function(
            title=TEXT.activity_categories[category_id]["name"],
            text=TEXT.activity_categories[category_id]["description"]
        )

    def open_details_activity(self):
        self.create_message_popup_function(
            title=get_activity_name_or_description(full_activity_id=self.selected_activity),
            text=get_activity_name_or_description(
                full_activity_id=self.selected_activity,
                mode="description")
        )

    def choose_category(self, category: str):
        # Get the default category
        category_index = self.values_category.index(category)
        self.code_default_category = self.code_values_category[category_index]

        # Update the spinner of activities
        self.build_values_activity()
        self.default_activity = self.values_activity[0]
        # The text does not change alone if this activity was already the default one
        self.ids.activity_spinner.text = self.default_activity
        self.choose_activity(activity=self.default_activity)

    def get_group(self) -> dict:
        """
        Get the group containing the current activity.
        """
        return next(
            group for group in self.activity_groups
            if self.selected_activity in [option[0] for option in group["options"]])

    def update_levels(self) -> None:
        options = self.get_group()["options"]
        self.level_options = options if len(options) > 1 else []

    def choose_activity(self, activity: str):
        """
        Choose an activity, with the same level as the previous one if it exists.
        """
        options = self.activity_groups[self.values_activity.index(activity)]["options"]
        _, previous_level = split_activity_name(full_activity_id=self.selected_activity)
        # Never display the new options with the previous activity
        self.level_options = []
        self.selected_activity = next(
            (activity_id for activity_id, level in options if level == previous_level),
            options[0][0])
        self.update_levels()
        self.update_activity()

    def choose_level(self, activity_id: str) -> None:
        self.selected_activity = activity_id
        self.update_activity()

    def update_activity(self) -> None:
        """
        Describe the current activity.
        """
        activity: Activity = ACTIVITIES[self.selected_activity]

        # Indicate if it lasts all trimester or not
        if activity.all_trimester:
            self.take_all_trimester_text = TEXT.schedule["take_all_trimester"]
        else:
            self.take_all_trimester_text = ""

        # Update the counter of money
        self.gain = activity.get_gain(
            athlete=self.athlete,
            activity_pos_in_planning=self.number_activity) - activity.price
        self.update_cost()

        # Show the effects of this activity
        self.effects_text = get_activity_effects_text(
            GAME=self.GAME,
            athlete=self.athlete,
            activity=activity,
            activity_pos_in_planning=self.number_activity) or TEXT.schedule["no_effect"]
        # The user knows the risks before the registration
        if activity.category == "competition":
            self.effects_text = get_competition_text(
                GAME=self.GAME, activity_id=activity.id, athlete=self.athlete) + \
                "\n\n" + self.effects_text

    def get_activity_chosen(self) -> str:
        return self.selected_activity

    def confirm(self):
        self.dismiss()
        self.confirm_function(self.number_activity, self.get_activity_chosen())

    def confirm_all(self):
        """
        Choose the same activity for the whole trimester.
        """
        activity_chosen = self.get_activity_chosen()
        self.dismiss()
        for number_activity in range(len(self.athlete.current_planning)):
            self.confirm_function(number_activity, activity_chosen)

    def cancel(self):
        self.dismiss()

class OlympeAthletePopup(OlympePopup):
    """
    Class to create a popup with an athlete card and a confirm button.
    """

    ### Athlete information ###

    title_skills = StringProperty()
    age = StringProperty()
    salary = NumericProperty()
    image = StringProperty()
    skills_dict = ObjectProperty({})
    gain_skills_dict = ObjectProperty({})
    # Number of lines, at least the ones of an athlete with only one sport
    number_skills = NumericProperty(6)

    ### Text options ###

    font_size_text = StringProperty(FONTS_SIZES.label)

    ### Button options ###

    button_text = StringProperty()
    confirm_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.button_text = TEXT.popup["close"]
        self.number_skills = max(len(self.skills_dict), 6)

        skills_card = CharacterSkillsLayout(
            font_ratio=self.font_ratio,
            skills_dict=self.skills_dict,
            gain_skills_dict=self.gain_skills_dict,
            # Space for the arrows of the new ranks
            show_level_up=self.gain_skills_dict != {},
            size_hint=(0.9, None),
            # The positions of the skills depend on this exact height
            height=SKILL_HEIGHT*len(self.skills_dict)*self.font_ratio,
            pos_hint={"center_x": 0.5},
            y=((1-self.popup_size_hint[1])/2)*Window.size[1]+8*self.font_ratio + self.ids.confirm_button.height + 5.5*MARGIN*self.font_ratio
        )
        self.ids.popup_layout.add_widget(skills_card)

    def confirm(self):
        self.dismiss()
        self.confirm_function()
