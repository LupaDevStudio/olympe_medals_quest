"""
Check the texts and the tools of the interface.
"""

###############
### Imports ###
###############

### Python imports ###

import itertools
import re
import unittest
from functools import partial
from pathlib import Path
from unittest import mock

### Kivy imports ###

from kivy.base import EventLoop
from kivy.core.text import Label as CoreLabel
from kivy.lang import Builder
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

### Local imports ###

import test
from lupa_libraries.custom_widgets import (
    achievement_notification,
    calendar_animation,
    competition_animation
)
from lupa_libraries.custom_widgets._common import fit_text, wrap_text
from lupa_libraries.custom_widgets.custom_scrollview import ExactScrollEffect
from lupa_libraries.custom_widgets.framed_image import FramedImage
from lupa_libraries.custom_widgets.fatigue_bar import FatigueBar
from lupa_libraries.custom_widgets.olympe_panels import ChoiceCard, SegmentOption
from lupa_libraries.custom_widgets.olympe_widgets import (
    CharacterButtonWithIcon,
    CharacterSkillsLayout,
    CharacterStats,
    OlympeCard,
    SportBadge,
    SportLabelButton
)
from lupa_libraries.custom_widgets.olympe_popups import OlympeMessagePopup, OlympeYesNoPopup
from lupa_libraries.custom_widgets.pressed_buttons import PressedSpinner
from lupa_libraries.custom_widgets.sports_tree import get_sports_by_level
from lupa_libraries.dialog_generator.dialog_layout import DialogLayout
from screens.achievements import (
    CATEGORIES_ACHIEVEMENTS,
    get_best_progress,
    get_progress_text
)
from screens.athlete import AthleteScreen
from screens.game import DIALOG_FIRST_TRIP, GameScreen
from screens.planification import PlanificationScreen
from screens.recruit import RecruitScreen
from screens.sports_complex import SportsComplexScreen
from screens.team import TeamScreen
from screens.tutorial import CATEGORIES_TUTORIALS, TutorialScreen
from test.test_features import LEARNING_RATES, prepare_game
from tools.constants import (
    DIALOGS_DICT,
    TEXT
)
from tools.dilemmas import check_dilemma_conditions
from tools.data_structures import ACTIVITIES, EVENTS_DICT, SPORTS
from tools.goals import get_goal_text
from tools.graphics import COLORS, DIALOG_SIZES
from tools.olympe import (
    generate_athlete,
    get_activity_name_or_description,
    get_reputation_label
)
from tools.path import (
    BACKGROUND_FIGHT,
    PATH_ICONS,
    PATH_TEXT_FONT,
    PATH_TITLE_FONT,
    get_background_path
)

#################
### Constants ###
#################

PATH_PROJECT = Path(__file__).resolve().parents[1]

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

    def test_dialogs_display_their_last_line(self):
        root = Path(test.__file__).resolve().parent.parent
        directives = [
            line for line in (root / "main.kv").read_text(encoding="utf-8").splitlines()
            if line.startswith("#:import")]
        Builder.load_string("\n".join(directives))
        path = str(root / "lupa_libraries" / "dialog_generator" / "dialog_layout.kv")
        Builder.load_file(path)
        self.addCleanup(Builder.unload_file, path)

        layout = DialogLayout()
        layout.color_thought = "ffffff"
        # The label of the text is the only one with tags
        label = next(
            widget for widget in layout.ids.panel.children if getattr(widget, "markup", False))
        for width in range(440, 800, 9):
            layout.width = width
            layout.font_ratio = width / 254
            layout.ids.panel.width = width
            layout.dialog_text = "Heureusement, je travaille, moi. Voici mes fiches sur nos " \
                "adversaires. Points forts, points faibles, petit déjeuner."
            layout.format_text()
            layout.update_bubble_height()
            layout.text = layout.dialog_text
            label.texture_update()
            last_words = [word.text for word in label._label._cached_lines[-1].words]
            self.assertIn("déjeuner.", "".join(last_words), width)

    def test_size_of_the_dialogs(self):
        self.addCleanup(TEXT.change_language, TEXT.language)
        layout = DialogLayout(width=500, font_ratio=2)
        layout.dialog_text = "Phil ! " * 40
        list_heights = []
        for size, ratio in DIALOG_SIZES.items():
            for language in ("french", "english"):
                TEXT.change_language(language)
                self.assertIn(f"dialog_{size}", TEXT.settings)
            layout.text_ratio = ratio
            # The strip with the name follows the size of the text
            list_heights.append((layout.bubble_height, layout.header_height))
        self.assertEqual(list_heights, sorted(list_heights))
        self.assertEqual(len(set(list_heights)), len(DIALOG_SIZES))
        # The name and the title are as visible as the text
        self.assertGreater(layout.font_size_character_name, layout.font_size_text)
        self.assertGreaterEqual(layout.font_size_character_title, 0.9*layout.font_size_text)

    def test_badge_with_the_colors_of_the_sport(self):
        portrait = CharacterButtonWithIcon()
        self.assertIsNone(portrait.sport_badge)
        for sport_id, sport in SPORTS.items():
            portrait.main_sport = sport_id
            self.assertEqual(len(portrait.sport_badge.arcs), len(sport.stats))
        portrait.main_sport = ""
        self.assertIsNone(portrait.sport_badge)

        # The ranks do not use the colors of the skills
        self.assertTrue(set(COLORS.tier_ranks.values()).isdisjoint(COLORS.stats.values()))

    def test_categories_of_the_tutorials(self):
        list_ids = [
            tutorial_id for _, tutorials in CATEGORIES_TUTORIALS.values() for tutorial_id in tutorials]
        self.assertEqual(sorted(list_ids), sorted(TEXT.tutorial))
        self.assertEqual(set(CATEGORIES_TUTORIALS), set(TEXT.settings["tutorial_categories"]))
        for icon, _ in CATEGORIES_TUTORIALS.values():
            self.assertTrue(Path(PATH_ICONS + icon + ".png").exists(), icon)
        # The categories which are still unknown are hidden
        with mock.patch("screens.tutorial.get_known_tutorials", return_value=["fatigue", "money"]):
            self.assertEqual(
                TutorialScreen.get_categories(mock.Mock()),
                {"planning": ["fatigue"], "money": ["money"]})

    def test_achievements_screen(self):
        list_ids = [
            achievement_id for icons in CATEGORIES_ACHIEVEMENTS.values() for achievement_id in icons]
        self.assertEqual(sorted(list_ids), sorted(TEXT.achievements))
        list_icons = [
            icon for icons in CATEGORIES_ACHIEVEMENTS.values() for icon in icons.values()]
        self.assertEqual(len(list_icons), len(set(list_icons)))
        for icons in CATEGORIES_ACHIEVEMENTS.values():
            for icon in icons.values():
                self.assertTrue(Path(PATH_ICONS + icon + ".png").exists(), icon)

        # The best progress of all the games is displayed
        first_game, second_game = prepare_game(year=8), prepare_game(year=8)
        first_game.money, second_game.money = 250000, 1000
        first_game.medals = []
        for edition in range(1, 4):
            second_game.win_medal(
                sport_id=second_game.first_sport, athlete_id="", type="silver", edition=edition)
        with mock.patch("screens.achievements.USER_DATA", mock.Mock(
                game_1=first_game, game_2=None, game_3=second_game)):
            progress = get_best_progress()
        self.assertEqual(progress["money"], (250000, 1000000))
        self.assertEqual(progress["medals_10"][0], len(second_game.medals))
        self.assertEqual(get_progress_text("first_medal", 0, 1), "")
        self.assertEqual(get_progress_text("medals_10", 3, 10), "3 / 10")

    def test_arrow_at_the_end_of_the_text(self):
        layout = DialogLayout()
        layout.talking_text = mock.Mock(is_talking=True)
        layout.sound_mixer = mock.Mock()
        layout.dialog_text = "Phil!"
        self.assertEqual(layout.arrow_opacity, 0)
        # The first touch displays all the text, the second one goes to the next frame
        layout.pass_current_frame()
        self.assertEqual((layout.text, layout.arrow_opacity), ("Phil!", 1))
        layout.hide_end_of_text()
        self.assertEqual((layout.arrow_opacity, layout.arrow_offset), (0, 0))

    def test_rooms_are_hidden_before_their_introduction(self):
        game = prepare_game(year=8)
        screen = mock.Mock(GAME=game)

        def get_text() -> str:
            return "\n".join(
                detail["text"] for detail in
                SportsComplexScreen.get_info_from_sport_complex_level(screen, 2))

        game.seen_dialogs = ["simon_first_rooms", "ariane_interviews"]
        for room_id, dialog_id in (
                ("massage_room", "diana_massages"), ("secret_affairs_room", "narcisse_lobbying")):
            with self.subTest(room_id=room_id):
                name = TEXT.rooms[room_id]["name"]
                self.assertNotIn(name, get_text())
                game.seen_dialogs.append(dialog_id)
                self.assertIn(name, get_text())
        self.assertIn(TEXT.rooms["canteen"]["name"], get_text())

    def test_notifications_of_the_achievements(self):
        module = "lupa_libraries.custom_widgets.achievement_notification."
        notifier = achievement_notification.AchievementNotifier(
            dict_icons={achievement_id: achievement_id for achievement_id in TEXT.achievements})
        notifier.show = mock.Mock()
        game = prepare_game()
        game.competition_results, game.notifications_list = [{}], []
        manager = mock.Mock(spec=achievement_notification.ScreenManager, current="dialog")
        manager.current_screen = mock.Mock(font_ratio=1)
        new_achievements = ["money", "removed_achievement", "team_5"]
        with mock.patch(module + "USER_DATA", mock.Mock(
                new_achievements=new_achievements)), \
                mock.patch(module + "SHARED_DATA", mock.Mock(GAME=game)), \
                mock.patch(module + "Window", mock.Mock(children=[manager])) as window:
            # The dialogs, the results and the animations are not disturbed
            notifier.update()
            manager.current = "game"
            notifier.update()
            game.competition_results = []
            window.children = [mock.Mock(is_animation=True), manager]
            notifier.update()
            notifier.show.assert_not_called()

            window.children = [manager]
            for _ in range(4):
                notifier.update()
            self.assertEqual(
                [call.kwargs["icon"] for call in notifier.show.call_args_list],
                ["money", "team_5"])
            self.assertEqual(new_achievements, [])

            # Only one notification for many achievements
            new_achievements += list(TEXT.achievements)[:6]
            notifier.update()
            self.assertEqual(notifier.show.call_count, 3)
            self.assertIn("6", notifier.show.call_args.kwargs["title"])
            self.assertEqual(new_achievements, [])

    def test_background_of_the_main_menu(self):
        self.assertIn(DIALOG_FIRST_TRIP, EVENTS_DICT["story"])
        # The closest image is used until this one is created
        fight = Path(get_background_path(BACKGROUND_FIGHT)).stem
        for year, trimester, notifications, background in (
                (3, 1, ["a", "b"], "office"), (4, 2, [], None), (4, 3, ["olympe_fight"], fight),
                (4, 3, [DIALOG_FIRST_TRIP], None), (8, 3, [], fight), (8, 4, [], None),
                (4, 4, ["olympe_post_fight_gold", "olympe_medals_pavilion"], fight),
                (4, 4, ["olympe_medals_pavilion"], None),
                (9, 3, [], None)):
            with self.subTest(year=year, trimester=trimester, notifications=notifications):
                game = prepare_game(year=year)
                game.trimester, game.notifications_list = trimester, notifications
                screen = mock.Mock(GAME=game)
                GameScreen.update_background(screen)
                list_paths = [call.args[0] for call in screen.set_back_image_path.call_args_list]
                self.assertEqual(
                    [Path(path).stem for path in list_paths],
                    [] if background is None else [background])

    def test_tutorials_are_not_displayed_in_popups(self):
        game = prepare_game(year=9)
        game.trimester_report, game.competition_results = [], []
        # Some tutorials are already told by the dialogs, or explained in another screen
        game.notifications_list, game.pending_tutorials = [], ["fire", "injury", "endless"]
        game.hurt_athlete(athlete=game.team[0], health_type="injury", time_absent=2)
        screen = mock.Mock(GAME=game, dilemma_effects="")
        with mock.patch("screens.game.USER_DATA"), \
                mock.patch("screens.game.play_report_effect"):
            for _ in range(4):
                GameScreen.display_pending_popups(screen)
        report, tutorial = [
            call.kwargs["text"] for call in screen.create_message_popup.call_args_list]
        self.assertIn(game.team[0].full_name, report)
        self.assertEqual(tutorial, TEXT.tutorial["endless"]["text"])
        self.assertEqual(game.pending_tutorials, ["injury"])

    def test_filters_of_the_recruits_do_not_disappear(self):
        game = prepare_game(year=8)
        athletes = [generate_athlete(GAME=game) for _ in range(4)]
        layout = mock.Mock()
        screen = mock.Mock(GAME=game, sport_filter="", font_ratio=1)
        screen.ids.filters_layout = layout
        for number_athletes in range(5):
            with self.subTest(number_athletes=number_athletes):
                game.recrutable_athletes = athletes[:number_athletes]
                with mock.patch("screens.recruit.IconOption"):
                    RecruitScreen.update_filters(screen)
                self.assertEqual(screen.can_sort, number_athletes >= 2)

    def test_choices_are_applied_once(self):
        # The popups are still displayed during the animation following the first touch
        for popup_class, choice in (
                (OlympeYesNoPopup, "confirm"), (OlympeYesNoPopup, "cancel"),
                (OlympeMessagePopup, "confirm")):
            with self.subTest(popup_class=popup_class.__name__, choice=choice):
                popup = mock.Mock(is_closing=False)
                popup.dismiss.side_effect = lambda: setattr(popup, "is_closing", True)
                popup.close = partial(popup_class.close, popup)
                for _ in range(2):
                    getattr(popup_class, choice)(popup)
                getattr(popup, f"{choice}_function").assert_called_once_with()

    def test_trimester_without_any_athlete(self):
        game = prepare_game(number_athletes=2, year=9)
        game.trimester, game.money, game.notifications_list, game.dilemma = 1, 50000, [], {}
        recruit, last_athlete = game.team
        recruit.recruit_price = 10000
        game.recrutable_athletes = [recruit]
        for team, money, trimester, next_step in (
                ([last_athlete], 50000, 1, "plan"), ([], 50000, 1, "recruit"),
                ([], 50000, 4, "recruit"), ([], 500, 1, "plan")):
            with self.subTest(team=len(team), money=money):
                game.team, game.money, game.trimester = team, money, trimester
                screen = mock.Mock(GAME=game, my_text=TEXT.game)
                with mock.patch("screens.game.must_choose_sport", return_value=False):
                    GameScreen.update_next_step(screen)
                self.assertEqual(screen.next_step, next_step)
                # The planning cannot be validated from its own screen either
                screen = mock.Mock(GAME=game)
                screen.check_waiting_character.return_value = False
                screen.get_warnings.return_value = []
                with mock.patch("screens.planification.must_choose_sport", return_value=False):
                    PlanificationScreen.ask_validate_planning(screen)
                self.assertEqual(screen.validate_planning.called, next_step == "plan")

        # The last athlete cannot be fired
        for team in ([last_athlete], [last_athlete, recruit]):
            game.team = team
            screen = mock.Mock(GAME=game, athlete=last_athlete)
            AthleteScreen.ask_fire_athlete(screen)
            self.assertEqual(screen.create_yes_no_popup.called, len(team) == 2)
            self.assertEqual(screen.create_message_popup.called, len(team) == 1)

    def test_place_of_the_prodigy(self):
        game = prepare_game(number_athletes=4, year=9)
        for number_athletes, dilemma_id, is_reserved in (
                (4, "talent_scout", True), (3, "talent_scout", False), (4, "simon_leak", False),
                (4, None, False)):
            with self.subTest(number_athletes=number_athletes, dilemma_id=dilemma_id):
                game.team = game.team[:1] * number_athletes
                game.dilemma = {} if dilemma_id is None else {"id": dilemma_id, "athlete_id": ""}
                self.assertEqual(game.max_athletes, 5)
                screen = mock.Mock(GAME=game)
                RecruitScreen.ask_recruit_athlete(screen, athlete=game.team[0])
                self.assertEqual(screen.create_message_popup.called, is_reserved)
                self.assertEqual(screen.create_yes_no_popup.called, not is_reserved)
        # This decision never occurs when the team is already full
        game.team = game.team[:1] * 5
        self.assertFalse(check_dilemma_conditions(GAME=game, dilemma_id="talent_scout"))

    def test_rooms_already_bought_are_displayed(self):
        game = prepare_game(year=8)
        game.seen_dialogs = ["simon_first_rooms", "ariane_interviews"]
        game.money = 10**6
        screen = mock.Mock(GAME=game)
        for name in ("get_cards_for_sale", "get_owned_cards", "get_info_from_room_level"):
            method = getattr(SportsComplexScreen, name)
            getattr(screen, name).side_effect = partial(method, screen)

        # Each room is displayed only once, whether something can still be bought or not
        def check_cards(for_sale: set[str], owned: set[str]) -> None:
            self.assertEqual(set(screen.get_cards_for_sale()), for_sale)
            self.assertEqual(set(screen.get_owned_cards()), owned)
            list_cards = SportsComplexScreen.get_list_cards(screen)
            self.assertEqual(len(list_cards), len(set(list_cards)))
            self.assertLessEqual(for_sale | owned, set(list_cards))

        rooms = set(game.available_rooms)
        self.assertIn("conference_room", rooms)
        check_cards(rooms, {"sports_complex"})
        for room_id in sorted(rooms):
            game.buy_sports_complex(room_id=room_id)
        check_cards(set(), {"sports_complex"} | rooms)

        # The next level is not in the same part of the list anymore
        game.sports_complex.current_level = 2
        self.assertIn("canteen", screen.get_cards_for_sale())
        self.assertNotIn("canteen", screen.get_owned_cards())
        self.assertEqual(SportsComplexScreen.get_level_text(
            screen, "canteen", level=2, is_owned=False), "Niveau 1 -> 2")

        # The interviews of the first level, then the sponsors and their contracts
        game.buy_sports_complex(room_id="conference_room")
        details = SportsComplexScreen.get_info_from_owned_room(screen, "conference_room")
        self.assertEqual(len(details), 3)

    def test_bars_of_a_competition_climb_until_their_points(self):
        climb_duration = \
            competition_animation.START_DURATION + competition_animation.CLIMB_DURATION
        heights = [
            competition_animation.get_climb_height(climb_duration * index / 100)
            for index in range(101)]
        self.assertEqual(heights, sorted(heights))
        self.assertEqual((heights[0], heights[-1]), (0, 1))

        # The final height and the points displayed during the climb use the same scale
        animation = mock.Mock(min_points=412, max_points=718)
        for points in (412, 500, 717, 718):
            height = competition_animation.CompetitionAnimation.get_final_height(
                animation, points)
            self.assertLessEqual(height, 1)
            self.assertAlmostEqual(
                competition_animation.CompetitionAnimation.get_points(animation, height),
                points, delta=1)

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

    def test_long_texts_on_two_lines(self):
        for language in ("french", "english"):
            self.addCleanup(TEXT.change_language, TEXT.language)
            TEXT.change_language(language)
            for activity_id in ACTIVITIES:
                name = get_activity_name_or_description(activity_id)
                for width in (90, 130, 300):
                    size, text = wrap_text(name, PATH_TEXT_FONT, 17, width, 33)
                    label = CoreLabel(font_name=PATH_TEXT_FONT, font_size=size)
                    with self.subTest(name=name, width=width):
                        lines = text.split("\n")
                        self.assertLessEqual(len(lines), 2)
                        for line in lines:
                            self.assertLessEqual(label.get_extents(line)[0], width + 3)
                        # The end is only hidden if there is not enough space
                        if "..." not in text:
                            self.assertEqual(text.replace("\n", " "), name)
                        if width == 300:
                            self.assertNotIn("...", text)
        self.assertEqual(wrap_text("Fatigue\n4 %", PATH_TEXT_FONT, 10, 200, 40)[1], "Fatigue\n4 %")
        self.assertTrue(wrap_text("word " * 30, PATH_TEXT_FONT, 17, 130, 33)[1].endswith("..."))

    def test_symbol_of_the_money(self):
        for language in ("french", "english"):
            for name in (language, f"dialogs_{language}"):
                content = (PATH_PROJECT / f"resources/languages/{name}.json").read_text(
                    encoding="utf-8")
                self.assertNotIn("$", content)
                self.assertNotIn("dollar", content)
                # The symbol is always after the amount
                self.assertIsNone(re.search(r"¤[\d@€\[]", content))
        self.assertEqual(TEXT.add_currency("9,4 k"), "9,4 k\u00a0¤")
        self.assertIn("\u00a0¤", TEXT.objectives["advance"])
        self.assertEqual(
            get_goal_text({"type": "money", "target": 150000}),
            "Avoir 150\u00a0000\u00a0¤ dans les caisses")
        # The coin only exists in the fonts of the game
        for path in (PATH_TEXT_FONT, PATH_TITLE_FONT):
            coin = CoreLabel(font_name=path, font_size=50).get_extents("¤")
            old_path = path.replace("ElysiaSans", "Oxanium")
            self.assertNotEqual(
                coin, CoreLabel(font_name=old_path, font_size=50).get_extents("¤"))

    def test_number_of_followers(self):
        self.addCleanup(TEXT.change_language, TEXT.language)
        for language, separator in (("french", ","), ("english", ".")):
            TEXT.change_language(language)
            for reputation, text in (
                    (0, "0"), (0.4, "400"), (0.9999, "1 k"), (8.42, f"8{separator}4 k"), (84.3, "84 k"),
                    (321.4, "321 k"), (999.8, "1 M"), (1000, "1 M"), (-5, "-5 k")):
                with self.subTest(language=language, reputation=reputation):
                    self.assertEqual(
                        TEXT.format_followers(reputation).replace("\u00a0", " "), text)
            # The small variations stay visible
            self.assertIn(f"99{separator}2", get_reputation_label(99.2, 99.4))
            self.assertNotIn(separator, get_reputation_label(99.2, 105))

    def test_sort_of_the_team_by_reputation(self):
        game = prepare_game()
        athlete = game.team[0]
        athlete.reputation = 321.4
        for modes, sort_key in ((["reputation"], "reputation"), ([], "level")):
            game.unlocked_modes = modes
            screen = mock.Mock(GAME=game, sort_key=sort_key)
            # The reputation is introduced during the story
            self.assertEqual("reputation" in TeamScreen.get_sorts(screen), modes != [])
            information = TeamScreen.get_information(screen, athlete=athlete)
            self.assertEqual("321" in information, sort_key == "reputation")

    def test_months_of_the_trimesters(self):
        self.assertEqual(TEXT.get_months(trimester=3), ["Juillet", "Août", "Septembre"])
        self.assertEqual(TEXT.get_months(trimester=4, is_short=True), ["Oct.", "Nov.", "Déc."])


class TestWidgets(unittest.TestCase):

    def test_lists_stop_exactly_at_their_ends(self):
        for velocity, end in ((3000, 0), (-3000, -900)):
            for fps in (20, 60):
                with self.subTest(end=end, fps=fps):
                    # The limits of the vertical lists are in this order
                    effect = ExactScrollEffect(min=0, max=-900, value=-450, velocity=velocity)
                    for _ in range(10 * fps):
                        effect.update_velocity(1 / fps)
                    self.assertEqual(effect.value, end)

    def test_spinner_only_confirms_the_changes(self):
        confirm = mock.Mock()
        spinner = PressedSpinner(text="a", values=["a", "b"], confirm_function=confirm)
        spinner.select_value(spinner.dropdown, "a")
        confirm.assert_not_called()
        spinner.select_value(spinner.dropdown, "b")
        confirm.assert_called_once_with("b")
        self.assertEqual(spinner.text, "b")

    def release(self, widget) -> None:
        """
        Release a widget as if the user had touched its center.
        """
        widget.last_touch = mock.Mock(x=widget.center_x, y=widget.center_y)
        widget.on_release()

    @mock.patch("lupa_libraries.custom_widgets.framed_image.play_effect")
    @mock.patch("lupa_libraries.custom_widgets.olympe_widgets.play_effect")
    def test_images_without_function_are_not_buttons(self, play_portrait, play_image):
        for widget_class, play_effect in (
                (CharacterButtonWithIcon, play_portrait), (FramedImage, play_image)):
            with self.subTest(widget_class=widget_class.__name__):
                self.release(widget_class())
                play_effect.assert_not_called()
                function = mock.Mock()
                self.release(widget_class(release_function=function))
                play_effect.assert_called_once_with("click")
                function.assert_called_once_with()

    def load_graphics(self) -> None:
        """
        Load the description of the cards, only for the current test.
        """
        # The constants are imported by the main file, which also creates the screens
        directives = [
            line for line in (PATH_PROJECT / "main.kv").read_text(encoding="utf-8").splitlines()
            if line.startswith("#:")]
        Builder.load_string("\n".join(directives))
        list_files = [
            f"lupa_libraries/custom_widgets/{name}.kv" for name in (
                "pressed_buttons", "money_layout", "surronded_label", "fatigue_bar",
                "olympe_widgets")]
        for file_name in list_files:
            path = str(PATH_PROJECT / file_name)
            Builder.load_file(path)
            self.addCleanup(Builder.unload_file, path)

    def test_bar_of_the_fatigue(self):
        for fatigue, color in ((0, COLORS.green_gain), (0.5, COLORS.gold), (0.7, COLORS.red)):
            bar = FatigueBar(fatigue=fatigue)
            self.assertEqual((bar.kept_ratio, bar.change_ratio), (fatigue, fatigue))
            self.assertEqual(tuple(bar.kept_color), color)
        # The variation is displayed after the current fatigue, or inside it
        for new_fatigue, ratios, color in (
                (0.6, (0.5, 0.6), COLORS.gold), (0.9, (0.5, 0.9), COLORS.red),
                (0.2, (0.2, 0.5), COLORS.green_gain)):
            bar = FatigueBar(fatigue=0.5, new_fatigue=new_fatigue)
            self.assertEqual((bar.kept_ratio, bar.change_ratio), ratios)
            self.assertEqual(tuple(bar.change_color), color)

    def test_hidden_parts_of_the_cards_are_not_created(self):
        self.load_graphics()
        card = OlympeCard(header_mode=True, header_text="title")
        self.assertEqual(card.header_parts, {})
        # The parts follow the properties of the card, below its content
        card.icon_mode = True
        content = Widget()
        card.add_widget(content)
        card.button_mode = True
        self.assertEqual(set(card.header_parts), {"icon_mode", "button_mode"})
        self.assertIs(card.children[0], content)
        card.icon_mode = False
        self.assertEqual(set(card.header_parts), {"button_mode"})

    def test_long_titles_are_not_behind_the_buttons(self):
        self.load_graphics()
        self.addCleanup(TEXT.change_language, TEXT.language)
        sizes = set()
        for language in ("french", "english"):
            TEXT.change_language(language)
            for room in TEXT.rooms.values():
                title = TEXT.sports_complex["room"].replace("[ROOM]", room["name"]).replace(
                    "[LEVEL]", TEXT.general["level"] + " 1")
                # Same size as on a phone
                card = OlympeCard(
                    header_mode=True, header_text=title, icon_mode=True,
                    size_hint=(None, None), size=(309, 300))
                for _ in range(3):
                    EventLoop.idle()
                label = card.ids.label
                sizes.add(card.title_ratio)
                with self.subTest(title=title):
                    self.assertGreater(label.width, 0)
                    self.assertLessEqual(
                        label.right, card.width - card.icon_width - 0.025 * card.width)
                    self.assertLessEqual(label.height, card.header_height)
        # Only the long ones are reduced
        self.assertIn(1, sizes)
        self.assertLess(min(sizes), 1)

    def test_names_of_the_skills_do_not_cover_the_flames(self):
        self.load_graphics()
        self.addCleanup(TEXT.change_language, TEXT.language)
        for language, learning_rate, show_level_up in itertools.product(
                ("french", "english"), LEARNING_RATES, (True, False)):
            TEXT.change_language(language)
            # Same size as on the schedule of an athlete
            layout = CharacterSkillsLayout(
                skills_dict={
                    sport_id: {"points": 25, "learning_rate": learning_rate}
                    for sport_id in SPORTS},
                show_level_up=show_level_up, size_hint=(None, None), size=(270, 30 * len(SPORTS)))
            for _ in range(3):
                EventLoop.idle()
            labels = [child for child in layout.children if isinstance(child, Label)]
            stats = [child for child in layout.children if isinstance(child, CharacterStats)]
            self.assertEqual(len(labels), len(SPORTS))
            for label, widget in zip(labels, stats):
                first_icon = min(
                    [widget.ids.rank_indicator.x] +
                    [child.x for child in widget.children if isinstance(child, Image)])
                with self.subTest(text=label.text, learning_rate=learning_rate):
                    self.assertLess(label.right, widget.x + first_icon)
                    self.assertLessEqual(label.texture_size[0], label.width + 1)
                    # The whole name is visible
                    self.assertFalse(fit_text(
                        label.text, label.font_name, layout.font_size,
                        label.width - label.padding[0], label.height)[1])

    def test_tabs_of_the_sports(self):
        for language in ("french", "english"):
            self.addCleanup(TEXT.change_language, TEXT.language)
            TEXT.change_language(language)
            for sport_id in SPORTS:
                tab = SportLabelButton(sport_id=sport_id)
                label = next(child for child in tab.children if isinstance(child, Label))
                badge = next(child for child in tab.children if isinstance(child, SportBadge))
                label.texture_update()
                with self.subTest(sport_id=sport_id, language=language):
                    self.assertEqual(label.text, TEXT.sports[sport_id]["name"])
                    # The name does not cover the icon
                    self.assertGreater(label.x, badge.right)
                    self.assertLessEqual(label.texture_size[0], label.width + 2)
                    self.assertLess(label.right, tab.width)

    def test_selected_options_do_nothing(self):
        for widget_class in (SportLabelButton, SegmentOption, ChoiceCard):
            with self.subTest(widget_class=widget_class.__name__):
                function = mock.Mock()
                self.release(widget_class(is_selected=True, release_function=function))
                function.assert_not_called()
                self.release(widget_class(is_selected=False, release_function=function))
                function.assert_called_once_with()

    def test_tree_of_sports_is_a_loop(self):
        levels = get_sports_by_level()
        for level, list_sports in enumerate(levels):
            # The levels have the same length, to come back together
            self.assertEqual(len(list_sports), len(levels[0]))
            for index, sport_id in enumerate(list_sports):
                requirements = SPORTS[sport_id].requirements
                if level > 0:
                    # Each sport is linked to the two closest ones below it
                    previous = levels[level - 1]
                    self.assertEqual(
                        set(requirements),
                        {previous[index], previous[(index + 1) % len(previous)]})

    def test_calendar_shows_all_the_months_and_finishes_once(self):
        for trimester, days in enumerate(((31, 28, 31), (30, 31, 30), (31, 31, 30), (31, 30, 31))):
            with self.subTest(trimester=trimester + 1):
                self.check_calendar(first_month=3 * trimester, days=days)

    def check_calendar(self, first_month: int, days: tuple[int, int, int]) -> None:
        on_finish = mock.Mock()
        months = ["first", "second", "third", "next"]
        pages = [mock.Mock(x=0, y=0, width=1, height=1, day=1) for _ in months]
        calendar = mock.Mock(
            months=months, first_month=first_month, pages=pages, index_month=0, time_month=0, is_finished=False,
            on_finish=on_finish)
        calendar.finish = lambda: calendar_animation.CalendarAnimation.finish(calendar)
        with mock.patch.object(calendar_animation, "Animation"), \
                mock.patch.object(calendar_animation, "play_effect"):
            for _ in range(60):
                calendar_animation.CalendarAnimation.update(calendar, 0.05)
        self.assertEqual([page.day for page in pages], [*days, 1])
        on_finish.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
