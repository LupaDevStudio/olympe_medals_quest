"""
Module to create the screen with the missions of Olympe.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.properties import (
    StringProperty
)

### Local imports ###

from lupa_libraries import (
    AutoLabel,
    GoalRow,
    MyScrollViewLayout,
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
    check_goals,
    claim_rewards,
    get_goal_progress,
    get_goal_progress_text,
    get_goal_text,
    get_pending_rewards,
    get_reward_text,
    get_reward_all_objectives,
    get_reward_objective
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


class GoalsScreen(OlympeScreen):
    """
    Parent class of the tabs with the goals of the user.
    """

    list_tabs = ["objectives", "sponsors"]
    # Title of the tab, and origin of the rewards displayed
    title_key = ""
    is_about_sponsors = False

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
        self.card_title = self.my_text[self.title_key]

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
        """
        Display the rewards waiting for the user, before the content of the tab.
        """
        self.list_rewards = get_pending_rewards(
            GAME=self.GAME, from_sponsors=self.is_about_sponsors)
        if self.list_rewards != []:
            self.ids.scrollview_layout.add_widget(self.create_rewards_card())
        self.fill_tab(scrollview_layout=self.ids.scrollview_layout)

    def fill_tab(self, scrollview_layout: MyScrollViewLayout) -> None:
        raise NotImplementedError

    def create_rewards_card(self) -> StackCard:
        """
        Create the card with the goals reached, and the button to receive their rewards.
        """
        card = self.create_card(title=self.my_text["accomplished"], accent_color=COLORS.gold)
        for reward in self.list_rewards:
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

    ### Actions ###

    def claim_rewards(self) -> None:
        """
        Receive the money of the goals of this tab.
        """
        money = claim_rewards(
            GAME=self.GAME, from_sponsors=self.is_about_sponsors)
        USER_DATA.save_changes()
        play_effect("objective")
        self.refresh()
        self.create_message_popup(
            title=self.my_text["received_title"],
            text=self.my_text["received_text"].replace("@", TEXT.format_number(money)))


class ObjectivesScreen(GoalsScreen):
    """
    Class to manage the tab with the missions of Olympe.
    """

    title_key = "missions"

    def fill_tab(self, scrollview_layout: MyScrollViewLayout) -> None:
        """
        Display the missions given by Olympe until the next FIGHT.
        """
        my_text = self.my_text
        if self.GAME.objectives == []:
            scrollview_layout.add_widget(AutoLabel(
                text=my_text["no_mission"], font_ratio=self.font_ratio))
            return
        card = self.create_card(
            title=my_text["before_fight"].replace("@", str(self.GAME.objectives_edition)),
            accent_color=COLORS.gold)
        card.add_widget(self.create_text(
            text=my_text["reward"].replace(
                "@", TEXT.format_number(get_reward_objective(GAME=self.GAME))) + ", " +
            my_text["reward_all"].replace(
                "@", TEXT.format_number(get_reward_all_objectives(GAME=self.GAME)))))
        for goal in self.GAME.objectives:
            card.add_widget(self.create_goal_row(goal=goal))
        scrollview_layout.add_widget(card)
