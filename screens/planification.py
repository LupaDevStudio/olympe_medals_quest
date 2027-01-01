"""
Module to create the planification screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    StringProperty,
    NumericProperty
)

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    CalendarAnimation,
    ChoiceCard,
    OlympeScreen,
    PlanificationCard,
    SegmentedControl
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_SPEND_MONEY_RIGHT,
    USER_DATA
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES,
    SCROLLVIEW_WIDTH,
    BIG_HEADER_HEIGHT,
    CHARACTER_HEIGHT,
    HEADER_HEIGHT,
    SKILL_HEIGHT,
    STATE_ROW_HEIGHT,
    MARGIN
)
from tools.data_structures import (
    MIN_FATIGUE_TIRED_PORTRAIT,
    Athlete
)
from tools.navigation import (
    get_character_name,
    get_waiting_character,
    must_choose_sport
)
from tools.olympe import (
    convert_ratio_to_percentage,
    launch_new_phase
)
from tools.plannings import (
    GROUPS,
    apply_template,
    get_athletes_from_group,
    get_group_templates,
    get_gain_from_planning,
    get_planning_from_template,
    get_template_text,
)

#################
### Constants ###
#################

# Problems displayed before the validation
MAX_WARNINGS = 5

#############
### Class ###
#############


class PlanificationScreen(OlympeScreen):
    """
    Class to manage the planification screen of the game.
    """

    dict_type_screen = {
        SCREEN_BACK_ARROW : "game",
        SCREEN_SPEND_MONEY_RIGHT : True
    }
    validate_label = StringProperty()
    templates_label = StringProperty()
    templates_unlocked = BooleanProperty(False)
    spent_coins = NumericProperty()
    header_text = StringProperty()
    folded_dict = {}

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.planification
        self.validate_label = my_text["validate"]
        self.templates_label = TEXT.plannings["button"]
        self.templates_unlocked = "planning_templates" in self.GAME.unlocked_modes
        self.header_text = my_text["planification"]

    def get_information_planification_card(self, athlete: Athlete):

        # The fatigue and the injury risk are displayed once the user knows them
        state_height = STATE_ROW_HEIGHT if "fatigue" in self.GAME.unlocked_modes else 0
        if self.folded_dict[athlete.id][0]:
            height = self.font_ratio * (BIG_HEADER_HEIGHT + state_height)

        else:
            height = self.font_ratio * (
                HEADER_HEIGHT + CHARACTER_HEIGHT + SKILL_HEIGHT + 3*MARGIN + state_height)

        return height

    def update_planification_card(self, athlete: Athlete):

        height = self.get_information_planification_card(athlete=athlete)

        self.folded_dict[athlete.id][1].height = height
        self.folded_dict[athlete.id][1].is_folded = self.folded_dict[athlete.id][0]

    def fill_scrollview(self):
        self.spent_coins = - self.GAME.get_trimester_gained_total_money()

        def create_athlete_card(athlete: Athlete) -> PlanificationCard:

            if athlete.id not in self.folded_dict:
                self.folded_dict[athlete.id] = [False, None]

            height = self.get_information_planification_card(athlete=athlete)

            athlete_card = PlanificationCard(
                font_ratio=self.font_ratio,
                size_hint=(SCROLLVIEW_WIDTH, None),
                height=height,
                is_folded=self.folded_dict[athlete.id][0],
                athlete=athlete,
                main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                planification_unlocked="planification" in self.GAME.unlocked_modes,
                fatigue_unlocked="fatigue" in self.GAME.unlocked_modes,
                injury_unlocked="injury" in self.GAME.unlocked_modes,
                trimester=self.GAME.trimester,
                planification_release_function=partial(self.open_schedule_screen, athlete),
                image_release_function=partial(self.go_to_athlete, athlete)
            )

            self.folded_dict[athlete.id][1] = athlete_card
            return athlete_card

        self.fill_progressively(
            list_items=list(self.GAME.team), create_widget=create_athlete_card)

    def ask_redraw(self, widget):
        for athlete_id in self.folded_dict:
            if widget == self.folded_dict[athlete_id][1]:
                self.folded_dict[athlete_id][0] = not self.folded_dict[athlete_id][0]
                athlete: Athlete = self.GAME.get_athlete_from_id(athlete_id=athlete_id)
                self.update_planification_card(athlete=athlete)
                break
        
    def open_schedule_screen(self, athlete: Athlete):
        self.go_to_next_screen(
            screen_name="schedule",
            next_dict_kwargs={"athlete": athlete}
        )

    def go_to_athlete(self, athlete: Athlete) -> None:
        self.go_to_next_screen(screen_name="athlete", next_dict_kwargs={"athlete": athlete})

    def on_leave(self, *args):
        super().on_leave(*args)
        # Only remember which cards are folded
        for value in self.folded_dict.values():
            value[1] = None

    def rebuild_cards(self) -> None:
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    ### Templates ###

    def open_templates_popup(self) -> None:
        """
        Give the same type of planning to several athletes in one time.
        """
        # Begin with a group which contains athletes
        self.selected_group = next(
            (group for group in GROUPS if get_athletes_from_group(GAME=self.GAME, group=group)),
            GROUPS[0])
        self.template_cards = {}
        self.preview_label = AutoLabel(font_ratio=self.font_ratio, color=COLORS.gold)

        self.templates_popup = self.create_content_popup(
            title=TEXT.plannings["title"],
            list_widgets=[
                AutoLabel(text=TEXT.plannings["group"], font_ratio=self.font_ratio),
                SegmentedControl(
                    font_ratio=self.font_ratio,
                    font_size_buttons=FONTS_SIZES.small_label,
                    options=[(group, TEXT.plannings["groups"][group]) for group in GROUPS],
                    selected_id=self.selected_group,
                    select_function=self.select_group),
                self.preview_label,
                AutoLabel(text=TEXT.plannings["template"], font_ratio=self.font_ratio)],
            cancel_button_text=TEXT.general["cancel"],
            confirm_button_text=TEXT.plannings["apply"],
            confirm_function=self.apply_selected_template)
        self.select_group(self.selected_group)

    def fill_template_cards(self) -> None:
        """
        Display the templates that the selected group can follow.
        """
        content_layout = self.templates_popup.ids.content_layout
        for template_card in self.template_cards.values():
            content_layout.remove_widget(template_card)

        self.templates_dict = {}
        for template in get_group_templates(GAME=self.GAME, group=self.selected_group):
            if isinstance(template, str):
                texts = TEXT.plannings["templates"][template]
                self.templates_dict[template] = (template, texts["name"], texts["description"])
            else:
                index = self.GAME.planning_templates.index(template)
                self.templates_dict[f"custom_{index}"] = (
                    template,
                    TEXT.plannings["custom"].replace("@", str(index + 1)),
                    get_template_text(template=template))

        self.template_cards = {
            template_id: ChoiceCard(
                font_ratio=self.font_ratio,
                title=name,
                subtitle=description,
                release_function=partial(self.select_template, template_id))
            for template_id, (_, name, description) in self.templates_dict.items()}
        for template_card in self.template_cards.values():
            content_layout.add_widget(template_card)

    def select_group(self, group: str) -> None:
        self.selected_group = group
        self.fill_template_cards()
        self.select_template(next(iter(self.templates_dict)))

    def select_template(self, template_id: str) -> None:
        self.selected_template = template_id
        for card_id, template_card in self.template_cards.items():
            template_card.is_selected = card_id == template_id
        self.update_preview()

    def update_preview(self) -> None:
        """
        Display the number of athletes concerned and the money of the activities.
        """
        template = self.templates_dict[self.selected_template][0]
        list_plannings = [
            (athlete, get_planning_from_template(
                GAME=self.GAME, athlete=athlete, template=template))
            for athlete in get_athletes_from_group(GAME=self.GAME, group=self.selected_group)]
        list_plannings = [
            (athlete, planning) for athlete, planning in list_plannings if planning is not None]
        # Nothing to do for an empty group
        self.templates_popup.can_confirm = list_plannings != []
        gain = sum(
            get_gain_from_planning(athlete=athlete, planning=planning)
            for athlete, planning in list_plannings)
        self.preview_label.text = TEXT.plannings["preview_gain" if gain >= 0 else "preview"].replace(
            "@", str(len(list_plannings))).replace("€", TEXT.format_number(abs(gain)))

    def apply_selected_template(self) -> None:
        list_athletes = get_athletes_from_group(GAME=self.GAME, group=self.selected_group)
        number_athletes = apply_template(
            GAME=self.GAME,
            list_athletes=list_athletes,
            template=self.templates_dict[self.selected_template][0])
        USER_DATA.save_changes()
        self.rebuild_cards()

        # The changes are already visible on the cards if everybody is concerned
        if number_athletes < len(list_athletes):
            self.create_message_popup(
                title=TEXT.plannings["title"],
                text=TEXT.replace_number(
                    TEXT.plannings["applied"], number=number_athletes).replace(
                    "€", str(len(list_athletes) - number_athletes)))

    ### Validation ###

    def get_warnings(self) -> list[str]:
        """
        List the bad consequences of the plannings that the user may have missed.
        """
        my_text = TEXT.planification
        list_warnings = []
        for athlete in self.GAME.team:
            if athlete.is_hurt:
                continue
            virtual_state = athlete.get_virtual_state_after_planning()
            if "injury" in self.GAME.unlocked_modes and \
                    athlete.is_injury_likely(
                        injury_risk=virtual_state["injury_risk"],
                        fatigue=virtual_state["fatigue"]):
                list_warnings.append(my_text["warning_injury"].replace(
                    "@", athlete.full_name).replace(
                    "€", convert_ratio_to_percentage(athlete.get_probability_injury(
                        injury_risk=virtual_state["injury_risk"],
                        fatigue=virtual_state["fatigue"]))))
            elif "fatigue" in self.GAME.unlocked_modes and \
                    virtual_state["fatigue"] >= MIN_FATIGUE_TIRED_PORTRAIT:
                list_warnings.append(my_text["warning_tired"].replace("@", athlete.full_name))

        final_money = self.GAME.money + self.GAME.get_trimester_gained_total_money()
        if final_money < 0:
            list_warnings.append(my_text["warning_debt"].replace(
                "@", TEXT.format_number(final_money)))
        return list_warnings

    def ask_validate_planning(self):
        # This screen can also be opened with the shortcuts, or from the profile of an athlete
        character_id = get_waiting_character(GAME=self.GAME)
        if character_id is not None:
            self.create_message_popup(
                title=TEXT.popup["waiting_character"]["title"],
                text=TEXT.popup["waiting_character"]["text"].replace(
                    "@", get_character_name(character_id=character_id)),
                confirm_function=partial(self.go_to_next_screen, screen_name="game"))
            return
        if must_choose_sport(GAME=self.GAME):
            self.create_message_popup(
                code="choose_sport",
                confirm_function=partial(self.go_to_next_screen, screen_name="sports_menu"))
            return

        # The team cannot get into debt to pay the activities
        price_activities = sum(
            athlete.get_trimester_price_activities() for athlete in self.GAME.team)
        if price_activities > max(self.GAME.money, 0):
            self.create_message_popup(code="not_enough_money")
            return

        # Ask a confirmation only if there is a problem
        list_warnings = self.get_warnings()
        if list_warnings == []:
            self.validate_planning()
            return
        if len(list_warnings) > MAX_WARNINGS:
            list_warnings = list_warnings[:MAX_WARNINGS] + ["..."]
        self.create_yes_no_popup(
            title=TEXT.planification["warning_title"],
            text="\n".join(list_warnings) + "\n\n" + TEXT.planification["warning_question"],
            confirm_function=self.validate_planning
        )

    def validate_planning(self):
        title = f"{TEXT.general['year']} {self.GAME.year} - " \
            f"{TEXT.general['trimester']} {self.GAME.trimester}"
        months = TEXT.get_months(trimester=self.GAME.trimester)
        first_month = 3 * (self.GAME.trimester - 1)
        launch_new_phase(GAME=self.GAME)

        # Show that the time goes by, before the news of the next trimester
        CalendarAnimation(
            title=title,
            months=months + TEXT.get_months(trimester=self.GAME.trimester)[:1],
            first_month=first_month,
            on_finish=partial(self.go_to_next_screen, screen_name="game"),
            font_ratio=self.font_ratio
        ).open()
