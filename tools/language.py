"""
Module with the class of the TEXT.
"""

###############
### Imports ###
###############

### Local imports ###

from tools.basic_tools import (
    load_json_file
)
from tools.path import (
    PATH_LANGUAGE
)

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
        data = load_json_file(PATH_LANGUAGE + language + ".json")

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

        self.fight = data["fight"]

        self.report = data["report"]
        self.achievements = data["achievements"]
        self.tutorial = data["tutorial"]
        self.popup = data["popup"]

        self.traits = data["traits"]
        self.goals = data["goals"]
        self.dilemmas = data["dilemmas"]
        self.plannings = data["plannings"]
        self.objectives = data["objectives"]
        self.competition_event = data["competition_event"]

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
