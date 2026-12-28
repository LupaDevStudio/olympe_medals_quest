"""
Module to create the screen with the contracts of the sponsors.
"""

###############
### Imports ###
###############

### Python imports ###

from functools import partial

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    MyScrollViewLayout,
    StackCard,
    create_button_row
)
from screens.objectives import GoalsScreen
from tools.constants import (
    TEXT,
    USER_DATA
)
from tools.goals import (
    MAX_CONTRACTS,
    SPONSORS_DICT,
    can_sign_contract,
    get_goal_text,
    get_time_left_text,
    sign_contract
)
from tools.graphics import COLORS

#############
### Class ###
#############


class SponsorsScreen(GoalsScreen):
    """
    Class to manage the tab with the contracts signed, and the offers of the sponsors.
    """

    title_key = "sponsors"
    is_about_sponsors = True
    # Cards used by the guide: the title of the offers, and each offer
    offers_card: StackCard | None = None
    offer_cards: list[StackCard] = []

    def fill_tab(self, scrollview_layout: MyScrollViewLayout) -> None:
        for contract in self.GAME.contracts:
            scrollview_layout.add_widget(self.create_contract_card(contract=contract))
        if self.GAME.contracts == []:
            card = self.create_card(title=self.my_text["contracts"])
            card.add_widget(self.create_text(text=self.my_text["no_contract"]))
            scrollview_layout.add_widget(card)

        # New contracts
        self.offers_card = card = self.create_card(title=self.my_text["offers"])
        card.add_widget(self.create_text(
            text=self.my_text["number_contracts"].replace(
                "@", str(len(self.GAME.contracts))).replace("€", str(MAX_CONTRACTS))
            if self.GAME.sponsor_offers != [] else self.my_text["no_offer"]))
        scrollview_layout.add_widget(card)
        self.offer_cards = [
            self.create_offer_card(offer=offer) for offer in self.GAME.sponsor_offers]
        for card in self.offer_cards:
            scrollview_layout.add_widget(card)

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
