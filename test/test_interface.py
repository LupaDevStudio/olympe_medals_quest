"""
Check the texts and the tools of the interface.
"""

###############
### Imports ###
###############

### Python imports ###

import unittest

### Local imports ###

import test
from lupa_libraries.custom_widgets._common import fit_text
from test.test_features import prepare_game
from tools.constants import (
    DIALOGS_DICT,
    TEXT
)
from tools.olympe import get_report_text
from tools.path import PATH_TEXT_FONT

###############
### Classes ###
###############


class TestTexts(unittest.TestCase):

    def setUp(self):
        TEXT.change_language("french")
        self.addCleanup(TEXT.change_language, TEXT.language)

    def test_short_money(self):
        for money, text in (
                (0, "0"), (950, "950"), (1000, "1 k"), (9400, "9,4 k"), (120500, "120 k"),
                (1307000, "1,3 M"), (15909000, "15,9 M"), (-2500, "-2,5 k")):
            self.assertEqual(TEXT.format_short_money(money), text)

    def test_plurals(self):
        sentence = "@ place(s) libre(s)"
        self.assertEqual(TEXT.replace_number(sentence, number=1), "1 place libre")
        self.assertEqual(TEXT.replace_number(sentence, number=11), "11 places libres")
        self.assertEqual(TEXT.replace_number(sentence, number=0), "0 place libre")
        TEXT.change_language("english")
        self.assertEqual(TEXT.replace_number("@ place(s)", number=0), "0 places")

    def test_punctuation_stays_with_the_word(self):
        for frames in DIALOGS_DICT["french"].values():
            for frame in frames:
                for symbol in "!?:;»":
                    self.assertNotIn(" " + symbol, frame.get("text", ""))

    def test_text_is_fitted_without_cutting_words(self):
        size, is_too_long = fit_text("TECHNIQUE", PATH_TEXT_FONT, 20, 60, 30)
        self.assertLess(size, 20)
        size, is_too_long = fit_text("Vitesse", PATH_TEXT_FONT, 14, 200, 30)
        self.assertEqual((size, is_too_long), (14, False))
        self.assertTrue(fit_text("Anticonstitutionnellement", PATH_TEXT_FONT, 20, 30, 30)[1])

    def test_report_of_many_competitions(self):
        game = prepare_game()
        for position in range(1, 6):
            game.add_to_report(
                "competition_won" if position <= 3 else "competition_lost", NAME=f"N{position}",
                SPORT=game.first_sport, POSITION=position, MONEY=1000 if position <= 3 else 0)
        game.add_to_report("subsidy", MONEY=1)
        text = get_report_text(GAME=game)
        self.assertIn("3 podiums sur 5", text)
        self.assertIn("N1 (1), N2 (2), N3 (3)", text)
        self.assertEqual(len(text.split("\n\n")), 2)
        self.assertNotIn("[", text)


if __name__ == "__main__":
    unittest.main()
