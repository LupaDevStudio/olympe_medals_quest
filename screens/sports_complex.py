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
    PATH_BACKGROUNDS
)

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
    rooms_folded_dict = {}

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

    def fill_scrollview(self):
        scrollview_layout = self.ids["scrollview_layout"]

        ### Sports complex ###

        sports_complex_level = self.GAME.sports_complex.current_level

        # If the sports complex is not at its maximum level
        # and if its extension has been introduced
        if sports_complex_level != len(SPORTS_COMPLEX_EVOLUTION_DICT) and \
                self.GAME.is_room_introduced("sports_complex"):

            # Init the folded dictionary
            if "sports_complex" not in self.rooms_folded_dict:
                self.rooms_folded_dict["sports_complex"] = [False, None]

            next_level = sports_complex_level + 1
            sports_complex_title = TEXT.sports_complex[
                "sports_complex"] + " - " + TEXT.general[
                    "level"] + " " + str(next_level)
            
            # Small view
            if self.rooms_folded_dict["sports_complex"][0]:

                sports_complex_card = SmallRoomCard(
                    font_ratio=self.font_ratio,
                    title_card=sports_complex_title,
                    size_hint=(SCROLLVIEW_WIDTH, None),
                    height=HEADER_HEIGHT*self.font_ratio
                )

            # Complete view
            else:

                # Details of the current level of the sports complex
                current_level_details = self.get_info_from_sport_complex_level(
                    sports_complex_level=sports_complex_level
                )

                # Details of the next level of the sports complex
                next_level_details = self.get_info_from_sport_complex_level(
                    sports_complex_level=next_level
                )
                price = SPORTS_COMPLEX_EVOLUTION_DICT[str(next_level)]["price"]

                sports_complex_card = CompleteRoomCard(
                    font_ratio=self.font_ratio,
                    title_card=sports_complex_title,
                    price=price,
                    button_text=TEXT.sports_complex["expand"],
                    image_source=PATH_BACKGROUNDS + f"sport_complex_{next_level}.jpg",
                    size_hint=(SCROLLVIEW_WIDTH, None),
                    height=(HEADER_HEIGHT+BIG_BUTTON_HEIGHT+ROOM_HEIGHT+3*MARGIN)*self.font_ratio,
                    current_level_title=TEXT.general["level"] + " " + str(sports_complex_level),
                    current_level_details=current_level_details,
                    next_level_title=TEXT.general["level"] + " " + str(next_level),
                    next_level_details=next_level_details,
                    disable_buy_button=price>self.GAME.money,
                    room_details_function=self.open_expansion_popup,
                    buy_function=partial(
                        self.ask_buy_room, "sports_complex", sports_complex_title, price)
                )

            self.rooms_folded_dict["sports_complex"][1] = sports_complex_card
            scrollview_layout.add_widget(sports_complex_card)

        ### Rooms ###

        # Add the unlocked rooms not bought in the scrollview
        available_rooms = self.GAME.available_rooms
        if available_rooms == {}:
            scrollview_layout.add_widget(create_information_label(
                text=TEXT.sports_complex["no_room"], font_ratio=self.font_ratio))

        for room_id in available_rooms:

            # Init the folded dictionary
            if room_id not in self.rooms_folded_dict:
                self.rooms_folded_dict[room_id] = [False, None]

            room: Room = available_rooms[room_id]
            room_title: str = TEXT.rooms[room_id]["name"] + " - " + TEXT.general[
                "level"] + " " + str(room.current_level)
            
            if self.rooms_folded_dict[room_id][0]:
                room_card = SmallRoomCard(
                    font_ratio=self.font_ratio,
                    title_card=room_title,
                    size_hint=(SCROLLVIEW_WIDTH, None),
                    height=HEADER_HEIGHT*self.font_ratio
                )
            else:
                button_text = TEXT.sports_complex["buy"]
                current_level_details = []
                current_level_title = ""
                next_level = room.current_level

                if next_level > 1:
                    button_text = TEXT.sports_complex["expand"]
                    current_level_title = TEXT.general["level"] + " " + str(next_level-1)
                    current_level_details = self.get_info_from_room_level(
                        room_id=room_id, room_level=next_level-1)

                # Fill next details
                next_level_title = TEXT.general["level"] + " " + str(next_level)
                next_level_details = self.get_info_from_room_level(
                    room_id=room_id, room_level=next_level)

                price = ROOMS_EVOLUTION_DICT[room_id][str(next_level)]["price"]
                room_card = CompleteRoomCard(
                    font_ratio=self.font_ratio,
                    title_card=room_title,
                    price=price,
                    button_text=button_text,
                    image_source=room.image,
                    size_hint=(SCROLLVIEW_WIDTH, None),
                    height=(HEADER_HEIGHT+BIG_BUTTON_HEIGHT+ROOM_HEIGHT+3*MARGIN)*self.font_ratio,
                    current_level_title=current_level_title,
                    current_level_details=current_level_details,
                    next_level_title=next_level_title,
                    next_level_details=next_level_details,
                    room_details_function=partial(self.open_tutorial_popup_room, room_id),
                    disable_buy_button=price>self.GAME.money,
                    buy_function=partial(self.ask_buy_room, room_id, room_title, price)
                )

            self.rooms_folded_dict[room_id][1] = room_card
            scrollview_layout.add_widget(room_card)

    def ask_redraw(self, widget):
        for room_id in self.rooms_folded_dict:
            if widget == self.rooms_folded_dict[room_id][1]:
                self.rooms_folded_dict[room_id][0] = not self.rooms_folded_dict[room_id][0]
                break
        
        # Rebuild scrollview
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

    def ask_buy_room(self, room_id: str, title: str, price: int) -> None:
        self.create_yes_no_popup(
            title=TEXT.sports_complex["buy_title"],
            text=TEXT.sports_complex["buy_text"].replace("[ROOM]", title).replace(
                "[PRICE]", TEXT.format_number(price)),
            confirm_function=partial(self.buy_room, room_id))

    def buy_room(self, room_id: str):
        self.GAME.buy_sports_complex(room_id=room_id)
        USER_DATA.save_changes()

        # Reset scrollview
        self.reload_language()
        self.ids.scrollview_layout.reset_scrollview()
        self.fill_scrollview()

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
