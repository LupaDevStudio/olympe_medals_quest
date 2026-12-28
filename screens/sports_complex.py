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
from kivy.uix.label import Label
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
    SUBTITLE_HEIGHT,
    MARGIN,
    COLORS,
    FONTS_SIZES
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
    PATH_THUMBNAILS,
    PATH_TITLE_FONT,
    get_background_path
)

#################
### Constants ###
#################

ID_SPORTS_COMPLEX = "sports_complex"
# Text displayed when there is nothing to buy
ID_NO_ROOM = "no_room"
# Titles of the two parts of the list
ID_FOR_SALE = "rooms_for_sale"
ID_OWNED = "rooms_owned"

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

    def get_info_from_owned_room(self, room_id: str) -> list[dict]:
        """
        List everything that a room already bought gives, or the sports complex.

        Parameters
        ----------
        room_id : str
            Id of the room or of the sports complex.

        Returns
        -------
        list[dict]
            Texts to display, with the function to call to have more details if there is one.
        """
        if room_id == ID_SPORTS_COMPLEX:
            # The rooms are already in the list
            return self.get_info_from_sport_complex_level(
                self.GAME.sports_complex.current_level)[:1]

        # The activities of the previous levels are kept, but not their effects
        current_level = self.GAME.get_room_level(room_id=room_id)
        level_details = []
        for level in range(1, current_level + 1):
            level_details += [
                detail for detail in self.get_info_from_room_level(room_id, level)
                if level == current_level or "release_function" in detail]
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

    def get_cards_for_sale(self) -> list[str]:
        """
        Get the ids of the sports complex and of the rooms whose next level can be bought.
        """
        list_cards = []
        # If the sports complex is not at its maximum level and if its extension has been introduced
        if self.GAME.sports_complex.current_level != len(SPORTS_COMPLEX_EVOLUTION_DICT) and \
                self.GAME.is_room_introduced(ID_SPORTS_COMPLEX):
            list_cards.append(ID_SPORTS_COMPLEX)
        return list_cards + list(self.GAME.available_rooms)

    def get_owned_cards(self) -> list[str]:
        """
        Get the ids of the sports complex and of the rooms bought, without any level to buy now.

        The other ones are already displayed with their current level among the cards for sale.
        """
        cards_for_sale = self.get_cards_for_sale()
        return [
            card_id for card_id in [ID_SPORTS_COMPLEX] + list(
                self.GAME.sports_complex.rooms_bought) if card_id not in cards_for_sale]

    def get_list_cards(self) -> list[str]:
        """
        Get the ids of all the elements of the list: the cards for sale, then the other ones.
        """
        list_cards = self.get_cards_for_sale()
        if list_cards != []:
            list_cards.insert(0, ID_FOR_SALE)
        if self.GAME.available_rooms == {}:
            list_cards.append(ID_NO_ROOM)
        owned_cards = self.get_owned_cards()
        if owned_cards != []:
            list_cards += [ID_OWNED] + owned_cards
        return list_cards

    def fill_scrollview(self):
        self.room_cards = {}
        self.fill_progressively(
            list_items=self.get_list_cards(), create_widget=self.create_card)

    def create_title(self, text: str) -> Label:
        """
        Create the title of a part of the list.
        """
        label = Label(
            text=text,
            font_name=PATH_TITLE_FONT,
            font_size=FONTS_SIZES.subtitle*self.font_ratio,
            color=COLORS.gold,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=SUBTITLE_HEIGHT*self.font_ratio,
            halign="left",
            valign="middle")
        label.bind(size=label.setter("text_size"))
        return label

    def get_level_text(self, card_id: str, level: int, is_owned: bool) -> str:
        """
        Describe the current level of a room, and the next one if it can be bought.
        """
        level_name = TEXT.general["level"]
        if not is_owned:
            return TEXT.sports_complex["new_room"] if level == 1 else \
                f"{level_name} {level - 1} -> {level}"
        levels = SPORTS_COMPLEX_EVOLUTION_DICT if card_id == ID_SPORTS_COMPLEX else \
            ROOMS_EVOLUTION_DICT[card_id]
        text = f"{level_name} {level}"
        if level == len(levels):
            text += f" ({TEXT.sports_complex['max_level']})"
        return text

    def create_card(self, card_id: str) -> Widget:
        """
        Create the card of the sports complex or of a room, folded or not, or another element.
        """
        if card_id in (ID_FOR_SALE, ID_OWNED):
            return self.create_title(text=TEXT.sports_complex[card_id])
        if card_id == ID_NO_ROOM:
            return create_information_label(
                text=TEXT.sports_complex["no_room"], font_ratio=self.font_ratio)

        # The next level is displayed if it can be bought, otherwise the current one
        is_owned = card_id not in self.get_cards_for_sale()
        if card_id == ID_SPORTS_COMPLEX:
            level = self.GAME.sports_complex.current_level + (0 if is_owned else 1)
            title = TEXT.sports_complex["sports_complex"]
            price = SPORTS_COMPLEX_EVOLUTION_DICT[str(level)]["price"]
            image_name = f"sport_complex_{level}"
        else:
            level = self.GAME.get_room_level(room_id=card_id) if is_owned else \
                self.GAME.available_rooms[card_id].current_level
            title = TEXT.rooms[card_id]["name"]
            price = ROOMS_EVOLUTION_DICT[card_id][str(level)]["price"]
            image_name = card_id

        if card_id in self.unfolded_cards:
            card = self.create_complete_card(
                card_id=card_id, title=f"{title} - {TEXT.general['level']} {level}",
                level=level, price=price, is_owned=is_owned)
        else:
            card = SmallRoomCard(
                font_ratio=self.font_ratio,
                title_card=title,
                level_text=self.get_level_text(card_id=card_id, level=level, is_owned=is_owned),
                image_source=PATH_THUMBNAILS + image_name + ".jpg",
                price=price,
                is_affordable=price <= self.GAME.money,
                is_owned=is_owned,
                release_function=partial(self.fold_or_unfold, card_id),
                size_hint=(SCROLLVIEW_WIDTH, None),
                height=SMALL_ROOM_HEIGHT*self.font_ratio)
        self.room_cards[card_id] = card
        return card

    def create_complete_card(
            self, card_id: str, title: str, level: int, price: int,
            is_owned: bool) -> CompleteRoomCard:
        """
        Create the card with the details of the next level, and of the current one if there is one.

        Only the current level is described if there is nothing to buy.
        """
        if card_id == ID_SPORTS_COMPLEX:
            get_details = self.get_info_from_sport_complex_level
            image_source = PATH_BACKGROUNDS + f"sport_complex_{level}.jpg"
            room_details_function = self.open_expansion_popup
        else:
            get_details = partial(self.get_info_from_room_level, card_id)
            image_source = get_background_path(card_id)
            room_details_function = partial(self.open_tutorial_popup_room, card_id)

        has_current_level = level > 1 and not is_owned
        height = HEADER_HEIGHT + ROOM_HEIGHT + 2 * MARGIN
        if not is_owned:
            height += BIG_BUTTON_HEIGHT + MARGIN

        return CompleteRoomCard(
            font_ratio=self.font_ratio,
            title_card=title,
            price=price,
            button_text=TEXT.sports_complex["buy" if level == 1 else "expand"],
            image_source=image_source,
            size_hint=(SCROLLVIEW_WIDTH, None),
            height=height*self.font_ratio,
            is_owned=is_owned,
            current_level_title=TEXT.general["level"] + " " + str(level - 1)
            if has_current_level else "",
            current_level_details=get_details(level - 1) if has_current_level else [],
            next_level_title=TEXT.general["level"] + " " + str(level),
            next_level_details=self.get_info_from_owned_room(card_id)
            if is_owned else get_details(level),
            room_details_function=room_details_function,
            disable_buy_button=price > self.GAME.money,
            buy_function=partial(self.ask_buy_room, card_id, title, price))

    def replace_card(self, card_id: str) -> None:
        """
        Create again only one card, and move it to the end if there is nothing to buy anymore.
        """
        scrollview_layout = self.ids.scrollview_layout
        previous_card = self.room_cards.pop(card_id)
        index = scrollview_layout.children.index(previous_card)
        scrollview_layout.remove_widget(previous_card)
        new_card = self.create_card(card_id=card_id)
        if new_card.is_owned and not previous_card.is_owned:
            index = 0
        scrollview_layout.add_widget(new_card, index=index)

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
        has_owned_cards = self.get_owned_cards() != []
        self.GAME.buy_sports_complex(room_id=room_id)
        USER_DATA.save_changes()

        self.reload_language()
        if room_id not in self.get_cards_for_sale():
            self.unfolded_cards.discard(room_id)
        if room_id == ID_SPORTS_COMPLEX or self.GAME.available_rooms == {} or \
                has_owned_cards != (self.get_owned_cards() != []):
            # New rooms are available, or one of the two parts of the list appears or disappears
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
