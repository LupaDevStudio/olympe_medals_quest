"""
Module to create the screen where the events of the FIGHT are played.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    StringProperty
)
from kivy.uix.image import Image

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    CharacterButtonWithIcon,
    FramedImage,
    OlympeScreen,
    RowLayout,
    SegmentedControl,
    StackCard
)
from tools import (
    music_mixer
)
from tools.constants import (
    SCREEN_CUSTOM_TITLE,
    TEXT,
    USER_DATA
)
from tools.data_structures import (
    COUNTRY_NAME,
    MIN_FATIGUE_TIRED_PORTRAIT,
    SPORTS,
    Athlete
)
from tools.fight import (
    NUMBER_ROUNDS,
    TACTICS,
    finish_event,
    get_next_event,
    get_ranking,
    is_event_finished,
    play_round
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.path import (
    PATH_BACKGROUNDS,
    PATH_FLAGS_IMAGES,
    PATH_MEDALS_IMAGES,
    PATH_TITLE_FONT
)
from tools.sounds import play_effect

#################
### Constants ###
#################

DEFAULT_TACTIC = "balanced"
TYPES_MEDALS = ["gold", "silver", "bronze"]

#############
### Class ###
#############


class CompetitionEventScreen(OlympeScreen):
    """
    Class to manage the screen where the user chooses the tactics of the athletes.
    """

    dict_type_screen = {
        SCREEN_CUSTOM_TITLE: "edition"
    }
    sport_label = StringProperty()
    round_label = StringProperty()
    main_label = StringProperty()
    skip_label = StringProperty()
    # The user has to play the first FIGHT
    can_skip = BooleanProperty(False)
    is_finished = BooleanProperty(False)
    has_next_event = BooleanProperty(True)
    sport_id: str | None = None
    # Place of the event, displayed above the ranking with the pictogram of the sport
    arena_image = StringProperty(PATH_BACKGROUNDS + "stadium.jpg")
    pictogram_id = StringProperty()

    def __init__(self, **kw):
        super().__init__(
            back_image_path=PATH_BACKGROUNDS + "stadium.jpg",
            **kw)

    def on_pre_enter(self, *args):
        self.set_game()
        self.go_to_next_event()
        super().on_pre_enter(*args)

    def on_enter(self, *args):
        super().on_enter(*args)
        music_mixer.play("fight", loop=True)

        # Explain the tactics the first time
        if "event" not in self.GAME.counters:
            self.GAME.increase_counter("event")
            self.open_tutorial()

    def open_tutorial(self) -> None:
        tutorial = TEXT.tutorial["event"]
        self.create_message_popup(title=tutorial["title"], text=tutorial["text"])

    def reload_language(self):
        super().reload_language()
        self.skip_label = TEXT.competition_event["skip"]
        self.can_skip = self.GAME.current_edition > 1
        if self.sport_id is not None:
            self.update_labels()

    ### Events ###

    def go_to_next_event(self) -> None:
        """
        Find the next event with an athlete of the user, the other ones being simulated.
        """
        self.sport_id = get_next_event(GAME=self.GAME)
        while self.sport_id is not None and \
                self.GAME.selected_athletes_summer[self.sport_id] == []:
            finish_event(GAME=self.GAME, sport_id=self.sport_id)
            self.sport_id = get_next_event(GAME=self.GAME)

        self.tactics = {}
        if self.sport_id is not None:
            self.tactics = {
                athlete_id: DEFAULT_TACTIC
                for athlete_id in self.GAME.selected_athletes_summer[self.sport_id]}
            # Points of each athlete during the last round
            self.last_points = {}

    def update_labels(self) -> None:
        my_text = TEXT.competition_event
        self.is_finished = is_event_finished(GAME=self.GAME, sport_id=self.sport_id)
        self.sport_label = TEXT.sports[self.sport_id]["name"]
        self.arena_image = SPORTS[self.sport_id].arena_image
        self.pictogram_id = self.sport_id

        number_rounds = len(self.GAME.fight_state[self.sport_id]["rounds"])
        self.has_next_event = any(
            self.GAME.selected_athletes_summer[sport_id] != [] and
            not is_event_finished(GAME=self.GAME, sport_id=sport_id)
            for sport_id in self.GAME.fight_state)
        if self.is_finished:
            self.round_label = my_text["final"]
            self.main_label = my_text["next_event" if self.has_next_event else "results"]
        else:
            self.round_label = my_text["round"].replace(
                "@", str(number_rounds + 1)).replace("€", str(NUMBER_ROUNDS))
            self.main_label = my_text["play"]

    def refresh(self) -> None:
        self.update_labels()
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()
        self.ids.scrollview.scroll_y = 1

    ### Content of the screen ###

    def fill_scrollview(self):
        if self.sport_id is None:
            return
        scrollview_layout = self.ids["scrollview_layout"]
        ranking = get_ranking(GAME=self.GAME, sport_id=self.sport_id)

        # Tactics of the athletes of the user
        if not self.is_finished:
            for position, (athlete, _) in enumerate(ranking):
                if athlete.id in self.tactics:
                    scrollview_layout.add_widget(
                        self.create_tactic_card(athlete=athlete, position=position + 1))

        # Ranking of all the athletes
        ranking_card = StackCard(font_ratio=self.font_ratio, spacing=5 * self.font_ratio)
        ranking_card.add_widget(AutoLabel(
            text=TEXT.competition_event["final" if self.is_finished else "ranking"],
            font_ratio=self.font_ratio,
            label_font=PATH_TITLE_FONT,
            label_size=FONTS_SIZES.subtitle))
        for position, (athlete, points) in enumerate(ranking):
            ranking_card.add_widget(self.create_ranking_row(
                athlete=athlete, position=position + 1, points=points))
        scrollview_layout.add_widget(ranking_card)

    def get_state(self, athlete: Athlete) -> tuple[str, tuple]:
        """
        Get the text and the color describing the state of an athlete during the event.
        """
        my_text = TEXT.competition_event
        state = self.GAME.fight_state[self.sport_id]
        if athlete.id in state["injured"]:
            return my_text["injured"], COLORS.red_expense
        effort = state["efforts"].get(athlete.id, 0)
        if effort >= 2:
            return my_text["exhausted"], COLORS.red_expense
        if effort == 1:
            return my_text["effort"], COLORS.gold
        if athlete.fatigue >= MIN_FATIGUE_TIRED_PORTRAIT:
            return my_text["tired"], COLORS.gold
        return my_text["fresh"], COLORS.green_gain

    def get_position_text(self, position: int) -> str:
        list_texts = TEXT.competition_event["positions"]
        return list_texts[min(position, len(list_texts)) - 1].replace("@", str(position))

    def create_tactic_card(self, athlete: Athlete, position: int) -> StackCard:
        """
        Create the card to choose the tactic of an athlete for the next round.
        """
        state_text, state_color = self.get_state(athlete=athlete)
        card = StackCard(font_ratio=self.font_ratio, accent_color=COLORS.gold)

        header = RowLayout(font_ratio=self.font_ratio)
        size_image = 48 * self.font_ratio
        header.add_widget(CharacterButtonWithIcon(
            image_source=athlete.image,
            size_hint=(None, None),
            size=(size_image, size_image),
            font_ratio=self.font_ratio,
            disable_button=True))
        header.add_widget(AutoLabel(
            text=athlete.full_name if athlete.trait == "" else
            athlete.full_name + "\n" + TEXT.traits[athlete.trait]["name"],
            font_ratio=self.font_ratio,
            pos_hint={"center_y": 0.5}))
        has_begun = self.GAME.fight_state[self.sport_id]["rounds"] != []
        header.add_widget(AutoLabel(
            text=f"{self.get_position_text(position=position)}\n{state_text}"
            if has_begun else state_text,
            font_ratio=self.font_ratio,
            size_hint=(0.45, None),
            pos_hint={"center_y": 0.5},
            halign="right",
            color=state_color))
        card.add_widget(header)

        is_injured = athlete.id in self.GAME.fight_state[self.sport_id]["injured"]
        card.add_widget(SegmentedControl(
            font_ratio=self.font_ratio,
            options=[(tactic, TEXT.competition_event["tactics"][tactic]) for tactic in TACTICS],
            selected_id=self.tactics[athlete.id],
            selected_color=COLORS.gold,
            is_disabled=is_injured,
            select_function=partial(self.choose_tactic, athlete.id)))
        return card

    def create_ranking_row(self, athlete: Athlete, position: int, points: int) -> RowLayout:
        """
        Create the line of an athlete in the ranking.
        """
        is_ours = athlete.nationality == COUNTRY_NAME
        color = COLORS.gold if is_ours else COLORS.white
        height = 30 * self.font_ratio
        row = RowLayout(font_ratio=self.font_ratio)

        # Medal at the end, or position
        if self.is_finished and position <= len(TYPES_MEDALS):
            row.add_widget(Image(
                source=PATH_MEDALS_IMAGES + TYPES_MEDALS[position - 1] + ".png",
                size_hint=(None, None),
                size=(height, height)))
        else:
            row.add_widget(AutoLabel(
                text=str(position),
                font_ratio=self.font_ratio,
                size_hint=(None, None),
                width=height,
                pos_hint={"center_y": 0.5},
                halign="center",
                color=color))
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
            text=athlete.full_name,
            font_ratio=self.font_ratio,
            pos_hint={"center_y": 0.5},
            color=color))

        # Points of the last round and total
        text_points = str(points)
        if self.last_points != {}:
            text_points += f"  [size={int(FONTS_SIZES.small_label * self.font_ratio)}]" \
                f"(+{self.last_points.get(athlete.id, 0)})[/size]"
        row.add_widget(AutoLabel(
            text=text_points,
            markup=True,
            font_ratio=self.font_ratio,
            size_hint=(None, None),
            width=95 * self.font_ratio,
            pos_hint={"center_y": 0.5},
            halign="right",
            color=color))
        return row

    ### Actions ###

    def choose_tactic(self, athlete_id: str, tactic: str) -> None:
        self.tactics[athlete_id] = tactic

    def launch_main_action(self) -> None:
        """
        Play the next round, or go to the next event.
        """
        if self.is_finished:
            self.go_to_next_event()
            if self.sport_id is None:
                USER_DATA.save_changes()
                self.go_to_next_screen(screen_name="competition_results")
                return
        else:
            state = self.GAME.fight_state[self.sport_id]
            number_injured = len(state["injured"])
            play_round(GAME=self.GAME, sport_id=self.sport_id, tactics=self.tactics)
            self.last_points = state["rounds"][-1]
            self.play_round_effects(is_injured=len(state["injured"]) > number_injured)
            USER_DATA.save_changes()
        self.refresh()

    def play_round_effects(self, is_injured: bool) -> None:
        """
        Play the sounds following a round, and the music of the last one.

        Parameters
        ----------
        is_injured : bool
            Whether an athlete of the user has just been injured.
        """
        play_effect("injury" if is_injured else "score")
        if not is_event_finished(GAME=self.GAME, sport_id=self.sport_id):
            if len(self.GAME.fight_state[self.sport_id]["rounds"]) == NUMBER_ROUNDS - 1:
                music_mixer.play("tension", loop=True)
            return

        music_mixer.play("fight", loop=True)
        best_position = next(
            position for position, (athlete, _) in enumerate(
                get_ranking(GAME=self.GAME, sport_id=self.sport_id))
            if athlete.nationality == COUNTRY_NAME)
        if best_position < len(TYPES_MEDALS):
            play_effect(f"medal_{TYPES_MEDALS[best_position]}")
            play_effect("crowd")
        else:
            play_effect("defeat")

    def ask_skip(self) -> None:
        self.create_yes_no_popup(
            title=TEXT.competition_event["skip_title"],
            text=TEXT.competition_event["skip_text"],
            confirm_function=self.skip)

    def skip(self) -> None:
        """
        Play all the remaining events with the default tactic.
        """
        for sport_id in self.GAME.fight_state:
            finish_event(GAME=self.GAME, sport_id=sport_id)
        USER_DATA.save_changes()
        self.go_to_next_screen(screen_name="competition_results")
