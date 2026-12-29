"""
Module to create the schedule screen.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.core.window import Window
from kivy.properties import (
    StringProperty,
    NumericProperty,
    ListProperty,
    BooleanProperty
)

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    CharacterSkillsLayout,
    OlympePlanificationPopup
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_SPEND_MONEY_RIGHT,
    USER_DATA
)
from tools.graphics import (
    MAX_POPUP_HEIGHT,
    SCROLLVIEW_WIDTH,
    SKILL_HEIGHT
)
from tools.data_structures import (
    Athlete,
    Activity,
    ACTIVITIES
)
from tools.olympe import (
    get_activity_name_or_description,
    get_injury_label,
    get_list_full_activity_ids,
    get_reputation_label
)
from tools.plannings import (
    MAX_PLANNING_TEMPLATES,
    are_templates_full,
    can_save_template,
    save_template
)

#################
### Constants ###
#################

# Height of the popup to choose an activity
PLANNING_POPUP_HEIGHT = 600

#################
### Functions ###
#################


def split_label(label: str) -> str:
    """
    Display the value of a label on a second line.
    """
    name, value = label.split(":", maxsplit=1)
    return name.strip() + "\n" + value.strip()

#############
### Class ###
#############


class ScheduleScreen(OlympeScreen):
    """
    Class to manage the schedule screen of the game (for one athlete).
    """

    dict_type_screen = {
        SCREEN_BACK_ARROW : "backwards",
        SCREEN_SPEND_MONEY_RIGHT : True
    }
    athlete: Athlete
    validate_label = StringProperty()
    save_label = StringProperty()
    has_other_athletes = BooleanProperty(False)
    header_text = StringProperty()
    spent_coins = NumericProperty()
    athlete_money_gain = NumericProperty()
    progression_label = StringProperty()
    change_text = StringProperty()
    fatigue_label = StringProperty()
    current_fatigue = NumericProperty(0)
    new_fatigue = NumericProperty(0)
    injury_label = StringProperty()
    reputation_label = StringProperty()
    activities_ids_list = ListProperty([])
    list_months = ListProperty(["", "", ""])

    fatigue_unlocked = BooleanProperty(False)
    templates_unlocked = BooleanProperty(False)
    injury_risk_unlocked = BooleanProperty(False)
    reputation_unlocked = BooleanProperty(False)

    def reload_kwargs(self, dict_kwargs):
        self.athlete = dict_kwargs["athlete"]
        self.header_text = self.athlete.full_name

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.schedule
        self.validate_label = my_text["back"]
        self.save_label = my_text["save_template"]
        self.has_other_athletes = self.GAME.number_athletes > 1
        self.templates_unlocked = "planning_templates" in self.GAME.unlocked_modes
        self.progression_label = my_text["progression"]
        self.change_text = my_text["change"]
        self.list_months = TEXT.get_months(trimester=self.GAME.trimester, is_short=True)

    def reload_info(self):
        # Money
        self.spent_coins = - self.GAME.get_trimester_gained_total_money()
        self.athlete_money_gain = self.athlete.get_trimester_gained_money()

        virtual_state = self.athlete.get_virtual_state_after_planning()
        self.fatigue_label = TEXT.general["fatigue"]
        self.current_fatigue = self.athlete.fatigue
        self.new_fatigue = virtual_state["fatigue"]
        self.injury_label = split_label(get_injury_label(
            athlete=self.athlete,
            fatigue=virtual_state["fatigue"],
            injury_risk=virtual_state["injury_risk"]))
        self.reputation_label = split_label(get_reputation_label(
            self.athlete.reputation,
            self.athlete.get_virtual_reputation(list_activities=self.athlete.current_planning)))

        ### Stats ###

        athlete_skills = self.athlete.get_skills(
            main_sport=self.athlete.get_main_sport(list_sports=self.GAME.unlocked_sports))

        # Reset scrollview
        self.ids.stats_scrollview_layout.reset_scrollview()
        # Fill scrollview
        self.fill_stats_scrollview(athlete_skills=athlete_skills)

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)

        self.fatigue_unlocked = "fatigue" in self.GAME.unlocked_modes
        self.injury_risk_unlocked = "injury" in self.GAME.unlocked_modes
        self.reputation_unlocked = "reputation" in self.GAME.unlocked_modes

        self.bind(activities_ids_list=self.update_activities_label)
        self.activities_ids_list = list(self.athlete.current_planning)
        self.reload_info()

    def update_activities_label(self, *args):
        self.ids.first_activity.text = get_activity_name_or_description(self.activities_ids_list[0])
        self.ids.second_activity.text = get_activity_name_or_description(self.activities_ids_list[1])
        self.ids.third_activity.text = get_activity_name_or_description(self.activities_ids_list[2])

    def fill_stats_scrollview(self, athlete_skills):
        scrollview_layout = self.ids.stats_scrollview_layout

        total_height = self.font_ratio * (
            SKILL_HEIGHT * len(athlete_skills)
        )

        # Compute the progress at the end of the trimester
        virtual_state = self.athlete.get_virtual_state_after_planning()
        gain_skills_dict = {}
        for type_skill in ["stats", "sports"]:
            for skill, dict_skill in getattr(self.athlete, type_skill).items():
                gain = virtual_state[type_skill].get(
                    skill, dict_skill["points"]) - dict_skill["points"]
                if gain != 0:
                    gain_skills_dict[skill] = gain

        skills_layout = CharacterSkillsLayout(
            skills_dict=athlete_skills,
            main_sport=self.athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
            gain_skills_dict=gain_skills_dict,
            font_ratio=self.font_ratio,
            pos_hint={"x": 0.05},
            size_hint=(0.9, None),
            height=total_height,
            show_level_up=True
        )

        scrollview_layout.add_widget(skills_layout)

    def change_first_activity(self):
        self.open_planning_popup(0)

    def change_second_activity(self):
        self.open_planning_popup(1)

    def change_third_activity(self):
        self.open_planning_popup(2)

    def open_planning_popup(self, number_activity: int):
        current_activity: Activity = ACTIVITIES[self.athlete.current_planning[number_activity]]
        current_activity_id = current_activity.id

        # Keep only the activities that the athlete can perform
        list_full_ids_activities = get_list_full_activity_ids(
            list_activities=self.GAME.unlocked_activities,
            list_sports=list(self.athlete.sports),
            athlete=self.athlete,
            unlocked_sports=self.GAME.unlocked_sports
        )
        # Only one athlete represents Elysia in each competition, during the season
        list_full_ids_activities = [
            activity_id for activity_id in list_full_ids_activities
            if self.GAME.is_activity_open(
                activity_id=activity_id, athlete=self.athlete)]
        if current_activity_id not in list_full_ids_activities:
            list_full_ids_activities.append(current_activity_id)

        list_categories = [
            category for category in TEXT.activity_categories
            if any(ACTIVITIES[activity_id].category == category
                   for activity_id in list_full_ids_activities)]

        month = TEXT.get_months(trimester=self.GAME.trimester)[number_activity]

        popup = OlympePlanificationPopup(
            title=f"{self.athlete.first_name} - {month}",
            popup_size_hint=(
                SCROLLVIEW_WIDTH, min(
                    PLANNING_POPUP_HEIGHT * self.font_ratio / Window.height,
                    MAX_POPUP_HEIGHT)),
            GAME=self.GAME,
            athlete=self.athlete,
            font_ratio=self.font_ratio,
            confirm_function=self.change_activity,
            number_activity=number_activity,
            list_categories=list_categories,
            selected_category=current_activity.category,
            all_unlocked_activities=list_full_ids_activities,
            selected_activity=current_activity_id
        )
        popup.open()

    def change_activity(self, number_activity: int, activity_chosen: str):
        # Save the new activity
        self.athlete.change_activity(
            position=number_activity, activity_id=activity_chosen)
        self.activities_ids_list = list(self.athlete.current_planning)
        USER_DATA.save_changes()

        # Change the display of the consequences of this new activity
        self.reload_info()

    ### Other athletes ###

    def go_to_athlete(self, offset: int) -> None:
        """
        Display the schedule of the next or of the previous athlete of the team.
        """
        index = self.GAME.team.index(self.athlete) + offset
        self.athlete = self.GAME.team[index % len(self.GAME.team)]
        self.header_text = self.athlete.full_name
        self.activities_ids_list = list(self.athlete.current_planning)
        self.update_activities_label()
        self.reload_info()

    def go_to_previous_athlete(self):
        self.go_to_athlete(offset=-1)

    def go_to_next_athlete(self):
        self.go_to_athlete(offset=1)

    def save_planning(self) -> None:
        """
        Save the schedule as a template, to give it to other athletes.
        """
        planning = self.athlete.current_planning
        is_new = can_save_template(GAME=self.GAME, planning=planning)
        if is_new and are_templates_full(GAME=self.GAME):
            self.create_message_popup(
                title=TEXT.plannings["full_title"],
                text=TEXT.plannings["full_text"].replace("@", str(MAX_PLANNING_TEMPLATES)))
            return
        if is_new:
            save_template(GAME=self.GAME, planning=planning)
            USER_DATA.save_changes()
        self.create_message_popup(
            title=TEXT.plannings["saved" if is_new else "title"],
            text=TEXT.plannings["save_text" if is_new else "already_saved"])

    def validate_planning(self):
        self.go_to_next_screen(
            screen_name="planification",
            current_dict_kwargs={"athlete": self.athlete}
        )
