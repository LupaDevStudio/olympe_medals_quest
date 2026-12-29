"""
Module to manage the dialogs.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import random as rd
from typing import Callable
from random import random
from math import pi, sin, cos

### Kivy imports ###

from kivy.properties import (
    BooleanProperty,
    NumericProperty,
    StringProperty,
    ColorProperty
)
from kivy.core.text.markup import MarkupLabel as CoreLabel
from kivy.uix.relativelayout import RelativeLayout
from kivy.animation import Animation, AnimationTransition
from kivy.uix.widget import Widget

### Local imports ###

from tools.path import (
    PATH_TEXT_FONT,
    PATH_TITLE_FONT,
    PATH_BACKGROUNDS,
    CLOSEST_MUSICS
)
from tools.graphics import (
    COLORS,
    FONTS_SIZES
)
from lupa_libraries.dialog_generator.voices import TalkingText
from lupa_libraries.sound_manager import MusicMixer, load_sounds, DynamicMusicMixer

#################
### Constants ###
#################

__version__ = "1.0.0"

### Paths ###

CURRENT_FOLDER = os.path.dirname(__file__)
RESOURCES_FOLDER = os.path.join(CURRENT_FOLDER, "resources")
SOUNDS_EFFECT_FOLDER = os.path.join(RESOURCES_FOLDER, "sound_effects")

### Sounds ###

# Note : the volume will be updated at each reload
shake_sound_dict = load_sounds(os.listdir(
    SOUNDS_EFFECT_FOLDER), SOUNDS_EFFECT_FOLDER, 1)

SHAKE_SOUND_MIXER = MusicMixer(shake_sound_dict)

# Smallest number of lines in the bubble, and space around its text
MIN_LINES_BUBBLE = 3
# Strip with the name and the title of the character
HEADER_HEIGHT = 64
BUBBLE_PADDING = 12
# Additional space below the text, for the arrow
ARROW_SPACE = 7

# Only the main character is on the left
LEFT_CHARACTER = "phil"
# Distance covered by a new character, in pixels
PORTRAIT_SLIDE = 25
# Volume of the music during the dialogs, compared to the one chosen by the user
RATIO_MUSIC_VOLUME = 0.5

SHAKE_SOUND_EFFECTS = {
    "medium": "tchak",
    "strong": "bom",
    "weak": "pat"
}

# Expression used when a character does not have the image of the first one
CLOSEST_EXPRESSIONS = {
    "embarrassed": "thinking",
    "proud": "happy",
    "malicious": "happy",
    "delighted": "happy",
    "worry": "sad",
    "happy_clay": "happy",
    "embarrassed_clay": "embarrassed"
}

#################
### Functions ###
#################


def get_flash_animation(animation: Animation | None = None, number_blinks: int = 1, blink_delay: float = 0.1) -> Animation:

    # First flash
    new_animation = Animation(opacity=0,
                              transition="linear", duration=blink_delay / 2)
    new_animation += Animation(opacity=1,
                               transition="linear", duration=blink_delay / 2)

    for counter in range(number_blinks - 1):
        random_added_delay = rd.randint(0, 2) / 10
        new_animation += Animation(
            opacity=0,
            transition="linear",
            duration=(blink_delay + random_added_delay) / 2)
        new_animation += Animation(
            opacity=1,
            transition="linear",
            duration=(blink_delay + random_added_delay) / 2)

    if animation is None:
        animation = new_animation
    else:
        animation += new_animation

    return animation


def get_expression_image(path_folder: str, expression: str) -> str:
    """
    Get the image of an expression, or of the closest one if it does not exist.
    """
    for possible_expression in (expression, CLOSEST_EXPRESSIONS.get(expression, "")):
        path_image = f"{path_folder}{possible_expression}.png"
        if os.path.exists(path_image):
            return path_image
    return path_folder + "neutral.png"


def get_shake_animation(widget: Widget, shake_type: str) -> Animation:
    """
    Return a shake animation of the given type.

    Parameters
    ----------
    shake_type : str
        Type of shake animation.

    Returns
    -------
    kivy.Animation
    """
    # For flash animations
    if shake_type == "flash":
        return get_flash_animation(
            number_blinks=3,
            blink_delay=0.2)

    original_x = widget.x
    original_y = widget.y

    if shake_type == "strong":
        shake_distance = 20
        nb_shakes = 5
        shake_speed = 200  # in px per sec
    elif shake_type == "medium":
        shake_distance = 15
        nb_shakes = 4
        shake_speed = 150  # in px per sec
    elif shake_type in ["weak", "weak_no_sound"]:
        shake_distance = 10
        nb_shakes = 2
        shake_speed = 100  # in px per sec
    animation = None

    for i in range(nb_shakes):
        if i < nb_shakes - 1:
            # Shake in a random direction
            shake_angle = random() * 4 * pi - 2 * pi
            new_x = original_x + shake_distance * cos(shake_angle)
            new_y = original_y + shake_distance * sin(shake_angle)
        else:
            # Return to original position for the last shake
            new_x = original_x
            new_y = original_y
        new_animation = Animation(pos=(
            new_x, new_y), transition="in_out_back", duration=shake_distance / shake_speed)
        if animation is None:
            animation = new_animation
        else:
            animation += new_animation

        # Add blinking for strong shakes
        if shake_type == "strong":
            animation += get_flash_animation(animation=animation)

    return animation

#############
### Class ###
#############


class DialogLayout(RelativeLayout):

    # Side of the character on the screen
    is_left = BooleanProperty(True)

    ### Content ###

    character_name = StringProperty()
    character_title = StringProperty()
    character_image = StringProperty()
    text = StringProperty()
    # Whether the background is displayed alone
    is_image_mode = BooleanProperty(False)
    # Height of the rectangle containing the text
    bubble_height = NumericProperty(0)
    # Height of the strip with the name and the title of the character
    header_height = NumericProperty(0)
    # Arrival of a character who enters the room
    portrait_opacity = NumericProperty(1)
    portrait_offset = NumericProperty(0)
    # Instructions displayed when the text is finished
    hint_text = StringProperty()
    hint_opacity = NumericProperty(0)
    # Little arrow at the end of the bubble when the text is finished, moving up and down
    arrow_opacity = NumericProperty(0)
    arrow_offset = NumericProperty(0)

    ### Fonts ###

    font_size_character_name = NumericProperty(FONTS_SIZES.dialog_name)
    font_size_character_title = NumericProperty(FONTS_SIZES.dialog_title)
    font_size_text = NumericProperty(FONTS_SIZES.dialog)
    font_ratio = NumericProperty(1)
    # Size of the texts chosen by the user
    text_ratio = NumericProperty(1)
    font_name_title = StringProperty(PATH_TITLE_FONT)
    font_name_text = StringProperty(PATH_TEXT_FONT)

    ### Colors ###

    font_color = ColorProperty(COLORS.white)
    background_color = ColorProperty(COLORS.dialog)

    ### Internal variables ###

    dialog_content_list: list[dict]
    dialog_text = ""
    # The user cannot continue during some animations
    is_shaking = False

    def __init__(
            self,
            **kwargs):
        super().__init__(**kwargs)
        self.talking_text = TalkingText(
            on_update=self.update_label, on_end=self.show_end_of_text)
        self.bind(
            width=self.update_bubble_height, font_ratio=self.update_bubble_height,
            text_ratio=self.update_bubble_height)

    def reload(
            self,
            on_dialog_end: Callable,
            color_thought: str | tuple,
            path_character_images: str,
            character_dict: dict,
            talking_speed: float,
            talking_speed_dict: dict,
            sound_mixer: DynamicMusicMixer,
            music_mixer: DynamicMusicMixer,
            dialog_content_list: list[dict],
            voice_volume: float = 0.5,
            hint_text: str = ""):
        """
        Reload all the necessary variables to play the dialog.

        Parameters
        ----------
        on_dialog_end : Callable
            Function called when the dialog is over.
        color_thought : str | tuple
            Color to use for the thoughts of the characters.
        path_character_images : str
            Path of the folder containing the character images.
        character_dict : dict
            Dictionary containing all the information about the characters.
        talking_speed : float
            Base scrolling speed of the text.
        sound_mixer : MusicMixer
            Class to play the sound effect of the dialog.
        dialog_content_list : list[dict]
            Content of the dialog.
        voice_volume : float, optional (default is 0.5)
            Volume of the voices.
        hint_text : str, optional (default is "")
            Instructions to display when the text is finished.
        """

        self.dialog_frame_counter = -1
        self.dialog_content_list = dialog_content_list
        self.on_dialog_end = on_dialog_end
        self.path_character_images = path_character_images
        self.character_dict = character_dict
        self.talking_speed_base = talking_speed
        self.talking_speed_dict = talking_speed_dict
        self.color_thought = color_thought
        self.sound_mixer = sound_mixer
        self.music_mixer = music_mixer
        self.voice_volume = voice_volume
        self.hint_text = hint_text
        self.is_shaking = False

        # The voices must be clearly heard above the music
        self.music_mixer.fade_volume(self.music_mixer.default_volume * RATIO_MUSIC_VOLUME)

        # Update the volume of the mixer
        SHAKE_SOUND_MIXER.change_volume(self.sound_mixer.volume)

        self.go_to_next_frame()

    def format_text(self):
        """
        Display the thoughts in a different color, and find where to cut the text to scroll it.
        """
        plain_text = self.dialog_text
        self.dialog_text = ""
        # Length of the text with the tags, for each number of letters displayed
        self.list_lengths = [0]
        for letter in plain_text:
            if letter == "(":
                self.dialog_text += f"[color={self.color_thought}]"
            self.dialog_text += letter
            if letter == ")":
                self.dialog_text += "[/color]"
            self.list_lengths.append(len(self.dialog_text))

    def update_bubble_height(self, *_) -> None:
        """
        Adapt the bubble to the whole text, before it is progressively displayed.

        Its size only changes for the long texts, to stay stable during most of the dialogs.
        """
        label = CoreLabel(
            font_size=self.font_size_text * self.text_ratio * self.font_ratio,
            font_name=self.font_name_text,
            text_size=(max(self.width - 2 * BUBBLE_PADDING * self.font_ratio, 1), None))
        heights = []
        for text in ("\n".join(["A"] * MIN_LINES_BUBBLE), self.dialog_text):
            label.text = text
            label.refresh()
            heights.append(label.texture.height if label.texture is not None else 0)
        self.bubble_height = max(heights) + (
            2 * BUBBLE_PADDING + ARROW_SPACE) * self.font_ratio
        self.header_height = HEADER_HEIGHT * self.text_ratio * self.font_ratio

    def update_label(self, number_letters: int):
        """
        Update the content of the dialog to make it scroll.

        Parameters
        ----------
        number_letters : int
            Number of letters to display.
        """
        self.text = self.dialog_text[:self.list_lengths[number_letters]]

    def go_to_next_frame(self):
        """
        Go to the next dialog, by setting again the character details and dialog text.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self.stop_scrolling()
        self.hide_end_of_text()
        self.dialog_frame_counter += 1

        # Change screen if the dialog is finished
        if self.dialog_frame_counter == len(self.dialog_content_list):
            self.on_dialog_end()
            return

        current_dialog_dict: dict = self.dialog_content_list[self.dialog_frame_counter]

        # Set the background of the screen
        background: str = current_dialog_dict["background"]
        self.parent.set_background(background)

        # Get the mode of the current frame (card, image alone or simple dialog)
        mode = current_dialog_dict.get("mode", "")
        self.is_image_mode = mode == "image"
        if self.is_image_mode:
            return

        if mode == "card":

            card_type = current_dialog_dict["card_type"]

            if card_type == "first_athlete":
                self.parent.create_first_athlete_popup()
            elif card_type == "progress":
                self.parent.create_progress_popup()

        else:

            # Set the character details
            character_id: str = current_dialog_dict["character"]
            character_id_for_image: str = character_id
            if character_id == "journalist":
                character_id_for_image = "ariane"
            elif character_id == "phil_coach":
                character_id_for_image = "phil"
            expression: str = current_dialog_dict.get("expression", "neutral")
            path_folder = self.path_character_images + f"{character_id_for_image}/"
            self.character_image = get_expression_image(
                path_folder=path_folder, expression=expression)

            self.is_left = character_id_for_image == LEFT_CHARACTER
            # The portrait only moves when the character enters the room
            self.stop_portrait()
            if current_dialog_dict.get("enters", False):
                self.animate_portrait()

            # Hide the name and the title of the character if necessary
            mystery: bool = current_dialog_dict.get("mystery", [False, False])
            if mystery[0]:
                self.character_name = "???"
            else:
                self.character_name = self.character_dict[character_id]["name"]
            if mystery[1]:
                self.character_title = "???"
            else:
                self.character_title = self.character_dict[character_id]["title"]

            # Set the content of the scrolling dialog
            plain_text: str = current_dialog_dict["text"]
            self.dialog_text = plain_text
            self.format_text()
            self.update_bubble_height()
            self.text = ""
            self.talking_text.start(
                text=plain_text,
                voice_id=self.character_dict[character_id]["voice"],
                expression=expression,
                delay=1 / self.talking_speed_base /
                self.talking_speed_dict["characters"].get(character_id, 1) /
                self.talking_speed_dict["emotions"].get(expression, 1),
                volume=self.voice_volume)

            # Apply the animation if needed
            if "shake" in current_dialog_dict:
                shake_type = current_dialog_dict["shake"]
                shake_animation: Animation = get_shake_animation(
                    self.parent, shake_type=shake_type)
                shake_animation.start(self.parent)
                if shake_type in SHAKE_SOUND_EFFECTS:
                    SHAKE_SOUND_MIXER.play(SHAKE_SOUND_EFFECTS[shake_type])
                self.is_shaking = True
                shake_animation.on_complete = self.finish_shaking

            # Play the sound effect if needed
            if "sound" in current_dialog_dict:
                sound_id = current_dialog_dict["sound"]
                self.sound_mixer.play(sound_id)

            # Play the music if needed
            if "music" in current_dialog_dict:
                music_id = current_dialog_dict["music"]
                if music_id not in self.music_mixer.musics:
                    music_id = CLOSEST_MUSICS.get(music_id, music_id)
                self.music_mixer.play(music_id, loop=True)

            if "volume" in current_dialog_dict:
                self.music_mixer.fade_volume(
                    self.music_mixer.default_volume * RATIO_MUSIC_VOLUME *
                    current_dialog_dict["volume"])

    def stop_scrolling(self):
        """
        Stop the text and the voice of the current frame.
        """
        self.talking_text.stop()

    def finish_shaking(self, *args):
        self.is_shaking = False

    def stop_portrait(self) -> None:
        """
        Display the portrait at its final place, even if the character was still arriving.
        """
        Animation.cancel_all(self, "portrait_opacity", "portrait_offset")
        self.portrait_opacity = 1
        self.portrait_offset = 0

    def animate_portrait(self) -> None:
        """
        Make a character who enters the room arrive from its side of the screen.
        """
        self.portrait_opacity = 0
        self.portrait_offset = (-1 if self.is_left else 1) * PORTRAIT_SLIDE * self.font_ratio
        Animation(
            portrait_opacity=1, portrait_offset=0, duration=0.18, transition="out_quad").start(self)

    def show_end_of_text(self) -> None:
        """
        Indicate that the text is finished, and that the user can continue.
        """
        self.hide_end_of_text()
        self.arrow_opacity = 1
        arrow_animation = Animation(
            arrow_offset=1, duration=0.45, transition="in_out_sine") + Animation(
                arrow_offset=0, duration=0.45, transition="in_out_sine")
        arrow_animation.repeat = True
        arrow_animation.start(self)

        if self.hint_text != "":
            animation = Animation(hint_opacity=1, duration=0.6) + \
                Animation(hint_opacity=0.35, duration=0.6)
            animation.repeat = True
            animation.start(self)

    def hide_end_of_text(self) -> None:
        Animation.cancel_all(self, "hint_opacity", "arrow_offset")
        self.hint_opacity = 0
        self.arrow_opacity = 0
        self.arrow_offset = 0

    def pass_current_frame(self):
        """
        Finish the display of the current frame or go to the next frame of the dialog.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """

        if self.is_shaking:
            return
        self.sound_mixer.stop()

        # Finish the display of the current frame if not finished
        if self.talking_text.is_talking:
            self.stop_scrolling()
            self.text = self.dialog_text
            self.show_end_of_text()

        # Go to the next frame if finished
        else:
            self.go_to_next_frame()
