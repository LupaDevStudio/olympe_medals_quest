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
from kivy.uix.widget import Widget

### Local imports ###

from lupa_libraries import (
    OlympeScreen,
    SmallRoomCard,
    CompleteRoomCard,
    create_information_label
)
from tools.constants import (
    TEXT,
    SCREEN_BACK_ARROW,
    SCREEN_MONEY_RIGHT,
    SCREEN_TITLE_ICON,
    USER_DATA
)
from tools.graphics import (
    SCROLLVIEW_WIDTH,
    HEADER_HEIGHT,
    SMALL_ROOM_HEIGHT,
    BIG_BUTTON_HEIGHT,
    ROOM_HEIGHT,
    MARGIN
)
from tools.data_structures import (
    Room,
    SPORTS_COMPLEX_EVOLUTION_DICT,
    ROOM_SPORTS_CATEGORY_3,
    ROOMS_EVOLUTION_DICT
)
from tools.olympe import (
    get_generic_activity_name_or_description
)
from tools.path import (
    PATH_BACKGROUNDS,
    PATH_THUMBNAILS
)

#################
### Constants ###
#################

ID_SPORTS_COMPLEX = "sports_complex"
# Text displayed when there is nothing to buy
ID_NO_ROOM = "no_room"

#############
### Class ###
#############


class SportsComplexScreen(OlympeScreen):
    """
    Class to manage the team screen of the game.
    """

    navigation_id = "sports_complex"
    dict_type_screen = {
        SCREEN_TITLE_ICON : "sports_complex",
        SCREEN_BACK_ARROW : "game",
        SCREEN_MONEY_RIGHT : True
    }
    sports_complex_title = StringProperty()
    # Cards displayed, and ids of the ones unfolded by the user
    room_cards: dict[str, Widget] = {}
    unfolded_cards: set[str] = set()

    def on_pre_enter(self, *args):
        # The cards with all the details are longer to load
        self.unfolded_cards = set()
        super().on_pre_enter(*args)

    def reload_language(self):
        super().reload_language()
        my_text = TEXT.sports_complex
        self.sports_complex_title = my_text["title"]

    def get_info_from_sport_complex_level(self, sports_complex_level: int) -> list[dict]:
        """
        List the number of athletes and the rooms given by a level of the sports complex.

        The rooms that no character has introduced yet are hidden.

        Parameters
        ----------
        sports_complex_level : int
            Level of the sports complex.

        Returns
        -------
        list[dict]
            Texts to display, with the function to call to have more details if there is one.
        """
        level_details = []
        max_number_athletes = TEXT.sports_complex["max_number_athletes"].replace(
            "[NB_ATHLETES]", str(SPORTS_COMPLEX_EVOLUTION_DICT[
                str(sports_complex_level)]["max_number_athletes"])
        )
        level_details.append({
            "text": max_number_athletes
        })

        for element in SPORTS_COMPLEX_EVOLUTION_DICT[str(sports_complex_level)]["rooms_unlocked"]:
            room_id = element[0]
            room_level = element[1]
            if not self.GAME.is_room_introduced(room_id=room_id, level=room_level):
                continue
            text = TEXT.sports_complex["room"].replace(
                "[ROOM]", TEXT.rooms[room_id]["name"])
            text = text.replace("[LEVEL]", str(room_level))
            level_details.append(
                {
                    "text": text,
                    "release_function": partial(
                        self.open_tutorial_popup_room, room_id)
                }
            )

        return level_details

    def get_info_from_room_level(self, room_id: str, room_level: int) -> list[dict]:
        """
        List the activities and the effects given by a level of a room.

        Parameters
        ----------
        room_id : str
            Id of the room.
        room_level : int
            Level of the room.

        Returns
        -------
        list[dict]
            Texts to display, with the function to call to have more details if there is one.
        """
        room = Room(dict_to_load={"id": room_id, "current_level": room_level})
        level_details = []

        for activity_id in room.unlocked_activities:
            level_details.append({
                "text": get_generic_activity_name_or_description(
                    activity_id=activity_id),
                "release_function": partial(
                    self.open_tutorial_popup_activity, activity_id)
            })

        for effect_id, value in room.effects:
            level_details.append({
                "text": TEXT.sports_complex[effect_id].replace(
                    "[VALUE]", str(round(value * 100)))
            })

        if room_id == ROOM_SPORTS_CATEGORY_3 and room_level == 1:
            level_details.insert(0, {
                "text": TEXT.sports_complex["official_sports"]
            })

        return level_details

    ### Cards ###

    def get_list_cards(self) -> list[str]:
        """
        Get the ids of the cards to display: the sports complex, then the rooms that can be bought.
        """
        list_cards = []
        # If the sports complex is not at its maximum level and if its extension has been introduced
        if self.GAME.sports_complex.current_level != len(SPORTS_COMPLEX_EVOLUTION_DICT) and \
                self.GAME.is_room_introduced(ID_SPORTS_COMPLEX):
            list_cards.append(ID_SPORTS_COMPLEX)
        return list_cards + list(self.GAME.available_rooms)

    def fill_scrollview(self):
        self.room_cards = {}
        list_cards = self.get_list_cards()
        if self.GAME.available_rooms == {}:
            list_cards.append(ID_NO_ROOM)
        self.fill_progressively(list_items=list_cards, create_widget=self.create_card)

    def create_card(self, card_id: str) -> Widget:
        """
        Create the card of the sports complex or of a room, folded or not.
        """
        if card_id == ID_NO_ROOM:
            return create_information_label(
                text=TEXT.sports_complex["no_room"], font_ratio=self.font_ratio)

        if card_id == ID_SPORTS_COMPLEX:
            level = self.GAME.sports_complex.current_level + 1
            title = TEXT.sports_complex["sports_complex"]
            price = SPORTS_COMPLEX_EVOLUTION_DICT[str(level)]["price"]
            image_name = f"sport_complex_{level}"
        else:
            level = self.GAME.available_rooms[card_id].current_level
            title = TEXT.rooms[card_id]["name"]
            price = ROOMS_EVOLUTION_DICT[card_id][str(level)]["price"]
            image_name = card_id
        level_text = TEXT.general["level"] + " " + str(level)

        if card_id in self.unfolded_cards:
            card = self.create_complete_card(
                card_id=card_id, title=title + " - " + level_text, level=level, price=price)
        else:
            card = SmallRoomCard(
                font_ratio=self.font_ratio,
                title_card=title,
                level_text=level_text,
                image_source=PATH_THUMBNAILS + image_name + ".jpg",
                price=price,
                is_affordable=price <= self.GAME.money,
                release_function=partial(self.fold_or_unfold, card_id),
                size_hint=(SCROLLVIEW_WIDTH, None),
                height=SMALL_ROOM_HEIGHT*self.font_ratio)
        self.room_cards[card_id] = card
        return card

    def create_complete_card(
            self, card_id: str, title: str, level: int, price: int) -> CompleteRoomCard:
        """
        Create the card with the details of the next level, and of the current one if there is one.
        """
        if card_id == ID_SPORTS_COMPLEX:
            get_details = self.get_info_from_sport_complex_level
            image_source = PATH_BACKGROUNDS + f"sport_complex_{level}.jpg"
            room_details_function = self.open_expansion_popup
        else:
            get_details = partial(self.get_info_from_room_level, card_id)
            image_source = self.GAME.available_rooms[card_id].image
            room_details_function = partial(self.open_tutorial_popup_room, card_id)

        return CompleteRoomCard(
            font_ratio=self.font_ratio,
            title_card=title,
            price=price,
            button_text=TEXT.sports_complex["buy" if level == 1 else "expand"],
            image_source=image_source,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=(HEADER_HEIGHT+BIG_BUTTON_HEIGHT+ROOM_HEIGHT+3*MARGIN)*self.font_ratio,
            current_level_title="" if level == 1 else
            TEXT.general["level"] + " " + str(level - 1),
            current_level_details=[] if level == 1 else get_details(level - 1),
            next_level_title=TEXT.general["level"] + " " + str(level),
            next_level_details=get_details(level),
            room_details_function=room_details_function,
            disable_buy_button=price > self.GAME.money,
            buy_function=partial(self.ask_buy_room, card_id, title, price))

    def replace_card(self, card_id: str) -> None:
        """
        Create again only one card, or remove it if the room can not be bought anymore.
        """
        scrollview_layout = self.ids.scrollview_layout
        previous_card = self.room_cards.pop(card_id)
        index = scrollview_layout.children.index(previous_card)
        scrollview_layout.remove_widget(previous_card)
        if card_id in self.get_list_cards():
            scrollview_layout.add_widget(self.create_card(card_id=card_id), index=index)

    def ask_redraw(self, widget: Widget) -> None:
        """
        Fold a complete card.
        """
        for card_id, card in self.room_cards.items():
            if card == widget:
                self.fold_or_unfold(card_id=card_id)
                break

    def fold_or_unfold(self, card_id: str) -> None:
        """
        Show or hide the details of a card, without moving the cards above it.
        """
        scrollview = self.ids.scrollview
        layout = self.ids.scrollview_layout
        hidden_height = (1 - scrollview.scroll_y) * max(layout.height - scrollview.height, 0)

        self.unfolded_cards ^= {card_id}
        self.replace_card(card_id=card_id)
        layout.do_layout()

        # Scroll only if the bottom of the card is not visible
        card_bottom = layout.height - self.room_cards[card_id].y + layout.y + MARGIN * self.font_ratio
        hidden_height = max(hidden_height, card_bottom - scrollview.height)
        extra_height = layout.height - scrollview.height
        scrollview.scroll_y = 1 if extra_height <= 0 else \
            max(0, 1 - hidden_height / extra_height)

    ### Purchases ###

    def ask_buy_room(self, room_id: str, title: str, price: int) -> None:
        self.create_yes_no_popup(
            title=TEXT.sports_complex["buy_title"],
            text=TEXT.sports_complex["buy_text"].replace("[ROOM]", title).replace(
                "[PRICE]", TEXT.format_number(price)),
            confirm_function=partial(self.buy_room, room_id))

    def buy_room(self, room_id: str):
        self.GAME.buy_sports_complex(room_id=room_id)
        USER_DATA.save_changes()

        self.reload_language()
        if room_id == ID_SPORTS_COMPLEX or self.GAME.available_rooms == {}:
            # New rooms are available, or nothing is available anymore
            self.ids.scrollview_layout.reset_scrollview()
            self.ids.scrollview.scroll_y = 1
            self.fill_scrollview()
        else:
            self.replace_card(card_id=room_id)
            for card in self.room_cards.values():
                if isinstance(card, CompleteRoomCard):
                    card.disable_buy_button = card.price > self.GAME.money
                else:
                    card.is_affordable = card.price <= self.GAME.money

        # Someone may be waiting in the new room
        self.launch_immediate_dialog()

    def open_expansion_popup(self) -> None:
        self.create_message_popup(
            title=TEXT.sports_complex["sports_complex"],
            text=TEXT.sports_complex["expansion_description"])

    def open_tutorial_popup_room(self, room_id: str):
        self.create_message_popup(
            title=TEXT.rooms[room_id]["name"],
            text=TEXT.rooms[room_id]["description"]
        )

    def open_tutorial_popup_activity(self, activity_id: str):
        self.create_message_popup(
            title=get_generic_activity_name_or_description(
                activity_id=activity_id),
            text=get_generic_activity_name_or_description(
                activity_id=activity_id,
                mode="description")
        )
