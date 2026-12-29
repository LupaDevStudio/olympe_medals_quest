"""
Module referencing the main constants for the graphics of the application.

Constants
---------
"""

###############
### Imports ###
###############

### Local imports ###

from tools.data_structures import (
    STRENGTH,
    SPEED,
    TECHNIQUE,
    PRECISION,
    CHARM
)

#################
### Constants ###
#################

### Font sizes ###


class FontSize():
    def __init__(self) -> None:
        self.title = 17
        self.subtitle = 15.5
        self.label = 13.5
        self.small_label = 11.5

        self.big_button = 15.5
        self.button = 14

        self.coins_count = 13

        self.dialog = 18
        self.dialog_name = 23
        self.dialog_title = 17


FONTS_SIZES = FontSize()

# Multiplier of the size of the texts in the dialogs, for each option of the settings
DIALOG_SIZES = {"small": 0.85, "normal": 1, "large": 1.15, "very_large": 1.3}

### Colors ###


class Colors():
    def __init__(self) -> None:
        self.transparent_blue_olympe = (36 / 255, 122 / 255, 145 / 255, 0.5)
        self.blue_olympe = (36 / 255, 122 / 255, 145 / 255, 1)
        self.light_blue_olympe = (63 / 255, 158 / 255, 183 / 255, 1)
        self.blue_pressed_olympe = (22 / 255, 74 / 255, 87 / 255, 1)
        self.gray_disable = (82 / 255, 97 / 255, 112 / 255, 1)
        self.gray_pressed_disable = (56 / 255, 68 / 255, 80 / 255, 1)
        self.red = (214 / 255, 64 / 255, 69 / 255, 1)
        self.red_pressed = (128 / 255, 32 / 255, 40 / 255, 1)

        # Main action of each screen
        self.gold = (244 / 255, 190 / 255, 72 / 255, 1)
        self.gold_pressed = (166 / 255, 114 / 255, 26 / 255, 1)
        self.dark_blue = (12 / 255, 28 / 255, 44 / 255, 1)

        # Gains and expenses
        self.green_gain = (142 / 255, 230 / 255, 160 / 255, 1)
        self.red_expense = (255 / 255, 160 / 255, 150 / 255, 1)

        self.white = (1, 1, 1, 1)
        self.black = (0, 0, 0, 1)
        self.transparent = (0, 0, 0, 0)
        # Backgrounds of the cards, of the cards inside other cards and of the bars
        self.dark_transparent_black = (8 / 255, 20 / 255, 33 / 255, 0.88)
        self.transparent_black = (12 / 255, 28 / 255, 44 / 255, 0.8)
        self.card_in_card = (150 / 255, 195 / 255, 225 / 255, 0.1)
        self.popup = (14 / 255, 32 / 255, 50 / 255, 0.98)
        # Dialogs
        self.dialog = (8 / 255, 20 / 255, 33 / 255, 0.93)
        self.dialog_header = (24 / 255, 52 / 255, 76 / 255, 1)

        # Options to choose: background, and color of the current choice everywhere in the game
        self.segments = (6 / 255, 16 / 255, 27 / 255, 0.85)
        self.selected = self.blue_olympe

        # Lists of choices
        self.spinner = (28 / 255, 58 / 255, 82 / 255, 1)
        self.spinner_pressed = (20 / 255, 44 / 255, 64 / 255, 1)
        self.spinner_border = (1, 1, 1, 0.35)
        self.overlay = (4 / 255, 10 / 255, 18 / 255, 0.72)

        self.navigation = (8 / 255, 20 / 255, 33 / 255, 0.96)
        self.gray_text = (190 / 255, 207 / 255, 220 / 255, 1)

        # Thin borders, information labels and empty parts of the bars
        self.border = (1, 1, 1, 0.16)
        self.pill = (1, 1, 1, 0.1)
        self.track = (1, 1, 1, 0.16)
        self.portrait = (58 / 255, 104 / 255, 132 / 255, 1)

        # The other colors are reserved to the skills
        self.tier_rank_s = self.gold
        self.tier_rank_a = self.white
        self.tier_rank_b = self.white
        self.tier_rank_c = (214 / 255, 226 / 255, 235 / 255, 1)
        self.tier_rank_d = (214 / 255, 226 / 255, 235 / 255, 1)
        self.tier_rank_e = (168 / 255, 189 / 255, 205 / 255, 1)
        self.tier_rank_f = (168 / 255, 189 / 255, 205 / 255, 1)
        self.tier_rank_g = (134 / 255, 157 / 255, 175 / 255, 1)
        self.tier_rank_h = (96 / 255, 116 / 255, 134 / 255, 1)

        self.tier_ranks = {
            "S": self.tier_rank_s,
            "A": self.tier_rank_a,
            "B": self.tier_rank_b,
            "C": self.tier_rank_c,
            "D": self.tier_rank_d,
            "E": self.tier_rank_e,
            "F": self.tier_rank_f,
            "G": self.tier_rank_g,
            "H": self.tier_rank_h,
        }

        self.stats_strength = (235 / 255, 85 / 255, 92 / 255, 1)
        self.stats_speed = (50 / 255, 211 / 255, 241 / 255, 1)
        self.stats_technique = (32 / 255, 210 / 255, 101 / 255, 1)
        self.stats_precision = (253 / 255, 187 / 255, 45 / 255, 1)
        self.stats_charm = (212 / 255, 106 / 255, 255 / 255, 1)

        self.stats = {
            STRENGTH: self.stats_strength,
            SPEED: self.stats_speed,
            TECHNIQUE: self.stats_technique,
            PRECISION: self.stats_precision,
            CHARM: self.stats_charm
        }


COLORS = Colors()
COLOR_THOUGHT = "b4c3d1"

### Sizes ###

ICON_BUTTON_SIZE = 0.08

TOP_BAR_HEIGHT = 0.09
BOTTOM_BAR_HEIGHT = 0.09
NAVIGATION_BAR_HEIGHT = 0.085
TABS_HEIGHT = 0.06
BUTTON_BOTTOM_BAR_HEIGHT = 0.85
HEADER_HEIGHT = 50
SMALL_HEADER_HEIGHT = 35
BIG_HEADER_HEIGHT = 75
CHARACTER_HEIGHT = 100
MARGIN = 10
SMALL_MARGIN = 8
SKILL_HEIGHT = 30
# Line with the trait or the fatigue, and complete description of the trait
INFORMATION_HEIGHT = 20
TRAIT_HEIGHT = 50
# Biggest reduction of the font for the long titles of the cards
MIN_TITLE_RATIO = 0.8
STATE_ROW_HEIGHT = 24
MEDAL_HEIGHT = 45
BUTTON_HEIGHT = 40
BIG_BUTTON_HEIGHT = 65
ROOM_HEIGHT = 150
# Folded card of a room
SMALL_ROOM_HEIGHT = 65
SUBTITLE_HEIGHT = 25
# Ratio of the height of the screen
MAX_POPUP_HEIGHT = 0.85
LABEL_HEIGHT = 25

# Radius

RADIUS = 11
RADIUS_SMALL = 7
RADIUS_CARD = 14
RADIUS_PORTRAIT = 10

### Scrollview ###

SCROLLVIEW_WIDTH = 0.94
SCROLL_VIEW_SPACING_VERTICAL = 10

### Outlines ###

BUTTON_LINE_WIDTH = 0.75
LARGE_LINE_WIDTH = 1.1

### Positions ###

POS_HINT_LEFT_TOP_BUTTON = {"x": 0.05, "top": 0.975}
POS_HINT_LEFT_BOTTOM_BUTTON = {"x": 0.05, "y": 0.025}
POS_HINT_RIGHT_TOP_BUTTON = {"right": 0.95, "top": 0.975}
POS_HINT_RIGHT_BOTTOM_BUTTON = {"right": 0.95, "y": 0.025}
