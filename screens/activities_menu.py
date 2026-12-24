"""
Module to create the team screen.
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
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.label import Label

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    IconPressedButton,
    OlympeCard,
    LabelWithTutorial,
    create_information_label
)
from lupa_libraries.custom_widgets import (
    CustomScrollview,
    MyScrollViewLayout
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    SHARED_DATA
)
from tools.graphics import (
    SCROLLVIEW_WIDTH,
    HEADER_HEIGHT,
    COLORS,
    SCROLL_VIEW_SPACING_VERTICAL,
    LABEL_HEIGHT,
    MARGIN,
    FONTS_SIZES
)
from tools.data_structures import (
    SPORTS
)
from tools.olympe import (
    get_list_full_activity_ids,
    get_activity_name_or_description
)
from tools.path import (
    PATH_CATEGORIES_ICONS,
    PATH_TEXT_FONT
)

#############
### Class ###
#############


class ActivitiesMenuScreen(OlympeScreen):
    """
    Class to manage the team screen of the game.
    """

    navigation_id = "sports_menu"
    list_tabs = ["sports_menu", "activities_menu", "medals"]
    dict_type_screen = {
        SCREEN_TITLE_ICON : "activities_menu",
        SCREEN_BACK_ARROW : "game",
        SCREEN_MONEY_RIGHT : True
    }
    categories_title = StringProperty()
    activities_unlocked_title = StringProperty()
    current_activity_title = StringProperty()

    activities_card = None
    activity_details_card = None

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.activities_menu
        self.categories_title = my_text["categories"]
        self.activities_unlocked_title = ""
        self.current_activity_title = ""

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        self.fill_categories_layout()

        # Wait for the position of the card of the categories
        Clock.schedule_once(self.display_first_category)

    def display_first_category(self, *args) -> None:
        """
        Display directly the activities of the first category.
        """
        list_categories = list(self.category_buttons)
        if self.manager is not None and self.manager.current == self.name \
                and list_categories != []:
            self.fill_unlocked_activities_layout(category=list_categories[0])

    def fill_categories_layout(self):
        categories_layout = self.ids["categories_layout"]
        self.category_buttons = {}
        width_button = (
            Window.size[0]*SCROLLVIEW_WIDTH-6*MARGIN*self.font_ratio)/5

        unlocked_activity_categories = self.GAME.unlocked_activity_categories
        if SHARED_DATA.god_mode:
            unlocked_activity_categories = [
                "sports", "stats", "press", "job",
                "secrets", "break", "competition", "others"
            ]
        for category in unlocked_activity_categories:
            category_button = IconPressedButton(
                font_ratio=self.font_ratio,
                size_hint=(None, None),
                width=width_button,
                height=width_button,
                icon_source=PATH_CATEGORIES_ICONS+category+".png",
                release_function=partial(self.fill_unlocked_activities_layout, category)
            )
            self.category_buttons[category] = category_button
            categories_layout.add_widget(category_button)

    def fill_unlocked_activities_layout(self, category: str):
        if self.activities_card is not None:
            self.remove_widget(self.activities_card)
        if self.activity_details_card is not None:
            self.remove_widget(self.activity_details_card)

        # Highlight the category selected
        for name, button in self.category_buttons.items():
            is_selected = name == category
            button.background_color = COLORS.gold if is_selected else COLORS.blue_olympe
            button.pressed_color = COLORS.gold_pressed if is_selected else COLORS.blue_pressed_olympe
            button.icon_color = COLORS.dark_blue if is_selected else COLORS.white

        # Build the olympe card with the scrollview
        height = Window.size[1]*self.content_height - self.ids.categories_card.height*1.85 - \
            2*MARGIN*self.font_ratio
        pos_y = self.ids.categories_card.y - MARGIN*self.font_ratio - height
        self.activities_card = OlympeCard(
            header_mode=True,
            header_text=TEXT.activity_categories[category]["name"],
            first_icon_mode=True,
            first_icon_source=PATH_CATEGORIES_ICONS+category+".png",
            font_ratio=self.font_ratio,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=height,
            pos_hint={"center_x": 0.5},
            y=pos_y
        )
        activities_scrollview = CustomScrollview(
            bar_width=5*self.font_ratio,
            bar_color=COLORS.blue_olympe,
            bar_inactive_color=COLORS.blue_pressed_olympe,
            size_hint=(1, None),
            height=height-HEADER_HEIGHT*self.font_ratio-SCROLL_VIEW_SPACING_VERTICAL*self.font_ratio,
            bar_margin=8*self.font_ratio
        )
        my_scrollview_layout = MyScrollViewLayout(
            cols=1,
            spacing=10*self.font_ratio,
            padding=(10*self.font_ratio, 5*self.font_ratio, 20*self.font_ratio, SCROLL_VIEW_SPACING_VERTICAL*self.font_ratio)
        )

        # Add the elements in the scrollview
        list_activities = self.GAME.get_unlocked_activities_from_category(
            category=category,
            god_mode=SHARED_DATA.god_mode)
        if SHARED_DATA.god_mode:
            list_sports = list(SPORTS.keys())
        else:
            list_sports = self.GAME.unlocked_sports
        list_activities = get_list_full_activity_ids(
            list_activities=list_activities,
            list_sports=list_sports
        )
        if list_activities == []:
            my_scrollview_layout.add_widget(create_information_label(
                text=TEXT.activities_menu["no_activity"],
                font_ratio=self.font_ratio))
        for full_activity_id in list_activities:
            activity_label = LabelWithTutorial(
                font_ratio=self.font_ratio,
                text=get_activity_name_or_description(full_activity_id=full_activity_id),
                size_hint=(1, None),
                height=LABEL_HEIGHT*self.font_ratio,
                release_function=partial(self.show_activities_details, full_activity_id),
                font_size=FONTS_SIZES.label
            )
            my_scrollview_layout.add_widget(activity_label)

        activities_scrollview.add_widget(my_scrollview_layout)
        self.activities_card.add_widget(activities_scrollview)
        self.add_widget(self.activities_card)

    def show_activities_details(self, full_activity_id: str):
        if self.activity_details_card is not None:
            self.remove_widget(self.activity_details_card)

        height = self.ids.categories_card.height*0.85
        self.activity_details_card = OlympeCard(
            header_mode=True,
            header_text=get_activity_name_or_description(full_activity_id=full_activity_id),
            font_ratio=self.font_ratio,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=height,
            pos_hint={"center_x":0.5, "y": self.content_y}
        )

        # Add the label of description of the activity
        description_label = Label(
            text=get_activity_name_or_description(
                full_activity_id=full_activity_id,
                mode="description"
            ),
            font_name=PATH_TEXT_FONT,
            font_size=FONTS_SIZES.label * self.font_ratio,
            size_hint=(SCROLLVIEW_WIDTH, None),
            pos_hint={"center_x": 0.5},
            height=height-HEADER_HEIGHT*self.font_ratio-2*MARGIN*self.font_ratio,
            y=MARGIN*self.font_ratio,
            halign="left",
            valign="top"
        )
        description_label.bind(size=description_label.setter('text_size'))
        self.activity_details_card.add_widget(description_label)

        self.add_widget(self.activity_details_card)

    def on_leave(self, *args):
        super().on_leave(*args)

        # Reset grid layout
        list_widgets = self.ids.categories_layout.children[:]
        for element in list_widgets:
            self.ids.categories_layout.remove_widget(element)

        # Reset activities scrollview
        if self.activities_card is not None:
            self.remove_widget(self.activities_card)
            self.activities_card = None
        
        # Reset activity details card
        if self.activity_details_card is not None:
            self.remove_widget(self.activity_details_card)
            self.activity_details_card = None
