"""
Module with the class of the TEXT.
"""

###############
### Imports ###
###############

### Python imports ###

import math
import re

### Local imports ###

from tools.basic_tools import (
    load_json_file
)
from tools.path import (
    PATH_LANGUAGE
)

#################
### Constants ###
#################

# Symbol of the elys, drawn as a coin in the fonts of the game
CURRENCY = "¤"

#################
### Functions ###
#################


def protect_punctuation(content: dict | list | str, language: str) -> dict | list | str:
    """
    Keep the French punctuation on the same line as the previous word.

    Parameters
    ----------
    content : dict | list | str
        Texts, in any structure.
    language : str
        Language of the texts.

    Returns
    -------
    dict | list | str
        Same structure, with non-breaking spaces.
    """
    if isinstance(content, dict):
        return {key: protect_punctuation(value, language) for key, value in content.items()}
    if isinstance(content, list):
        return [protect_punctuation(value, language) for value in content]
    if isinstance(content, str):
        # The symbol of the money always stays with the amount
        pattern = r" (?=[!?:;»%¤])|(?<=«) " if language == "french" else r" (?=¤)"
        return re.sub(pattern, "\u00a0", content)
    return content

#############
### Class ###
#############

class Text():

    def __init__(self, language) -> None:
        self.language = language
        self.change_language(language)

    def change_language(self, language):
        """
        Change the language of the text contained in the class.

        Parameters
        ----------
        language : str
            Code of the desired language.

        Returns
        -------
        None
        """
        # Change the language
        self.language = language

        # Load the json file
        data = protect_punctuation(
            load_json_file(PATH_LANGUAGE + language + ".json"), language=language)

        # Split the text contained in the screens
        self.home = data["home"]
        self.game = data["game"]
        self.sports_complex = data["sports_complex"]
        self.planification = data["planification"]
        self.team = data["team"]
        self.athlete = data["athlete"]
        self.settings = data["settings"]
        self.credits = data["credits"]
        self.sports_menu = data["sports_menu"]
        self.activities_menu = data["activities_menu"]
        self.competition_results = data["competition_results"]
        self.competitions = data["competitions"]
        self.potential = data["potential"]
        self.competition_inscriptions = data["competition_inscriptions"]
        self.recruit = data["recruit"]
        self.medals = data["medals"]
        self.schedule = data["schedule"]
        self.save = data["save"]
        self.navigation = data["navigation"]

        self.general = data["general"]
        self.injuries = data["injuries"]
        self.sports = data["sports"]
        self.countries = data["countries"]
        self.stats = data["stats"]
        self.rooms = data["rooms"]
        self.activities = data["activities"]
        self.activity_categories = data["activity_categories"]
        self.difficulty = data["difficulty"]

        self.report = data["report"]
        self.achievements = data["achievements"]
        self.achievements_menu = data["achievements_menu"]
        self.tutorial = data["tutorial"]
        self.popup = data["popup"]

        self.traits = data["traits"]
        self.traits_effects = data["traits_effects"]
        self.goals = data["goals"]
        self.dilemmas = data["dilemmas"]
        self.plannings = data["plannings"]
        self.guides = data["guides"]
        self.objectives = data["objectives"]
        self.competition_event = data["competition_event"]

    def get_months(self, trimester: int, is_short: bool = False) -> list[str]:
        """
        Get the names of the three months of a trimester.
        """
        months = self.general["short_months" if is_short else "months"]
        return months[3 * (trimester - 1):3 * trimester]

    def get_position(self, position: int) -> str:
        """
        Get the text of a position in a ranking, starting from 1.
        """
        list_texts = self.competition_event["positions"]
        return list_texts[min(position, len(list_texts)) - 1].replace("@", str(position))

    def format_number(self, number: int) -> str:
        """
        Separate the thousands of a number according to the language.

        Parameters
        ----------
        number : int
            Number to display.

        Returns
        -------
        str
            Text of the number.
        """
        text = f"{number:,}"
        # Non-breaking space, to keep the number on one line
        return text.replace(",", "\u00a0") if self.language == "french" else text

    @property
    def colon(self) -> str:
        """
        Colon between a name and its value.
        """
        return "\u00a0: " if self.language == "french" else ": "

    @property
    def percent_unit(self) -> str:
        """
        Symbol to write after a percentage, with the non-breaking space needed in French.
        """
        return "\u00a0%" if self.language == "french" else "%"

    def format_decimal(self, number: float, number_decimals: int = 1) -> str:
        """
        Write a number with a few decimals at most, with the separator of the language.
        """
        text = f"{round(number, number_decimals):g}"
        return text.replace(".", ",") if self.language == "french" else text

    def format_short_money(self, money: float) -> str:
        """
        Convert an amount of money into a short text, such as "9.4 k" or "15.92 M".

        Parameters
        ----------
        money : float
            Amount of money, which can be negative.

        Returns
        -------
        str
            Text always rounded down, to never display more money than the user has.
        """
        for limit, unit, factor in ((10**6, " M", 100), (10**3, " k", 10)):
            if abs(money) >= limit:
                value = math.floor(factor * money / limit) / factor
                # The decimals are useless for the big numbers
                text = str(math.floor(value)) if abs(value) >= 100 or value == int(value) \
                    else str(value)
                return (text.replace(".", ",") if self.language == "french" else text) + unit
        return str(math.floor(money))

    def add_currency(self, amount: str) -> str:
        """
        Add the symbol of the elys, the money of Elysia, after an amount.
        """
        return amount + "\u00a0" + CURRENCY

    def format_followers(self, reputation: float, number_decimals: int | None = None) -> str:
        """
        Convert a reputation into a number of followers, such as "84 k" or "1 M".

        Parameters
        ----------
        reputation : float
            Reputation, or variation of the reputation. One point is a thousand followers.
        number_decimals : int | None, optional (default is None)
            Number of decimals of the thousands. By default, only the small numbers have one.

        Returns
        -------
        str
            Text of the number, without the name of the unit.
        """
        value = abs(reputation)
        if number_decimals is None:
            number_decimals = int(value < 9.95)
        if round(1000 * value) < 1000:
            text = str(round(1000 * value))
        elif round(value, number_decimals) >= 1000:
            text = self.format_decimal(value / 1000) + "\u00a0M"
        else:
            text = self.format_decimal(value, number_decimals=number_decimals) + "\u00a0k"
        return ("-" if reputation < 0 and text != "0" else "") + text

    def replace_number(self, text: str, number: int) -> str:
        """
        Write a number in a sentence, whose optional plurals are written "(s)".

        Parameters
        ----------
        text : str
            Sentence with a "@" to replace.
        number : int
            Number to write.

        Returns
        -------
        str
            Sentence with the right plurals.
        """
        is_plural = number > 1 if self.language == "french" else number != 1
        return text.replace("@", str(number)).replace("(s)", "s" if is_plural else "")
