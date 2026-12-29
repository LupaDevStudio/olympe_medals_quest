"""
Module to create the screen with the missions of Olympe and the contracts of the sponsors.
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

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    GoalRow,
    OlympeScreen,
    StackCard,
    create_button_row
)
from tools.constants import (
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    TEXT,
    USER_DATA
)
from tools.goals import (
    MAX_CONTRACTS,
    SPONSORS_DICT,
    are_sponsors_unlocked,
    can_sign_contract,
    check_goals,
    claim_rewards,
    get_goal_progress,
    get_goal_progress_text,
    get_goal_text,
    get_reward_text,
    get_reward_all_objectives,
    get_time_left_text,
    get_reward_objective,
    sign_contract
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from tools.path import (
    PATH_TITLE_FONT
)
from tools.sounds import play_effect

#############
### Class ###
#############


class ObjectivesScreen(OlympeScreen):
    """
    Class to manage the screen with everything the user has to achieve.
    """

    navigation_id = "objectives"
    dict_type_screen = {
        SCREEN_TITLE_ICON: "objectives",
        SCREEN_BACK_ARROW: "game",
        SCREEN_MONEY_RIGHT: True
    }
    card_title = StringProperty()

    def reload_language(self):
        super().reload_language()
        self.my_text = TEXT.objectives
        self.card_title = self.my_text["title"]

    def on_pre_enter(self, *args):
        # Some goals can be reached during the trimester
        self.set_game()
        check_goals(GAME=self.GAME)
        super().on_pre_enter(*args)

    def refresh(self) -> None:
        self.money_amount = self.GAME.money
        self.update_navigation()
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    ### Content of the screen ###

    def create_card(self, title: str, accent_color: tuple = COLORS.transparent) -> StackCard:
        """
        Create a card with a title.
        """
        card = StackCard(
            font_ratio=self.font_ratio,
            background_color=COLORS.card_in_card,
            accent_color=accent_color)
        card.add_widget(AutoLabel(
            text=title,
            font_ratio=self.font_ratio,
            label_font=PATH_TITLE_FONT,
            label_size=FONTS_SIZES.subtitle))
        return card

    def create_text(self, text: str, color: tuple = COLORS.gray_text) -> AutoLabel:
        return AutoLabel(
            text=text,
            font_ratio=self.font_ratio,
            label_size=FONTS_SIZES.small_label,
            color=color)

    def create_goal_row(self, goal: dict) -> GoalRow:
        progress = get_goal_progress(GAME=self.GAME, goal=goal)
        return GoalRow(
            font_ratio=self.font_ratio,
            text=get_goal_text(goal=goal),
            progress_text=get_goal_progress_text(GAME=self.GAME, goal=goal),
            progress=progress / goal["target"],
            is_done=progress >= goal["target"])

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]
        if self.GAME.pending_rewards != []:
            scrollview_layout.add_widget(self.create_rewards_card())
        scrollview_layout.add_widget(self.create_missions_card())

        if not are_sponsors_unlocked(GAME=self.GAME):
            card = self.create_card(title=self.my_text["contracts"])
            card.add_widget(self.create_text(text=self.my_text["locked"]))
            scrollview_layout.add_widget(card)
            return

        for contract in self.GAME.contracts:
            scrollview_layout.add_widget(self.create_contract_card(contract=contract))
        if self.GAME.contracts == []:
            card = self.create_card(title=self.my_text["contracts"])
            card.add_widget(self.create_text(text=self.my_text["no_contract"]))
            scrollview_layout.add_widget(card)

        # New contracts
        card = self.create_card(title=self.my_text["offers"])
        card.add_widget(self.create_text(
            text=self.my_text["number_contracts"].replace(
                "@", str(len(self.GAME.contracts))).replace("€", str(MAX_CONTRACTS))
            if self.GAME.sponsor_offers != [] else self.my_text["no_offer"]))
        scrollview_layout.add_widget(card)
        for offer in self.GAME.sponsor_offers:
            scrollview_layout.add_widget(self.create_offer_card(offer=offer))

    def create_rewards_card(self) -> StackCard:
        """
        Create the card with the goals reached, and the button to receive their rewards.
        """
        card = self.create_card(title=self.my_text["accomplished"], accent_color=COLORS.gold)
        for reward in self.GAME.pending_rewards:
            card.add_widget(GoalRow(
                font_ratio=self.font_ratio,
                text=get_reward_text(reward=reward),
                progress_text=self.my_text["money"].replace(
                    "@", TEXT.format_number(reward["money"])),
                progress=1,
                is_done=True))
        card.add_widget(create_button_row(
            font_ratio=self.font_ratio,
            list_buttons=[{
                "text": self.my_text["complete"],
                "background_color": COLORS.gold,
                "pressed_color": COLORS.gold_pressed,
                "font_color": COLORS.dark_blue,
                "release_function": self.claim_rewards}]))
        return card

    def create_missions_card(self) -> StackCard:
        """
        Create the card with the missions given by Olympe until the next FIGHT.
        """
        card = self.create_card(title=self.my_text["missions"], accent_color=COLORS.gold)
        if self.GAME.objectives == []:
            card.add_widget(self.create_text(text=self.my_text["no_mission"]))
            return card
        card.add_widget(self.create_text(text="\n".join([
            self.my_text["before_fight"].replace("@", str(self.GAME.objectives_edition)),
            self.my_text["reward"].replace(
                "@", TEXT.format_number(get_reward_objective(GAME=self.GAME))) + ", " +
            self.my_text["reward_all"].replace(
                "@", TEXT.format_number(get_reward_all_objectives(GAME=self.GAME)))])))
        for goal in self.GAME.objectives:
            card.add_widget(self.create_goal_row(goal=goal))
        return card

    def create_contract_card(self, contract: dict) -> StackCard:
        """
        Create the card of a contract already signed.
        """
        card = self.create_card(
            title=SPONSORS_DICT[contract["sponsor"]]["name"],
            accent_color=COLORS.light_blue_olympe)
        card.add_widget(self.create_goal_row(goal=contract))
        is_urgent = contract["deadline"] - self.GAME.date <= 1
        card.add_widget(self.create_text(
            text=get_time_left_text(GAME=self.GAME, contract=contract),
            color=COLORS.red_expense if is_urgent else COLORS.gray_text))
        card.add_widget(self.create_text(text="  -  ".join(
            self.my_text[key].replace("@", TEXT.format_number(contract[key]))
            for key in ["bonus", "penalty"])))
        return card

    def create_offer_card(self, offer: dict) -> StackCard:
        """
        Create the card of a contract that can be signed.
        """
        card = self.create_card(title=SPONSORS_DICT[offer["sponsor"]]["name"])
        card.add_widget(AutoLabel(text=get_goal_text(goal=offer), font_ratio=self.font_ratio))
        card.add_widget(self.create_text(
            text=self.my_text["duration"].replace("@", str(offer["duration"]))))
        for key, color in (
                ("advance", COLORS.green_gain),
                ("bonus", COLORS.green_gain),
                ("penalty", COLORS.red_expense)):
            card.add_widget(self.create_text(
                text=self.my_text[key].replace("@", TEXT.format_number(offer[key])),
                color=color))
        card.add_widget(create_button_row(
            font_ratio=self.font_ratio,
            list_buttons=[{
                "text": self.my_text["sign"],
                "disable_button": not can_sign_contract(GAME=self.GAME),
                "release_function": partial(self.ask_sign_contract, offer)}]))
        return card

    ### Actions ###

    def claim_rewards(self) -> None:
        """
        Receive the money of all the goals reached.
        """
        money = claim_rewards(GAME=self.GAME)
        USER_DATA.save_changes()
        play_effect("objective")
        self.refresh()
        self.create_message_popup(
            title=self.my_text["received_title"],
            text=self.my_text["received_text"].replace("@", TEXT.format_number(money)))

    def ask_sign_contract(self, offer: dict) -> None:
        text = self.my_text["sign_text"].replace(
            "[GOAL]", get_goal_text(goal=offer).lower()).replace(
            "[TIME]", str(offer["duration"]))
        for key in ["advance", "bonus", "penalty"]:
            text = text.replace(f"[{key.upper()}]", TEXT.format_number(offer[key]))
        self.create_yes_no_popup(
            title=self.my_text["sign_title"],
            text=text,
            confirm_function=partial(self.sign_contract, offer))

    def sign_contract(self, offer: dict) -> None:
        sign_contract(GAME=self.GAME, offer=offer)
        USER_DATA.save_changes()
        self.refresh()
