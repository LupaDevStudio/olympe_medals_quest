"""
Module to create the competition inscriptions screen.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    StringProperty,
    NumericProperty,
    ListProperty
)
from kivy.uix.image import Image

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    CharacterButtonWithIcon,
    FramedImage,
    OlympeScreen,
    RowLayout,
    StackCard,
    SportLabelButton,
    create_information_label,
    CompleteInscriptionCard,
    SmallInscriptionCard,
    create_button_row
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_SPEND_MONEY_RIGHT,
    SCREEN_CUSTOM_TITLE,
    USER_DATA
)
from tools.graphics import (
    HEADER_HEIGHT,
    CHARACTER_HEIGHT,
    MARGIN,
    BUTTON_HEIGHT,
    SKILL_HEIGHT,
    SCROLLVIEW_WIDTH,
    BIG_HEADER_HEIGHT,
    COLORS,
    FONTS_SIZES
)
from tools.path import (
    PATH_FLAGS_IMAGES,
    PATH_MEDALS_IMAGES,
    PATH_TITLE_FONT
)
from tools.data_structures import (
    Athlete,
    Sport,
    SPORTS,
    FATIGUE_FIGHT,
    MAX_ATHLETES_TO_SELECT,
    PRICE_FIGHT_SELECTION,
    clamp
)
from tools.olympe import (
    format_money,
    get_fatigue_and_injury_labels,
    get_health_string,
    get_rewards_text
)
from tools.fight import (
    PRICE_SCOUTING,
    can_scout,
    estimate_probabilities,
    get_champion_medals,
    get_rivals,
    is_scouting_unlocked,
    prepare_rivals,
    scout_sport,
    select_best_athletes,
    simulate_fight,
    start_fight
)
from tools.sounds import play_effect

#################
### Constants ###
#################

MAX_CHAMPIONS_DISPLAYED = 3
MAX_MEDALS_DISPLAYED = 4

#############
### Class ###
#############


class CompetitionInscriptionsScreen(OlympeScreen):
    """
    Class to manage the competition inscriptions screen of the game.
    """

    dict_type_screen = {
        SCREEN_CUSTOM_TITLE: "edition",
        SCREEN_BACK_ARROW : "game",
        SCREEN_SPEND_MONEY_RIGHT : True
    }
    validate_label = StringProperty()
    list_sports = ListProperty([])
    selected_sport_counter = NumericProperty(0)
    athlete_folded_dict = {}
    spent_coins = NumericProperty()
    spent_coins_in_current_sport = NumericProperty(0)
    left_label = StringProperty()
    # Sport to display first
    first_displayed_sport: str | None = None

    def reload_kwargs(self, dict_kwargs: dict) -> None:
        self.first_displayed_sport = dict_kwargs.get("sport_id")

    def reload_language(self):
        super().reload_language()
        self.validate_label = TEXT.competition_inscriptions["launch"]

        self.update_validate_button()

    def update_validate_button(self) -> None:
        self.ids.validate_button.disable_button = not self.can_validate()

    def can_validate(self) -> bool:
        """
        Check that the inscriptions can be paid, and that they respect the first FIGHT.
        """
        if self.spent_coins > 0 and self.spent_coins > self.GAME.money:
            return False

        # Special case for the first FIGHT : the user must select the athlete if possible
        first_sport = self.GAME.first_sport
        if self.GAME.current_edition == 1 and self.GAME.get_number_athletes_selected_for_sport(sport_id=first_sport) == 0:
            return not any(
                first_sport in athlete.sports and self.GAME.can_select_athlete(
                    athlete=athlete, sport_id=first_sport)["can_select"]
                for athlete in self.GAME.team)

        return True

    def on_pre_enter(self, *args):
        self.set_game()
        self.list_sports = self.GAME.unlocked_sports
        self.selected_sport_counter = \
            self.list_sports.index(self.first_displayed_sport) \
            if self.first_displayed_sport in self.list_sports else 0
        self.athlete_folded_dict = {}
        self.spent_coins = self.GAME.compute_total_spent_money_selection()
        prepare_rivals(GAME=self.GAME)
        self.probabilities = {}
        super().on_pre_enter(*args)

    def fill_scrollview_vertical(self):
        scrollview_layout = self.ids["scrollview_layout_vertical"]
        margin_label = 10
        total_label_width = 0

        for counter_sport in range(len(self.list_sports)):
            sport_id = self.list_sports[counter_sport]

            pos_x = self.font_ratio * (
                total_label_width + margin_label * (counter_sport+1))
            
            sport_name = TEXT.sports[sport_id]["name"]
            width_label = 11 * len(sport_name)
            if len(sport_name) <= 7:
                width_label += 8
            elif len(sport_name) >= 22:
                width_label -= 28
            elif len(sport_name) >= 17:
                width_label -= 15
            elif len(sport_name) >= 13:
                width_label -= 7
            number_long_letters = sport_name.count("m") + sport_name.count("w")
            if number_long_letters >= 2:
                width_label += 2.5 * number_long_letters
            total_label_width += width_label

            sport_button = SportLabelButton(
                text=sport_name,
                size_hint=(None, 1),
                x=pos_x,
                width=width_label*self.font_ratio,
                pos_hint={"center_y": 0.5},
                font_ratio=self.font_ratio,
                is_selected=counter_sport == self.selected_sport_counter,
                release_function=partial(self.select_sport, counter_sport)
            )

            if counter_sport == self.selected_sport_counter:
                self.ids.scrollview_vertical.scroll_to(sport_button)

            scrollview_layout.add_widget(sport_button)

    def fill_scrollview(self):
        selected_sport_id = self.list_sports[self.selected_sport_counter]
        sport: Sport = SPORTS[selected_sport_id]
        sport_stats = sport.stats

        self.left_label = TEXT.competition_inscriptions["number_athletes"].replace(
            "@", str(self.GAME.get_number_athletes_selected_for_sport(sport_id=selected_sport_id))).replace(
                "€", str(MAX_ATHLETES_TO_SELECT))
        self.spent_coins_in_current_sport = self.GAME.get_price_selection_for_sport(
            sport_id=selected_sport_id
        )

        scrollview_layout = self.ids["scrollview_layout"]

        # The first FIGHT is as simple as possible
        if self.GAME.current_edition > 1:
            scrollview_layout.add_widget(self.create_rivals_card(sport_id=selected_sport_id))

        # Nobody can take part in this sport
        if not any(selected_sport_id in athlete.sports for athlete in self.GAME.team):
            scrollview_layout.add_widget(create_information_label(
                text=TEXT.competition_inscriptions["no_athlete"],
                font_ratio=self.font_ratio))

        athlete: Athlete
        for athlete in self.GAME.team:
            if selected_sport_id in athlete.sports:

                # Init the folded dictionary
                if athlete.id not in self.athlete_folded_dict:
                    self.athlete_folded_dict[athlete.id] = [False, None]

                all_skills = athlete.get_skills()
                athlete_skills = {
                    skill: all_skills[skill]
                    for skill in [*reversed(sport_stats), selected_sport_id]}

                best_medal_source = self.GAME.get_best_medal_source_from_athlete_in_sport(
                            athlete_id=athlete.id, sport_id=selected_sport_id)
                
                selection_information = self.GAME.can_select_athlete(
                    athlete=athlete,
                    sport_id=selected_sport_id
                )
                if selection_information["already_selected"]:
                    button_text = TEXT.competition_inscriptions["unselect"]
                    button_color = COLORS.red
                    button_pressed_color = COLORS.red_pressed
                else:
                    button_text = TEXT.competition_inscriptions["select"]
                    price = PRICE_FIGHT_SELECTION[sport.category]
                    if price > 0 and not self.athlete_folded_dict[athlete.id][0]:
                        button_text += f" ({format_money(price)} $)"
                    button_color = COLORS.blue_olympe
                    button_pressed_color = COLORS.blue_pressed_olympe
                disable_button = not selection_information["can_select"]

                if self.athlete_folded_dict[athlete.id][0]:
                    inscription_card = SmallInscriptionCard(
                        title_card=athlete.first_name + "\n" + athlete.name,
                        image_source=athlete.image,
                        main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                        image_release_function=partial(self.go_to_athlete, athlete),
                        font_ratio=self.font_ratio,
                        best_medal_source=best_medal_source,
                        disable_button=disable_button,
                        release_function=partial(self.select_athlete, athlete),
                        button_text=button_text,
                        button_color=button_color,
                        button_pressed_color=button_pressed_color,
                        size_hint=(SCROLLVIEW_WIDTH, None),
                        height=BIG_HEADER_HEIGHT*self.font_ratio,
                    )
                
                else:

                    if len(athlete_skills) > 0:
                        height = self.font_ratio * (
                            HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*4 + BUTTON_HEIGHT + SKILL_HEIGHT * len(athlete_skills))
                    else:
                        height = self.font_ratio * (
                            HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*3 + BUTTON_HEIGHT)

                    fatigue_label, injury_label = get_fatigue_and_injury_labels(
                        athlete=athlete,
                        fatigue=clamp(
                            athlete.fatigue +
                            FATIGUE_FIGHT * athlete.get_trait_factor("fatigue")),
                        injury_risk=athlete.injury_risk)

                    inscription_card = CompleteInscriptionCard(
                        title_card=athlete.full_name,
                        font_ratio=self.font_ratio,
                        skills_dict=athlete_skills,
                        image_source=athlete.image,
                        main_sport=athlete.get_main_sport(list_sports=self.GAME.unlocked_sports),
                        image_release_function=partial(self.go_to_athlete, athlete),
                        health=get_health_string(athlete=athlete),
                        size_hint=(1, None),
                        height=height,
                        fatigue_evolution=fatigue_label,
                        # Hidden before the introduction of the injuries
                        wound_risk=injury_label if "injury" in self.GAME.unlocked_modes else "",
                        button_text=button_text,
                        button_color=button_color,
                        button_pressed_color=button_pressed_color,
                        best_medal_source=best_medal_source,
                        disable_button=disable_button,
                        release_function=partial(self.select_athlete, athlete)
                    )

                self.athlete_folded_dict[athlete.id][1] = inscription_card
                scrollview_layout.add_widget(inscription_card)

    def go_to_athlete(self, athlete: Athlete) -> None:
        # The same sport is displayed when the user comes back
        self.go_to_next_screen(
            screen_name="athlete",
            current_dict_kwargs={"sport_id": self.list_sports[self.selected_sport_counter]},
            next_dict_kwargs={"athlete": athlete})

    def select_athlete(self, athlete: Athlete):
        self.GAME.select_unselect_athlete(
            athlete_id=athlete.id,
            sport_id=self.list_sports[self.selected_sport_counter]
        )
        USER_DATA.save_changes()
        self.refresh_selection()

    def ask_redraw(self, widget):
        for athlete_id in self.athlete_folded_dict:
            if widget == self.athlete_folded_dict[athlete_id][1]:
                self.athlete_folded_dict[athlete_id][0] = not self.athlete_folded_dict[athlete_id][0]
                break
        
        # Rebuild scrollview
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def reset_screen(self):
        self.athlete_folded_dict = {}
        self.update_validate_button()

        # Reset scrollviews
        self.ids.scrollview_layout.reset_scrollview()
        self.ids.scrollview_layout_vertical.reset_scrollview()

        # Rebuild scrollviews
        self.fill_scrollview_vertical()
        self.fill_scrollview()
    
    def select_sport(self, sport_counter):
        self.selected_sport_counter = sport_counter
        self.reset_screen()

    ### Rivals ###

    def create_rivals_card(self, sport_id: str) -> StackCard:
        """
        Create the card with the champions to beat and the chances of the athletes registered.
        """
        my_text = TEXT.competition_inscriptions
        card = StackCard(
            font_ratio=self.font_ratio,
            background_color=COLORS.card_in_card,
            spacing=5 * self.font_ratio)

        card.add_widget(AutoLabel(
            text=get_rewards_text(category_sport=SPORTS[sport_id].category),
            font_ratio=self.font_ratio,
            label_size=FONTS_SIZES.small_label,
            color=COLORS.gold))

        # Rivals with medals from the previous editions
        list_champions = []
        for athlete in get_rivals(GAME=self.GAME, sport_id=sport_id):
            medals = get_champion_medals(
                GAME=self.GAME, sport_id=sport_id, athlete_id=athlete.id)
            if medals != []:
                list_champions.append((athlete, medals))
        card.add_widget(AutoLabel(
            text=my_text["champions"],
            font_ratio=self.font_ratio,
            label_font=PATH_TITLE_FONT,
            label_size=FONTS_SIZES.button))
        if list_champions == []:
            card.add_widget(AutoLabel(
                text=my_text["no_champion"],
                font_ratio=self.font_ratio,
                label_size=FONTS_SIZES.small_label,
                color=COLORS.gray_text))
        for athlete, medals in list_champions[:MAX_CHAMPIONS_DISPLAYED]:
            card.add_widget(self.create_champion_row(athlete=athlete, medals=medals))

        # The victories of the user attract better rivals
        prestige = self.GAME.get_prestige_factor(sport_id=sport_id)
        if prestige > 1:
            card.add_widget(AutoLabel(
                text=my_text["prestige"].replace("@", str(round(100 * (prestige - 1)))),
                font_ratio=self.font_ratio,
                label_size=FONTS_SIZES.small_label,
                color=COLORS.gray_text))

        # Chances of the athletes, once the rivals have been studied
        is_scouted = sport_id in self.GAME.scouted_sports
        if is_scouted:
            for athlete in self.GAME.team:
                if sport_id in athlete.sports and not athlete.is_hurt:
                    medal, gold = self.get_probabilities(sport_id=sport_id, athlete=athlete)
                    card.add_widget(AutoLabel(
                        text=my_text["chance"].replace("[NAME]", athlete.full_name).replace(
                            "[MEDAL]", str(round(100 * medal))).replace(
                            "[GOLD]", str(round(100 * gold))),
                        font_ratio=self.font_ratio,
                        label_size=FONTS_SIZES.small_label,
                        color=COLORS.gold))

        list_buttons = [{
            "text": my_text["auto"],
            "font_size": FONTS_SIZES.small_label,
            "release_function": self.select_automatically}]
        if not is_scouted and is_scouting_unlocked(GAME=self.GAME):
            price = PRICE_SCOUTING[SPORTS[sport_id].category]
            list_buttons.append({
                "text": my_text["scout"].replace("@", TEXT.format_number(price)),
                "font_size": FONTS_SIZES.small_label,
                "disable_button": not can_scout(GAME=self.GAME, sport_id=sport_id),
                "release_function": partial(self.ask_scout, sport_id)})
        card.add_widget(create_button_row(
            font_ratio=self.font_ratio, list_buttons=list_buttons))
        return card

    def create_champion_row(self, athlete: Athlete, medals: list[dict]) -> RowLayout:
        """
        Create the line of a rival already seen on a podium.
        """
        height = 32 * self.font_ratio
        row = RowLayout(font_ratio=self.font_ratio)
        row.add_widget(CharacterButtonWithIcon(
            image_source=athlete.image,
            size_hint=(None, None),
            size=(height, height),
            font_ratio=self.font_ratio,
            disable_button=True))
        row.add_widget(FramedImage(
            image_source=PATH_FLAGS_IMAGES + athlete.nationality + ".jpg",
            size_hint=(None, None),
            size=(1.73 * 0.6 * height, 0.6 * height),
            pos_hint={"center_y": 0.5},
            font_ratio=self.font_ratio))
        row.add_widget(AutoLabel(
            text=f"{athlete.full_name}, {athlete.age} " +
            TEXT.competition_inscriptions["years"],
            font_ratio=self.font_ratio,
            label_size=FONTS_SIZES.small_label,
            pos_hint={"center_y": 0.5}))
        # Only the last medals can be displayed
        for medal in medals[-MAX_MEDALS_DISPLAYED:]:
            row.add_widget(Image(
                source=PATH_MEDALS_IMAGES + medal["type"] + ".png",
                size_hint=(None, None),
                size=(0.7 * height, 0.7 * height),
                pos_hint={"center_y": 0.5}))
        return row

    def get_probabilities(self, sport_id: str, athlete: Athlete) -> tuple[float, float]:
        """
        Get the chances of an athlete, computed only once since they come from simulations.
        """
        key = (sport_id, athlete.id)
        if key not in self.probabilities:
            self.probabilities[key] = estimate_probabilities(
                GAME=self.GAME, sport_id=sport_id, athlete=athlete)
        return self.probabilities[key]

    def ask_scout(self, sport_id: str) -> None:
        price = PRICE_SCOUTING[SPORTS[sport_id].category]
        self.create_yes_no_popup(
            title=TEXT.competition_inscriptions["scout_title"],
            text=TEXT.competition_inscriptions["scout_text"].replace(
                "@", TEXT.format_number(price)),
            confirm_function=partial(self.scout, sport_id))

    def scout(self, sport_id: str) -> None:
        scout_sport(GAME=self.GAME, sport_id=sport_id)
        USER_DATA.save_changes()
        self.money_amount = self.GAME.money
        self.refresh_selection()

    def select_automatically(self) -> None:
        select_best_athletes(GAME=self.GAME)
        USER_DATA.save_changes()
        self.refresh_selection()

    def refresh_selection(self) -> None:
        """
        Update the screen after a change of the athletes registered.
        """
        self.spent_coins = self.GAME.compute_total_spent_money_selection()
        self.ids.money_frame.spent_coins_count = self.spent_coins
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()
        self.update_validate_button()

    ### Actions ###

    def go_to_previous_sport(self):
        if self.selected_sport_counter > 0:
            self.selected_sport_counter -= 1
            self.reset_screen()

    def go_to_next_sport(self):
        if self.selected_sport_counter < len(self.list_sports) - 1:
            self.selected_sport_counter += 1
            self.reset_screen()

    def validate_inscriptions(self):
        USER_DATA.save_changes()
        number_athletes = sum(
            len(list_ids) for list_ids in self.GAME.selected_athletes_summer.values())
        if number_athletes == 0:
            self.create_yes_no_popup(
                code="no_inscription",
                confirm_function=self.launch_fight)
            return
        text = TEXT.competition_inscriptions["launch_text"].replace(
            "@", str(number_athletes)).replace("€", TEXT.format_number(self.spent_coins))
        # The other athletes do not follow any planning
        set_participants = {
            athlete_id for list_ids in self.GAME.selected_athletes_summer.values()
            for athlete_id in list_ids}
        if len(set_participants) < self.GAME.number_athletes:
            text += "\n\n" + TEXT.competition_inscriptions["supporters"]
        self.create_yes_no_popup(
            title=TEXT.competition_inscriptions["launch_title"],
            text=text,
            confirm_function=self.launch_fight)

    def launch_fight(self):
        """
        Pay the inscriptions, and go directly to the first event.
        """
        play_effect("fight_start")
        start_fight(GAME=self.GAME)
        has_athletes = any(self.GAME.selected_athletes_summer.values())
        if not has_athletes:
            simulate_fight(GAME=self.GAME)
        self.go_to_next_screen(
            screen_name="competition_event" if has_athletes else "competition_results")
