"""
Module to create a custom scrollview with appropriate colors and size.
"""

##############
### Import ###
##############

### Python imports ###

from functools import lru_cache, partial
from itertools import islice
from typing import Callable, Iterator

### Kivy imports ###

from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (
    Color,
    Ellipse,
    Line,
    PopMatrix,
    PushMatrix,
    Rectangle,
    RoundedRectangle,
    Translate
)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivy.core.window import Window
from kivy.properties import (
    AliasProperty,
    BooleanProperty,
    StringProperty,
    NumericProperty,
    ColorProperty,
    ObjectProperty,
    ListProperty
)

### Local imports ###

from tools.constants import (
    FPS,
    TEXT
)
from tools.data_structures import (
    Medal,
    Athlete,
    LEARNING_RATE_DOUBLE_FLAME,
    LEARNING_RATE_FLAME,
    SPORTS,
    convert_points_to_tier_rank
)
from tools.olympe import (
    convert_ratio_to_percentage,
    get_activity_name_or_description
)
from tools.graphics import (
    FONTS_SIZES,
    COLORS,
    HEADER_HEIGHT,
    LARGE_LINE_WIDTH,
    BUTTON_LINE_WIDTH,
    SUBTITLE_HEIGHT,
    LABEL_HEIGHT,
    MEDAL_HEIGHT,
    BIG_HEADER_HEIGHT,
    CHARACTER_HEIGHT,
    SKILL_HEIGHT,
    INFORMATION_HEIGHT,
    TRAIT_HEIGHT,
    MIN_TITLE_RATIO,
    MARGIN,
    BUTTON_HEIGHT,
    RADIUS_SMALL,
    RADIUS_CARD
)
from tools.path import (
    PATH_TITLE_FONT,
    PATH_TEXT_FONT,
    PATH_ICONS,
    PATH_SPORTS_ICONS,
    PATH_CHARACTERS_IMAGES
)
from tools.sounds import play_effect
from ._common import fit_text
from .fatigue_bar import UNKNOWN_FATIGUE
from .money_layout import MoneyLayout
from .pressed_buttons import (
    IconPressedButton,
    PressedButton
)
from .surronded_label import SurroundedLabel

#################
### Constants ###
#################

# Position of the rank and width of each flame before it, compared to the widget with the bars
X_RANK_STATS = 0.2
WIDTH_FLAME_STATS = 0.09
WIDTH_STATS = 0.6
RADIUS_STAT_BAR = 2
# Size of the badge with the best sport, compared to the portrait
# Tabs of the sports
SIZE_ICON_TAB = 34
MARGIN_TAB = 10
SIZE_SPORT_BADGE = 0.4
# Position of its center, so that it partly goes out of the portrait and does not hide the athlete
POSITION_SPORT_BADGE = 0.92
# Colors of the skills on the left of their names: width, and space until the name
WIDTH_COLOR_SKILL = 4
OFFSET_COLOR_SKILL = 10
# Opacity of the skills which are useless in the best sport of the athlete
OPACITY_USELESS_SKILL = 0.5

#################
### Functions ###
#################


def create_information_label(text: str, font_ratio: float) -> Label:
    """
    Create a label to fill a scrollview, whose height depends on its text.

    Parameters
    ----------
    text : str
        Text to display.
    font_ratio : float
        Font ratio of the screen.

    Returns
    -------
    Label
        Label to add in the scrollview.
    """
    label = Label(
        text=text,
        font_size=FONTS_SIZES.label * font_ratio,
        font_name=PATH_TEXT_FONT,
        color=COLORS.white,
        size_hint=(1, None),
        halign="left",
        valign="middle",
        padding=(MARGIN * font_ratio, MARGIN * font_ratio)
    )
    label.bind(width=lambda widget, width: setattr(
        widget, "text_size", (width, None)))
    label.bind(texture_size=lambda widget, size: setattr(
        widget, "height", size[1]))
    return label

#######################
### General widgets ###
#######################


class SportBadge(RelativeLayout):
    """
    Icon of a sport, surrounded by the colors of the skills that it needs.
    """

    def __init__(self, sport_id: str, **kwargs) -> None:
        kwargs.setdefault("size_hint", (SIZE_SPORT_BADGE, SIZE_SPORT_BADGE))
        kwargs.setdefault(
            "pos_hint", {"center_x": POSITION_SPORT_BADGE, "center_y": POSITION_SPORT_BADGE})
        super().__init__(**kwargs)

        stats = SPORTS[sport_id].stats
        with self.canvas.before:
            Color(rgba=COLORS.dark_blue)
            self.background = Ellipse()
            self.arcs = []
            for stat in stats:
                Color(rgba=COLORS.stats[stat])
                self.arcs.append(Line(cap="none"))
        self.add_widget(Image(
            source=PATH_SPORTS_ICONS + sport_id + ".png",
            size_hint=(0.7, 0.7),
            pos_hint={"center_x": 0.5, "center_y": 0.5}))
        self.bind(size=self.update_canvas)
        self.update_canvas()

    def update_canvas(self, *_) -> None:
        size = min(self.size)
        line_width = 0.045 * size
        radius = size / 2 - line_width
        center = (self.width / 2, self.height / 2)
        self.background.pos = (center[0] - size / 2, center[1] - size / 2)
        self.background.size = (size, size)
        # One arc for each skill, beginning at the top
        angle = 360 / len(self.arcs)
        for index, arc in enumerate(self.arcs):
            arc.width = line_width
            arc.circle = (*center, radius, index * angle, (index + 1) * angle)


class CharacterButtonWithIcon(ButtonBehavior, RelativeLayout):
    """
    A portrait, which is a button only if it has a function.
    """

    ### Image settings ###

    image_source = StringProperty()

    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    ### Icon settings ###

    icon_mode = BooleanProperty(False)
    icon_flashing_mode = BooleanProperty(False)
    icon_position = ObjectProperty({"x": 0.05, "top": 0.95})
    icon_source = StringProperty(PATH_ICONS + "idea.png")

    ### Colors ###

    icon_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.portrait)
    line_color = ColorProperty(COLORS.white)

    ### Button behavior ###

    release_function = ObjectProperty(None, allownone=True)

    def get_can_be_pressed(self) -> bool:
        return self.release_function is not None and not self.disable_button

    can_be_pressed = AliasProperty(
        get_can_be_pressed, None, bind=["release_function", "disable_button"])
    disable_button = BooleanProperty(False)

    size_hint_character = ObjectProperty((None, 0.9))
    line_width = NumericProperty(LARGE_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def __init__(self, **kwargs):
        self.always_release = True
        self.sport_badge: SportBadge | None = None
        super().__init__(**kwargs)
        self.bind(pos=self.update_badge_position)
        self.update_badge_position()

    def on_main_sport(self, *_) -> None:
        # The badge is only created for the athletes
        if self.sport_badge is not None:
            self.remove_widget(self.sport_badge)
            self.sport_badge = None
        if self.main_sport != "":
            self.sport_badge = SportBadge(sport_id=self.main_sport)
            # Drawn after the frame, which cuts everything that goes out of it
            with self.canvas.after:
                PushMatrix()
                self.badge_position = Translate(*self.pos)
            self.add_widget(self.sport_badge, canvas="after")
            with self.canvas.after:
                PopMatrix()

    def update_badge_position(self, *_) -> None:
        if self.sport_badge is not None:
            self.badge_position.xy = self.pos

    def trigger_icon_flashing(self):
        if not self.icon_mode:
            self.ids.icon.opacity = 0
        else:
            self.ids.icon.opacity = 1

        if self.icon_flashing_mode:
            self.opacity_state = -1
            self.opacity_rate = 0.05

            self.stop_icon_flashing()
            # Schedule the update for the text opacity effect
            Clock.schedule_interval(self.update_icon_opacity, 1 / FPS)

    def stop_icon_flashing(self):
        try:
            # Unschedule the clock update
            Clock.unschedule(self.update_icon_opacity, 1 / FPS)
            if self.icon_mode:
                self.ids.icon.opacity = 1
            else:
                self.ids.icon.opacity = 0
        except:
            pass

    def update_icon_opacity(self, *args):
        self.ids.icon.opacity += self.opacity_state * self.opacity_rate
        if self.ids.icon.opacity < 0 or self.ids.icon.opacity > 1:
            self.opacity_state = -self.opacity_state

    def on_press(self):
        pass

    def on_release(self):
        if self.collide_point(self.last_touch.x, self.last_touch.y) and self.can_be_pressed:
            self.stop_icon_flashing()
            play_effect("click")
            self.release_function()


class HeaderPart:
    """
    Optional part of the header of a card, whose properties come from the card.
    """

    card = ObjectProperty()


class HeaderPortrait(HeaderPart, CharacterButtonWithIcon):
    pass


class HeaderImage(HeaderPart, Image):
    pass


class HeaderLeftLabel(HeaderPart, SurroundedLabel):
    pass


class HeaderMoney(HeaderPart, MoneyLayout):
    pass


class HeaderArrow(HeaderPart, Image):
    pass


class HeaderButton(HeaderPart, PressedButton):
    pass


class HeaderRightLabel(HeaderPart, SurroundedLabel):
    pass


class HeaderIconButton(HeaderPart, IconPressedButton):
    pass


@lru_cache(maxsize=512)
def get_text_width(text: str, font_name: str) -> float:
    """
    Get the width of the longest line of a text, divided by the size of the font.
    """
    font_size = 50
    label = CoreLabel(font_size=font_size, font_name=font_name)
    return max(label.get_extents(line)[0] for line in text.split("\n")) / font_size


class OlympeCard(RelativeLayout):
    """
    Card with a header, whose optional parts are only created when they are needed.
    """

    # Property displaying each part of the header
    HEADER_PARTS = {
        "image_mode": HeaderPortrait,
        "first_icon_mode": HeaderImage,
        "left_surrounded_label_mode": HeaderLeftLabel,
        "money_mode": HeaderMoney,
        "arrow_mode": HeaderArrow,
        "button_mode": HeaderButton,
        "right_surrounded_label_mode": HeaderRightLabel,
        "icon_mode": HeaderIconButton
    }


    header_mode = BooleanProperty(False)
    icon_mode = BooleanProperty(False)
    foldable_mode = BooleanProperty(False)
    image_mode = BooleanProperty(False)
    money_mode = BooleanProperty(False)
    # Arrow on the right, for the cards that can be pressed
    arrow_mode = BooleanProperty(False)
    button_mode = BooleanProperty(False)
    left_surrounded_label_mode = BooleanProperty(False)
    first_icon_mode = BooleanProperty(False)
    right_surrounded_label_mode = BooleanProperty(False)

    header_height = NumericProperty(HEADER_HEIGHT)
    header_text = StringProperty()

    icon_source = StringProperty()
    icon_function = ObjectProperty(lambda: 1 + 1)
    icon_button_color = ColorProperty(COLORS.blue_olympe)
    icon_button_color_pressed = ColorProperty(COLORS.blue_pressed_olympe)
    size_hint_y_icon = NumericProperty(0.6)
    icon_width = NumericProperty()

    is_folded = BooleanProperty(False)
    keep_line_folded = BooleanProperty(False)

    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    has_icon_in_image = BooleanProperty(False)
    icon_in_image_source = StringProperty(PATH_ICONS + "hurt.png")
    icon_in_image_position = ObjectProperty({"x": 0.05, "top": 0.95})
    image_release_function = ObjectProperty(None, allownone=True)

    money_amount = NumericProperty()
    money_size_hint = ObjectProperty((0.25, 0.5))
    money_minus_mode = BooleanProperty(False)
    money_plus_mode = BooleanProperty(False)

    button_text = StringProperty()
    button_release_function = ObjectProperty(lambda: 1 + 1)
    button_disable_button = BooleanProperty(False)
    button_color = ColorProperty(COLORS.blue_olympe)
    button_pressed_color = ColorProperty(COLORS.blue_pressed_olympe)

    left_label = StringProperty()
    right_label = StringProperty()

    first_icon_source = StringProperty()
    first_icon_color = ColorProperty(COLORS.white)

    font_ratio = NumericProperty(1)

    line_offset_vertical = NumericProperty(8)
    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    line_color = ColorProperty(COLORS.border)
    background_color = ColorProperty(COLORS.transparent_black)
    radius = NumericProperty(RADIUS_CARD)

    font_size = NumericProperty(FONTS_SIZES.subtitle)
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)
    # Space for the title before the parts on the right, and reduction of its font to respect it
    title_width = NumericProperty()
    title_ratio = NumericProperty(1)

    def __init__(self, **kw):
        self.header_parts = {}
        super().__init__(**kw)
        for name in ("title_width", "header_text", "font_size", "font_ratio", "text_font_name"):
            self.fbind(name, self.update_title_ratio)
        self.update_title_ratio()
        for mode in self.HEADER_PARTS:
            self.fbind(mode, self.update_header_part, mode)
            self.update_header_part(mode)
        self.bind(foldable_mode=self.apply_foldable_mode)
        self.bind(is_folded=self.apply_foldable_mode)

        # The parents are only known just before the next frame
        Clock.schedule_once(self.lighten_if_inside_card, -1)

    def update_header_part(self, mode: str, *_) -> None:
        """
        Create or remove a part of the header, below the content of the card.
        """
        is_displayed = getattr(self, mode)
        if is_displayed and mode not in self.header_parts:
            self.header_parts[mode] = self.HEADER_PARTS[mode](card=self)
            self.add_widget(self.header_parts[mode], index=len(self.children))
        elif not is_displayed and mode in self.header_parts:
            self.remove_widget(self.header_parts.pop(mode))

    def update_title_ratio(self, *_) -> None:
        """
        Reduce the font of the title when it would be behind the parts on the right.
        """
        text_width = get_text_width(text=self.header_text, font_name=self.text_font_name) * \
            self.font_size * self.font_ratio
        if self.title_width <= 0 or text_width <= self.title_width:
            self.title_ratio = 1
        else:
            # The text is written on two lines if it is still too long
            self.title_ratio = max(self.title_width / text_width * 0.99, MIN_TITLE_RATIO)

    def lighten_if_inside_card(self, *args) -> None:
        """
        Use a lighter background when the card is inside another card.
        """
        if tuple(self.background_color) != COLORS.transparent_black:
            return
        parent = self.parent
        while parent is not None and parent is not parent.parent:
            if isinstance(parent, OlympeCard):
                self.background_color = COLORS.card_in_card
                return
            parent = parent.parent

    def apply_foldable_mode(self, *args):
        if self.foldable_mode:
            self.icon_mode = True
            if self.is_folded:
                self.icon_source = PATH_ICONS + "unfold.png"
                self.size_hint_y_icon = 0.5
            else:
                self.icon_source = PATH_ICONS + "fold.png"
                self.size_hint_y_icon = 0.5
            self.icon_function = self.parent.ask_redraw


class SeparationLine(RelativeLayout):

    font_ratio = NumericProperty(1)
    line_width = NumericProperty(BUTTON_LINE_WIDTH)


class SportLabelButton(ButtonBehavior, RelativeLayout):
    """
    Tab of a sport, with its icon and its name. Its width depends on the length of the name.
    """

    sport_id = StringProperty()
    is_selected = BooleanProperty(False)

    font_ratio = NumericProperty(1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    line_color = ColorProperty(COLORS.white)

    font_size = NumericProperty(FONTS_SIZES.subtitle)
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)

    release_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        if self.sport_id == "":
            return
        text = TEXT.sports[self.sport_id]["name"]
        text_width = get_text_width(text, self.text_font_name) * self.font_size
        x_text = SIZE_ICON_TAB + 2 * MARGIN_TAB
        self.size_hint_x = None
        self.width = (x_text + text_width + MARGIN_TAB) * self.font_ratio
        self.add_widget(SportBadge(
            sport_id=self.sport_id,
            size_hint=(None, None),
            size=(SIZE_ICON_TAB * self.font_ratio, SIZE_ICON_TAB * self.font_ratio),
            x=MARGIN_TAB * self.font_ratio,
            pos_hint={"center_y": 0.5}))
        self.add_widget(Label(
            text=text,
            font_name=self.text_font_name,
            font_size=self.font_size * self.font_ratio,
            color=self.font_color,
            size_hint=(None, 1),
            width=text_width * self.font_ratio,
            x=x_text * self.font_ratio))

    def on_release(self):
        # Nothing to do if this sport is already displayed
        if self.collide_point(self.last_touch.x, self.last_touch.y) and not self.is_selected:
            play_effect("click")
            self.release_function()


def fill_sport_tabs(
        scrollview: ScrollView, list_sports: list[str], selected_index: int, font_ratio: float,
        select_function: Callable[[int], None]) -> None:
    """
    Fill a horizontal list with the tabs of the sports, and scroll to the selected one.

    Parameters
    ----------
    scrollview : ScrollView
        Scrollview containing the layout to fill.
    list_sports : list[str]
        Ids of the sports.
    selected_index : int
        Position of the sport displayed.
    font_ratio : float
        Ratio of the sizes on this screen.
    select_function : Callable[[int], None]
        Function called with the position of a sport to display it.
    """
    layout = scrollview.children[0]
    list_tabs = [
        SportLabelButton(
            sport_id=sport_id, font_ratio=font_ratio, is_selected=index == selected_index,
            release_function=partial(select_function, index))
        for index, sport_id in enumerate(list_sports)]
    for tab in list_tabs:
        layout.add_widget(tab)
    # The positions are known once the layout is updated
    layout.do_layout()
    # The list is as wide as the window, but its size is still unknown during the first opening
    hidden_width = layout.width - Window.width
    if hidden_width > 0:
        # Display the selected tab in the middle
        position = list_tabs[selected_index].center_x - layout.x - Window.width / 2
        scrollview.scroll_x = min(max(position / hidden_width, 0), 1)


class LabelWithTutorial(RelativeLayout):

    text = StringProperty()
    icon_source = StringProperty(PATH_ICONS + "tutorial.png")

    font_size = NumericProperty(FONTS_SIZES.small_label)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    font_color = ColorProperty(COLORS.white)
    icon_color = ColorProperty(COLORS.white)

    font_ratio = NumericProperty(1)

    release_function = ObjectProperty(lambda: 1 + 1)


class StatBar(RelativeLayout):

    color = ColorProperty((0, 0, 0, 1))
    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS_STAT_BAR)


#########################
### Character widgets ###
#########################


class CharacterWithNameLayout(RelativeLayout):

    icon_mode = BooleanProperty(False)
    icon_source = StringProperty(PATH_ICONS + "hurt.png")
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()

    ### Name of the character ###

    character_name = StringProperty()
    font_size = NumericProperty(FONTS_SIZES.small_label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Subtitle ###

    subtitle_mode = BooleanProperty(False)
    subtitle_text = StringProperty()

    ### Colors ###

    background_color = ColorProperty(COLORS.card_in_card)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    release_function = ObjectProperty(None, allownone=True)
    font_ratio = NumericProperty(1)


class CharacterWithMainInfoFireLayout(RelativeLayout):

    is_hurt = BooleanProperty(False)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()

    ### Information on the character ###

    salary = NumericProperty()
    age = StringProperty()
    reputation = StringProperty()
    fire_text = StringProperty()
    fatigue_text = StringProperty()
    fatigue = NumericProperty(0)
    health = StringProperty()

    fire_unlocked = BooleanProperty(True)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    ### Function ###

    fire_athlete_function = ObjectProperty(lambda: 1 + 1)

    ### Sizes ###

    # Same height for all the rows, whatever their number
    row_height = NumericProperty((BUTTON_HEIGHT + CHARACTER_HEIGHT - 3 * MARGIN) / 5)

    def get_number_rows(self) -> int:
        """
        Count the rows of information, the salary and the age being always displayed.
        """
        return 2 + sum(text != "" for text in (self.reputation, self.fatigue_text, self.health))

    def get_height(self) -> float:
        """
        Compute the height of the card, which only depends on what is displayed.

        Returns
        -------
        float
            Height adapted to the portrait, the button and the rows of information.
        """
        portrait_height = CHARACTER_HEIGHT + 2 * MARGIN
        if self.fire_unlocked:
            portrait_height += BUTTON_HEIGHT + MARGIN
        rows_height = self.get_number_rows() * (self.row_height + MARGIN) + MARGIN
        return max(portrait_height, rows_height) * self.font_ratio

    def get_row_y(self, position: int, height: float, *_) -> float:
        """
        Compute the position of a row of information, all of them being centered.

        Parameters
        ----------
        position : int
            Position of the row, from the top.
        height : float
            Height of the card.
        *_
            Texts of the rows, only given to update the position when they change.

        Returns
        -------
        float
            Bottom of the row.
        """
        step = (self.row_height + MARGIN) * self.font_ratio
        number_rows = self.get_number_rows()
        bottom = (height - number_rows * step + MARGIN * self.font_ratio) / 2
        return bottom + (number_rows - 1 - position) * step


class CharacterStats(RelativeLayout):

    learning_rate = NumericProperty()
    will_level_up = BooleanProperty()
    rank_letter = StringProperty()
    rank_color = ColorProperty()
    font_ratio = NumericProperty(1)
    radius = NumericProperty(5)

    def __init__(
            self,
            stat_dict: dict,
            gained_points: float = 0,
            ** kw):
        super().__init__(**kw)

        # Store the parameters
        self.learning_rate = stat_dict["learning_rate"]

        # Determine if the athlete will level up
        self.current_rank, self.current_level = convert_points_to_tier_rank(
            stat_dict["points"])
        self.expected_rank, self.expected_level = convert_points_to_tier_rank(
            gained_points+stat_dict["points"])

        if self.expected_rank != self.current_rank:
            self.will_level_up = True
        else:
            self.will_level_up = False

        # Set the rank color and letter
        self.rank_letter = self.expected_rank
        self.rank_color = COLORS.tier_ranks[self.expected_rank]

        ### Images, only if they are needed ###

        if self.learning_rate == LEARNING_RATE_DOUBLE_FLAME:
            self.add_icon(name="flame", x=0, width=WIDTH_FLAME_STATS)
        if self.learning_rate >= LEARNING_RATE_FLAME:
            self.add_icon(name="flame", x=WIDTH_FLAME_STATS, width=WIDTH_FLAME_STATS)
        if self.will_level_up:
            self.add_icon(name="level_up", x=0.9, width=0.1)

        ### Bars of the level, drawn directly because there are many of them ###

        self.list_bars = []
        with self.canvas:
            for i in range(1, 11):
                if i <= self.current_level and not self.will_level_up:
                    Color(rgba=COLORS.white)
                elif i <= self.expected_level:
                    Color(rgba=COLORS.gold)
                else:
                    Color(rgba=COLORS.track)
                self.list_bars.append(RoundedRectangle(
                    radius=[RADIUS_STAT_BAR * self.font_ratio], segments=4))
        self.bind(size=self.update_bars)
        self.update_bars()

    def add_icon(self, name: str, x: float, width: float) -> None:
        self.add_widget(Image(
            source=PATH_ICONS + name + ".png",
            pos_hint={"x": x, "center_y": 0.5},
            size_hint=(width, 1),
            fit_mode="contain"))

    def update_bars(self, *_) -> None:
        for index, bar in enumerate(self.list_bars):
            bar.pos = ((0.35 + 0.05 * index) * self.width, 0.15 * self.height)
            bar.size = (0.032 * self.width, 0.7 * self.height)


class CharacterSkillsLayout(RelativeLayout):

    ### Information on the skills ###

    skills_dict = ObjectProperty({})
    gain_skills_dict = ObjectProperty({})
    # The skills which are useless in this sport are discreet
    main_sport = StringProperty()
    show_level_up = BooleanProperty(False)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    skill_height = NumericProperty(SKILL_HEIGHT)

    ### Colors ###

    font_color = ColorProperty(COLORS.white)
    font_ratio = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)

        idx = 0
        total_height = len(self.skills_dict) * \
            self.skill_height * self.font_ratio

        for skill in self.skills_dict:
            pos_y = (idx + 0.5) * self.skill_height * \
                self.font_ratio / total_height
            if skill in TEXT.stats:
                text = TEXT.stats[skill]
            elif skill in TEXT.sports:
                text = TEXT.sports[skill]["name"]

            # The name stops before the flames, or before the rank
            x_stats = 0.4 if self.show_level_up else 0.4 + 0.6 * 0.17
            learning_rate = self.skills_dict[skill]["learning_rate"]
            x_first_icon = 0 if learning_rate == LEARNING_RATE_DOUBLE_FLAME else \
                WIDTH_FLAME_STATS if learning_rate >= LEARNING_RATE_FLAME else X_RANK_STATS
            skill_label = Label(
                text=text,
                font_size=self.font_size * self.font_ratio,
                font_name=PATH_TITLE_FONT,
                color=COLORS.white,
                size_hint=(x_stats + WIDTH_STATS * x_first_icon - 0.01, None),
                height=(self.skill_height - 5) * self.font_ratio,
                padding=(OFFSET_COLOR_SKILL * self.font_ratio, 0, 0, 0),
                pos_hint={"x": 0, "center_y": pos_y},
                halign="left",
                valign="middle"
            )
            skill_label.bind(size=self.fit_skill_label)
            self.add_widget(skill_label)

            skill_widget = CharacterStats(
                stat_dict=self.skills_dict[skill],
                gained_points=self.gain_skills_dict.get(skill, 0),
                size_hint=(WIDTH_STATS, None),
                height=(self.skill_height - 5) * self.font_ratio,
                pos_hint={"x": x_stats, "center_y": pos_y},
                font_ratio=self.font_ratio
            )
            self.add_widget(skill_widget)
            if self.main_sport != "" and skill in TEXT.stats and \
                    skill not in SPORTS[self.main_sport].stats:
                skill_label.opacity = OPACITY_USELESS_SKILL
                skill_widget.opacity = OPACITY_USELESS_SKILL
            self.draw_colors(skill=skill, index=idx, opacity=skill_label.opacity)
            idx += 1

    def fit_skill_label(self, label: Label, size: list[float]) -> None:
        """
        Reduce a long name or write it on two lines, to never cover the flames.
        """
        label.text_size = size
        label.font_size = fit_text(
            text=label.text,
            font_name=label.font_name,
            font_size=self.font_size * self.font_ratio,
            width=label.width - label.padding[0],
            height=label.height)[0]

    def draw_colors(self, skill: str, index: int, opacity: float) -> None:
        """
        Draw the color of a skill, or of all the skills used by a sport, before its name.
        """
        stats = [skill] if skill in TEXT.stats else SPORTS[skill].stats
        height = (self.skill_height - 13) * self.font_ratio / len(stats)
        bottom = (index * self.skill_height + 6.5) * self.font_ratio
        with self.canvas:
            for index_stat, stat in enumerate(reversed(stats)):
                Color(rgba=(*COLORS.stats[stat][:3], opacity))
                Rectangle(
                    pos=(0, bottom + index_stat * height),
                    size=(WIDTH_COLOR_SKILL * self.font_ratio, height))


class CharacterInfoWithMainSportsLayout(RelativeLayout):

    ### Information on the athlete ###

    skills_dict = ObjectProperty({})
    title_card = StringProperty()
    # Line at the bottom of the card, for the trait and the salary
    information = StringProperty()
    # Bar above this line, hidden if the fatigue is unknown
    fatigue_name = StringProperty()
    fatigue = NumericProperty(UNKNOWN_FATIGUE)

    def get_information_height(self) -> float:
        if self.information == "":
            return 0
        return INFORMATION_HEIGHT * (1 + self.information.count("\n"))

    information_height = AliasProperty(get_information_height, None, bind=["information"])
    foldable_mode = BooleanProperty(False)
    arrow_mode = BooleanProperty(False)
    is_folded = BooleanProperty(True)
    is_hurt = BooleanProperty(False)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    image_release_function = ObjectProperty(None, allownone=True)
    salary = NumericProperty()
    header_height = NumericProperty(BIG_HEADER_HEIGHT)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    ask_redraw_function = ObjectProperty(None)

    def __init__(self, **kw):
        super().__init__(**kw)

        total_height = SKILL_HEIGHT * len(self.skills_dict) * self.font_ratio

        character_skills_layout = CharacterSkillsLayout(
            skills_dict=self.skills_dict,
            main_sport=self.main_sport,
            font_ratio=self.font_ratio,
            pos_hint={"x": 0.05},
            y=(MARGIN + self.information_height + (
                INFORMATION_HEIGHT if self.fatigue != UNKNOWN_FATIGUE else 0)) * self.font_ratio,
            size_hint=(0.9, None),
            height=total_height
        )
        self.add_widget(character_skills_layout)

    def ask_redraw(self):
        if self.ask_redraw_function is not None:
            self.ask_redraw_function()
        else:
            current_screen_name = self.get_root_window().children[0].current
            screen = self.get_root_window().children[0].get_screen(
                current_screen_name)
            screen.ask_redraw(self)


class CardButtonBehavior(ButtonBehavior):
    """
    Make a whole card behave as a single button, whatever the widgets inside it.
    """

    release_function = ObjectProperty(lambda: 1 + 1)

    def on_release(self):
        play_effect("click")
        self.release_function()


class IgnoreChildrenTouch:
    """
    Do not transmit the touches to the widgets inside the card, some of them being buttons.
    """

    def on_touch_down(self, touch) -> bool:
        return False

    def on_touch_move(self, touch) -> bool:
        return False

    def on_touch_up(self, touch) -> bool:
        return False


class CharacterNameButton(CardButtonBehavior, IgnoreChildrenTouch, CharacterWithNameLayout):
    """
    Portrait with a name, which can be pressed anywhere.
    """

    def on_state(self, _, state: str) -> None:
        self.background_color = \
            COLORS.blue_pressed_olympe if state == "down" else COLORS.card_in_card


class CharacterInfoButton(
        CardButtonBehavior, IgnoreChildrenTouch, CharacterInfoWithMainSportsLayout):
    """
    Card with the main sports of an athlete, which can be pressed anywhere.
    """

    def on_state(self, _, state: str) -> None:
        self.ids.card.background_color = \
            COLORS.blue_pressed_olympe if state == "down" else COLORS.card_in_card


class MedalsCard(RelativeLayout):

    ### Information on the skills ###

    medals_list = ListProperty([])
    title_card = StringProperty()
    is_folded = BooleanProperty(False)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)

        self.title_card = TEXT.general["medals"]
        self.list_widgets = []
        self.bind(medals_list=self.update_medals)
        self.update_medals()

    def update_medals(self, *args):
        for widget in self.list_widgets:
            self.remove_widget(widget)
        self.list_widgets = []

        if not self.is_folded:

            idx = 0
            total_height = (MARGIN * 2 + HEADER_HEIGHT + len(
                self.medals_list) * MEDAL_HEIGHT) * self.font_ratio

            medal: Medal
            for medal in self.medals_list:
                pos_y = (MARGIN + (idx + 0.5) * MEDAL_HEIGHT) * \
                    self.font_ratio / total_height

                year: str = TEXT.general["year"]
                sport: str = TEXT.sports[medal.sport_id]["name"]
                text = sport + " - " + year.capitalize() + " " + str(medal.year)

                width = (MEDAL_HEIGHT - 5) * self.font_ratio
                medal_image = Image(
                    source=medal.image,
                    size_hint=(None, None),
                    height=width,
                    width=width,
                    pos_hint={"x": 0.03, "center_y": pos_y}
                )
                self.add_widget(medal_image)
                self.list_widgets.append(medal_image)

                medal_label = Label(
                    text=text,
                    font_size=FONTS_SIZES.label * self.font_ratio,
                    font_name=PATH_TITLE_FONT,
                    color=COLORS.white,
                    size_hint=(0.5, None),
                    height=(MEDAL_HEIGHT - 5) * self.font_ratio,
                    pos_hint={"center_y": pos_y},
                    x=width + 10 * self.font_ratio * 2,
                    halign="left",
                    valign="middle"
                )
                medal_label.bind(size=medal_label.setter('text_size'))
                self.add_widget(medal_label)
                self.list_widgets.append(medal_label)

                idx += 1

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)


class SkillsCard(RelativeLayout):

    ### Information on the skills ###

    skills_dict = ObjectProperty({})
    # The skills which are useless in this sport are discreet
    main_sport = StringProperty()
    title_card = StringProperty()
    is_folded = BooleanProperty(False)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)

        self.title_card = TEXT.general["skills"]
        self.character_skills_layout = None
        self.bind(skills_dict=self.update_skills_dict)
        self.update_skills_dict()

    def update_skills_dict(self, *args):
        if self.character_skills_layout is not None:
            self.remove_widget(self.character_skills_layout)
            self.character_skills_layout = None

        if not self.is_folded:
            total_height = SKILL_HEIGHT * \
                len(self.skills_dict) * self.font_ratio
            self.character_skills_layout = CharacterSkillsLayout(
                skills_dict=self.skills_dict,
            main_sport=self.main_sport,
                font_ratio=self.font_ratio,
                pos_hint={"x": 0.05},
                y=MARGIN * self.font_ratio,
                size_hint=(0.9, None),
                height=total_height
            )
            self.add_widget(self.character_skills_layout)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)

###########################
### Recrutement widgets ###
###########################

class RecruitCard(RelativeLayout):

    athlete: Athlete = ObjectProperty(None)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    reputation_unlocked = BooleanProperty(True)
    can_recruit_athlete = BooleanProperty(True)
    recruit_release_function = ObjectProperty(lambda: 1 + 1)
    # Only displayed for the athletes who begin to decline
    potential_text = StringProperty()
    # Effects of the trait known by the user
    trait_description = StringProperty()

    is_folded = BooleanProperty(True)
    font_ratio = NumericProperty(1)

    complete_recruit_card = None
    reduced_recruit_card = None

    def __init__(self, **kw):
        super().__init__(**kw)

        self.bind(is_folded=self.update_card)
        self.bind(athlete=self.update_card)
        self.bind(can_recruit_athlete=self.update_card)
        self.update_card()

    def get_time_left_text(self) -> str:
        """
        Describe the number of trimesters before the departure of the athlete.
        """
        return TEXT.replace_number(
            TEXT.recruit["time_left"], number=self.athlete.time_for_recruit)

    def update_card(self, *args):
        # Reduced card when folded
        if self.is_folded:
            if self.complete_recruit_card is not None:
                self.remove_widget(self.complete_recruit_card)
            
            athlete_skills = self.athlete.get_best_sports()
            height = self.font_ratio * (
                BIG_HEADER_HEIGHT + len(athlete_skills) * SKILL_HEIGHT + MARGIN*2 +
                3*INFORMATION_HEIGHT)
            self.reduced_recruit_card = CharacterInfoWithMainSportsLayout(
                    image_source=self.athlete.image,
                main_sport=self.main_sport,
                    is_hurt=self.athlete.is_hurt,
                    title_card=self.athlete.first_name + "\n" + self.athlete.name,
                    # The money needed now, the salary being written below
                    salary=self.athlete.recruit_price,
                    information=TEXT.general["age"].replace("@", str(self.athlete.age)) +
                    "  -  " + TEXT.traits[self.athlete.trait]["name"] +
                    ("  -  " + self.potential_text if self.potential_text != "" else "") + "\n" +
                    TEXT.recruit["salary"].replace(
                        "[SALARY]", TEXT.format_number(self.athlete.salary)) +
                    "\n" + self.get_time_left_text(),
                    skills_dict=athlete_skills,
                    font_ratio=self.font_ratio,
                    size_hint=(1, None),
                    height=height,
                    foldable_mode=True,
                    ask_redraw_function=self.ask_redraw
                )
            self.add_widget(self.reduced_recruit_card)
        
        # Complete card when not folded
        else:
            if self.reduced_recruit_card is not None:
                self.remove_widget(self.reduced_recruit_card)

            athlete_skills = self.athlete.get_skills(main_sport=self.main_sport)
            if len(athlete_skills) > 0:
                height = self.font_ratio * (
                    HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*4 + BUTTON_HEIGHT + TRAIT_HEIGHT + SKILL_HEIGHT * len(athlete_skills))
            else:
                height = self.font_ratio * (
                    HEADER_HEIGHT + CHARACTER_HEIGHT + MARGIN*3 + BUTTON_HEIGHT + TRAIT_HEIGHT)

            self.complete_recruit_card = CompleteRecruitCard(
                image_source=self.athlete.image,
                main_sport=self.main_sport,
                size_hint=(1, None),
                height=height,
                font_ratio=self.font_ratio,
                skills_dict=athlete_skills,
                title_card=self.athlete.full_name,
                salary=self.athlete.salary,
                age=TEXT.general["age"].replace("@", str(self.athlete.age)),
                trait=TEXT.traits[self.athlete.trait]["name"] +
                (TEXT.colon + self.trait_description if self.trait_description != "" else "") +
                "\n" +
                self.get_time_left_text(),
                reputation=TEXT.general["reputation"].replace(
                    "@", TEXT.format_followers(self.athlete.reputation))
                if self.reputation_unlocked else "",
                recruit_price=self.athlete.recruit_price,
                disable_button=not(self.can_recruit_athlete),
                recruit_release_function=self.recruit_release_function,
                ask_redraw_function=self.ask_redraw
            )
            self.add_widget(self.complete_recruit_card)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)

class CompleteRecruitCard(RelativeLayout):

    ### Information on the athlete ###

    skills_dict = ObjectProperty({})
    title_card = StringProperty()
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    age = StringProperty()
    trait = StringProperty()
    reputation = StringProperty()
    salary = NumericProperty()
    recruit_price = NumericProperty()
    offset_labels = NumericProperty(0)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    ### Sizes ###

    recruit_button_height = NumericProperty(BUTTON_HEIGHT)
    character_height = NumericProperty(CHARACTER_HEIGHT)

    disable_button = BooleanProperty(False)
    recruit_release_function = ObjectProperty(lambda: 1 + 1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    ask_redraw_function = ObjectProperty(None)

    def __init__(self, **kw):
        super().__init__(**kw)

        total_height = SKILL_HEIGHT * len(self.skills_dict) * self.font_ratio

        character_skills_layout = CharacterSkillsLayout(
            skills_dict=self.skills_dict,
            main_sport=self.main_sport,
            font_ratio=self.font_ratio,
            pos_hint={"x": 0.05},
            y=(MARGIN * 2 + self.recruit_button_height + TRAIT_HEIGHT) * self.font_ratio,
            size_hint=(0.9, None),
            height=total_height
        )
        self.add_widget(character_skills_layout)

    def ask_redraw(self):
        if self.ask_redraw_function is not None:
            self.ask_redraw_function()
        else:
            current_screen_name = self.get_root_window().children[0].current
            screen = self.get_root_window().children[0].get_screen(
                current_screen_name)
            screen.ask_redraw(self)

###########################
### Inscription widgets ###
###########################


class CompleteInscriptionCard(RelativeLayout):

    ### Information on the athlete ###

    skills_dict = ObjectProperty({})
    title_card = StringProperty()
    image_release_function = ObjectProperty(None, allownone=True)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    best_medal_source = StringProperty()
    fatigue_name = StringProperty()
    fatigue = NumericProperty(0)
    new_fatigue = NumericProperty(0)
    health = StringProperty()
    wound_risk = StringProperty()
    offset_labels = NumericProperty(0)

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)
    button_color = ColorProperty(COLORS.blue_olympe)
    button_pressed_color = ColorProperty(COLORS.blue_pressed_olympe)

    ### Sizes ###

    button_height = NumericProperty(BUTTON_HEIGHT)
    character_height = NumericProperty(CHARACTER_HEIGHT)

    button_text = StringProperty()
    disable_button = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)

        total_height = SKILL_HEIGHT * len(self.skills_dict) * self.font_ratio

        character_skills_layout = CharacterSkillsLayout(
            skills_dict=self.skills_dict,
            font_ratio=self.font_ratio,
            pos_hint={"x": 0.05},
            y=(MARGIN * 2 + self.button_height) * self.font_ratio,
            size_hint=(0.9, None),
            height=total_height
        )
        self.add_widget(character_skills_layout)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)


class SmallInscriptionCard(RelativeLayout):

    ### Information on the athlete ###

    title_card = StringProperty()
    image_release_function = ObjectProperty(None, allownone=True)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    best_medal_source = StringProperty()

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)
    button_color = ColorProperty(COLORS.blue_olympe)
    button_pressed_color = ColorProperty(COLORS.blue_pressed_olympe)

    button_text = StringProperty()
    disable_button = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)

#############################
### Planification widgets ###
#############################


class AthleteStateRow(BoxLayout):
    """
    Bar of the fatigue and injury risk of an athlete, in red when they are too high.
    """

    fatigue_name = StringProperty()
    fatigue = NumericProperty(0)
    new_fatigue = NumericProperty(0)
    injury_text = StringProperty()
    is_at_risk = BooleanProperty(False)
    font_ratio = NumericProperty(1)


class PlanificationCard(RelativeLayout):

    athlete: Athlete = ObjectProperty(None)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    planification_unlocked = BooleanProperty(False)
    fatigue_unlocked = BooleanProperty(False)
    injury_unlocked = BooleanProperty(False)
    trimester = NumericProperty(1)
    planification_release_function = ObjectProperty(lambda: 1 + 1)

    image_release_function = ObjectProperty(None, allownone=True)
    is_folded = BooleanProperty(True)
    font_ratio = NumericProperty(1)

    complete_planification_card = None
    small_planification_card = None

    def __init__(self, **kw):
        super().__init__(**kw)

        self.bind(is_folded=self.update_card)
        self.bind(athlete=self.update_card)
        self.update_card()

    def get_state(self) -> dict[str, str | float | bool]:
        """
        Get the properties of the row with the state of the athlete after the planning.
        """
        if not self.fatigue_unlocked:
            return {}
        virtual_state = self.athlete.get_virtual_state_after_planning()
        fatigue, injury_risk = virtual_state["fatigue"], virtual_state["injury_risk"]
        state = {
            "fatigue_name": TEXT.general["fatigue"],
            "fatigue": self.athlete.fatigue,
            "new_fatigue": fatigue
        }
        if self.injury_unlocked:
            state["injury_text"] = TEXT.planification["injury"].replace(
                "@", convert_ratio_to_percentage(self.athlete.get_probability_injury(
                    injury_risk=injury_risk, fatigue=fatigue)))
            state["is_at_risk"] = self.athlete.is_injury_likely(
                injury_risk=injury_risk, fatigue=fatigue)
        return state

    def update_card(self, *args):
        trimester_gain = self.athlete.get_trimester_gained_money()

        # Reduced card when folded
        if self.is_folded:
            if self.complete_planification_card is not None:
                self.remove_widget(self.complete_planification_card)
            
            self.small_planification_card = SmallPlanificationCard(
                font_ratio=self.font_ratio,
                size_hint=(1, 1),
                header_height=BIG_HEADER_HEIGHT,
                title_card=self.athlete.first_name + "\n" + self.athlete.name,
                image_source=self.athlete.image,
                main_sport=self.main_sport,
                image_release_function=self.image_release_function,
                is_hurt=self.athlete.is_hurt,
                total_price=abs(trimester_gain),
                minus_mode=trimester_gain < 0,
                ask_redraw_function=self.ask_redraw,
                state=self.get_state()
            )
            self.add_widget(self.small_planification_card)
        
        # Complete card when not folded
        else:
            if self.small_planification_card is not None:
                self.remove_widget(self.small_planification_card)

            list_activities_label = []
            for full_activity_id in self.athlete.current_planning:
                list_activities_label.append(get_activity_name_or_description(full_activity_id=full_activity_id))

            self.complete_planification_card = CompletePlanificationCard(
                font_ratio=self.font_ratio,
                size_hint=(1, 1),
                title_card=self.athlete.full_name,
                image_source=self.athlete.image,
                main_sport=self.main_sport,
                image_release_function=self.image_release_function,
                is_hurt=self.athlete.is_hurt,
                total_price=abs(trimester_gain),
                minus_mode=trimester_gain < 0,
                planning_text=TEXT.planification["planning"],
                list_activities=list_activities_label,
                list_months=TEXT.get_months(is_short=True, trimester=self.trimester),
                locked_text=TEXT.planification["locked"],
                release_function=self.planification_release_function,
                planification_unlocked=self.planification_unlocked,
                ask_redraw_function=self.ask_redraw,
                state=self.get_state()
            )
            self.add_widget(self.complete_planification_card)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)

class CompletePlanificationCard(RelativeLayout):

    ### Information on the athlete ###

    # Properties of the row with the fatigue and the injury risk, empty before their introduction
    state = ObjectProperty({})
    title_card = StringProperty()
    image_release_function = ObjectProperty(None, allownone=True)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    is_hurt = BooleanProperty()
    total_price = NumericProperty(0)
    minus_mode = BooleanProperty()
    planning_text = StringProperty()
    planification_unlocked = BooleanProperty(True)
    # Explanation displayed instead of the button
    locked_text = StringProperty()
    list_activities = ListProperty([])
    list_months = ListProperty(["", "", ""])

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    ### Sizes ###

    character_height = NumericProperty(CHARACTER_HEIGHT)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)
    release_function = ObjectProperty(lambda: 1 + 1)
    ask_redraw_function = ObjectProperty(None)

    def ask_redraw(self):
        if self.ask_redraw_function is not None:
            self.ask_redraw_function()
        else:
            current_screen_name = self.get_root_window().children[0].current
            screen = self.get_root_window().children[0].get_screen(
                current_screen_name)
            screen.ask_redraw(self)


class SmallPlanificationCard(RelativeLayout):

    ### Information on the athlete ###

    # Properties of the row with the fatigue and the injury risk, empty before their introduction
    state = ObjectProperty({})
    title_card = StringProperty()
    image_release_function = ObjectProperty(None, allownone=True)
    # Best sport of the athlete, displayed on the portrait
    main_sport = StringProperty()
    image_source = StringProperty()
    is_hurt = BooleanProperty()
    total_price = NumericProperty()
    minus_mode = BooleanProperty()

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    background_color = ColorProperty(COLORS.transparent_black)
    font_color = ColorProperty(COLORS.white)
    line_color = ColorProperty(COLORS.white)

    ### Sizes ###

    header_height = NumericProperty(BIG_HEADER_HEIGHT)
    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)
    ask_redraw_function = ObjectProperty(None)

    def ask_redraw(self):
        if self.ask_redraw_function is not None:
            self.ask_redraw_function()
        else:
            current_screen_name = self.get_root_window().children[0].current
            screen = self.get_root_window().children[0].get_screen(
                current_screen_name)
            screen.ask_redraw(self)

#####################
### Rooms widgets ###
#####################


class SmallRoomCard(ButtonBehavior, RelativeLayout):
    """
    Folded card of a room, which can be pressed anywhere to see the details.
    """

    title_card = StringProperty()
    level_text = StringProperty()
    image_source = StringProperty()
    price = NumericProperty()
    # The price is in red when there is not enough money
    is_affordable = BooleanProperty(True)
    # The rooms already bought do not have any price
    is_owned = BooleanProperty(False)
    release_function = ObjectProperty(lambda: 1 + 1)

    font_ratio = NumericProperty(1)

    def on_release(self):
        play_effect("click")
        self.release_function()


# Number of lines created immediately in the card of a room, the other ones being outside of it
NUMBER_VISIBLE_DETAILS = 7


class CompleteRoomCard(FloatLayout):

    title_card = StringProperty()

    image_source = StringProperty()
    price = NumericProperty()
    button_text = StringProperty()

    current_level_title = StringProperty()
    current_level_details = ListProperty()
    next_level_title = StringProperty()
    next_level_details = ListProperty()

    room_details_function = ObjectProperty(None, allownone=True)

    font_size = NumericProperty(FONTS_SIZES.subtitle)
    text_font_name = StringProperty(PATH_TITLE_FONT)
    font_color = ColorProperty(COLORS.white)

    buy_function = ObjectProperty(lambda: 1 + 1)
    disable_buy_button = BooleanProperty(False)
    # There is nothing to buy in the card of a room already bought
    is_owned = BooleanProperty(False)
    buy_height = NumericProperty(0)
    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)

        self.fill_scrollview()

    def set_label_text_width(self, widget, value):
        """
        Function called when creating the labels to set correctly their size.
        """
        widget.text_size = (value[0], None)

    def create_title(self, text: str) -> Label:
        return Label(
            text=text,
            font_name=PATH_TITLE_FONT,
            font_size=FONTS_SIZES.subtitle * self.font_ratio,
            size_hint=(1, None),
            height=self.font_ratio * SUBTITLE_HEIGHT)

    def create_detail(self, element: dict) -> Widget:
        """
        Create the line of a detail, with a button if there are more explanations.
        """
        text = "  - " + element["text"]
        if "release_function" in element:
            return LabelWithTutorial(
                text=text,
                size_hint=(1, None),
                height=self.font_ratio * LABEL_HEIGHT,
                release_function=element["release_function"],
                font_ratio=self.font_ratio)

        label = Label(
            text=text,
            font_name=PATH_TEXT_FONT,
            font_size=FONTS_SIZES.small_label * self.font_ratio,
            size_hint=(1, None),
            height=self.font_ratio * LABEL_HEIGHT,
            halign="left",
            valign="middle")
        label.bind(size=self.set_label_text_width)
        return label

    def create_list_widgets(self) -> Iterator[Widget]:
        """
        Create one by one the widgets describing the next level, then the current one.
        """
        yield self.create_title(text=self.next_level_title)
        for element in self.next_level_details:
            yield self.create_detail(element=element)

        if self.current_level_details != []:
            yield SeparationLine(size_hint=(1, None), height=0, font_ratio=self.font_ratio)
            yield self.create_title(text=self.current_level_title)
            for element in self.current_level_details:
                yield self.create_detail(element=element)

    def fill_scrollview(self, *args):
        """
        Create the lines visible in the card, then the other ones little by little.
        """
        scrollview_layout = self.ids["scrollview_layout_2"]
        list_widgets = self.create_list_widgets()
        for widget in islice(list_widgets, NUMBER_VISIBLE_DETAILS):
            scrollview_layout.add_widget(widget)

        def add_next_widget(*_) -> bool:
            widget = next(list_widgets, None)
            if widget is None:
                return False
            scrollview_layout.add_widget(widget)
            return True

        Clock.schedule_interval(add_next_widget, 0)

    def ask_redraw(self):
        current_screen_name = self.get_root_window().children[0].current
        screen = self.get_root_window().children[0].get_screen(
            current_screen_name)
        screen.ask_redraw(self)

######################
### Medals widgets ###
######################


class MedalSlot(ButtonBehavior, RelativeLayout):
    """
    Slot of a sport with its best medal, or empty if nothing has been won yet.

    Only the slots with a medal have a background and can be pressed.
    """

    sport_name = StringProperty()
    medal_source = StringProperty()
    # Number of medals won in this sport
    number_medals = NumericProperty(0)
    font_ratio = NumericProperty(1)
    release_function = ObjectProperty(None, allownone=True)

    def on_release(self):
        if self.number_medals > 0 and self.release_function is not None:
            play_effect("click")
            self.release_function()


####################
### Save widgets ###
####################


class SaveCard(FloatLayout):

    title_card = StringProperty()
    load_text = StringProperty()
    information = StringProperty()
    number_athletes_label = StringProperty()
    money = NumericProperty()

    best_athlete_image = StringProperty()

    characters_list = ListProperty([])

    font_size = NumericProperty(FONTS_SIZES.label)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    font_color = ColorProperty(COLORS.white)

    line_width = NumericProperty(BUTTON_LINE_WIDTH)
    font_ratio = NumericProperty(1)

    delete_function = ObjectProperty(lambda: 1 + 1)
    launch_function = ObjectProperty(lambda: 1 + 1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.fill_unlocked_characters()

    def fill_unlocked_characters(self):
        # The portraits become narrower to display all the characters
        max_characters = max(8, len(self.characters_list))
        margin_between_char = 3
        character_height = self.ids.number_athletes_label.height
        character_width = (self.width - self.ids.button.x * 3 - margin_between_char *
                           self.font_ratio * (max_characters - 1) - self.ids.button.width) / max_characters
        character_y = self.ids.number_athletes_label.y + \
            character_height + self.ids.button.y
        first_character_x = self.ids.number_athletes_label.x

        # Add each character
        for counter in range(len(self.characters_list)):
            character_id = self.characters_list[counter]
            character_x = first_character_x + counter * \
                (margin_between_char * self.font_ratio + character_width)

            character_card = CharacterButtonWithIcon(
                font_ratio=self.font_ratio,
                size_hint=(None, None),
                height=character_height,
                width=character_width,
                x=self.x + character_x,
                y=self.y + character_y,
                image_source=PATH_CHARACTERS_IMAGES +
                f"{character_id}/neutral.png",
                disable_button=True,
                line_width=self.line_width
            )

            self.add_widget(character_card)

##############
### Sports ###
##############


class StatsLegend(RelativeLayout):

    text = StringProperty()
    canvas_color = ColorProperty()

    font_size = NumericProperty(FONTS_SIZES.small_label)
    text_font_name = StringProperty(PATH_TEXT_FONT)
    font_color = ColorProperty(COLORS.white)

    font_ratio = NumericProperty(1)
    radius = NumericProperty(RADIUS_SMALL)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
