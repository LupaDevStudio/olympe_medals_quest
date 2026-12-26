"""
Module to make the characters talk with syllables chosen according to the text.

The sound of a whole sentence is created before being played: the rhythm is thus the same on all
the platforms, and the pitch can follow the punctuation even where Kivy cannot change it.
"""

###############
### Imports ###
###############

### Python imports ###

import os
import sys
import tempfile
import unicodedata
import wave
from array import array
from bisect import bisect_right
from functools import lru_cache
from typing import Callable

### Kivy imports ###

from kivy.clock import Clock
from kivy.core.audio import Sound, SoundLoader

### Local imports ###

from tools.path import (
    ANDROID_MODE,
    IOS_MODE,
    PATH_APP_FOLDER
)

#################
### Constants ###
#################

VOICES_FOLDER = os.path.join(os.path.dirname(__file__), "resources", "voices")
# The phones do not always have a temporary folder
TEMPORARY_FOLDER = PATH_APP_FOLDER if ANDROID_MODE or IOS_MODE else tempfile.gettempdir()

### Files of the voices ###

SAMPLE_RATE = 16000
# Order of the syllables in the files
CONSONANTS = ("", "p", "s", "m")
VOWELS = ("a", "e", "i", "o", "u")
SYLLABLE_SIZE = round(0.24 * SAMPLE_RATE)

### Text ###

# Number of letters during which the text stops after a punctuation mark
PAUSES = {",": 4, ".": 4, "!": 4, "?": 4, "…": 4, ":": 3, ";": 3, "(": 3, ")": 3}
# Suffix of the voice used for the text between parentheses, if the character has one
THOUGHTS_SUFFIX = "_thoughts"
DICT_CONSONANTS = {
    **dict.fromkeys("bcdgkpqtx", "p"),
    **dict.fromkeys("fhjsvz", "s"),
    **dict.fromkeys("lmnrw", "m")
}
# Groups of vowels which are pronounced differently
DICT_VOWELS = {
    "ou": "u", "oo": "u", "au": "o", "eau": "o", "ai": "e", "ei": "e", "eu": "e", "ea": "i",
    "ee": "i", "oi": "a", "oy": "a", "y": "i"
}

### Rhythm, in seconds ###

# Duration of a syllable, in number of letters displayed
LETTERS_PER_SYLLABLE = 5
SYLLABLE_DURATIONS = (0.125, 0.17)
# Time during which two syllables are mixed, to link them
LINK_DURATION = 0.045
START_DURATION = 0.012
END_DURATION = 0.09
# Number of frames to stop a voice which has not finished
FADE_OUT_FRAMES = 4

### Intonation ###

# Average pitch and amplitude of the variations for each expression
EXPRESSIONS = {
    "happy": (1.04, 1.2),
    "happy_wink": (1.05, 1.3),
    "happy_clay": (1.04, 1.2),
    "delighted": (1.08, 1.5),
    "proud": (1., 1.1),
    "surprised": (1.10, 1.4),
    "angry": (1., 1.5),
    "sad": (0.94, 0.6),
    "worry": (1.02, 0.8),
    "embarrassed": (1.02, 0.8),
    "embarrassed_clay": (1.02, 0.8),
    "thinking": (0.98, 0.8),
    "malicious": (0.95, 0.9),
    "disinterested": (0.96, 0.4)
}
# The pitches are rounded to use again the same syllables
PITCH_STEP = 0.015

#################
### Functions ###
#################


def get_letter_times(text: str, delay: float) -> list[float]:
    """
    Get the time at which each letter of a text is displayed.

    Parameters
    ----------
    text : str
        Text to display, without tags.
    delay : float
        Time between two letters, in seconds.

    Returns
    -------
    list[float]
        Times since the beginning, in seconds.
    """
    times, time = [], 0.
    for letter in text:
        time += delay
        times.append(time)
        time += delay * (PAUSES.get(letter, 1) - 1)
    return times


def get_syllables(text: str) -> list[tuple[int, str, str]]:
    """
    Get the position, the type of consonant and the vowel of all the syllables of a text.
    """
    # Remove the accents, but keep the same positions
    letters = [
        unicodedata.normalize("NFD", letter)[0].lower().replace("œ", "e") for letter in text]
    syllables, consonant, position = [], "", 0
    while position < len(letters):
        letter = letters[position]
        if letter in "aeiouy":
            end = position + 1
            while end < len(letters) and letters[end] in "aeiouy":
                end += 1
            group = "".join(letters[position:end])
            vowel = DICT_VOWELS.get(group, DICT_VOWELS.get(group[-1], group[-1]))
            syllables.append((position, consonant, vowel))
            position, consonant = end, ""
            continue
        consonant = DICT_CONSONANTS.get(letter, "")
        position += 1
    return syllables


def get_phrases(text: str) -> list[tuple[int, int, str]]:
    """
    Get the start, the end and the punctuation of the parts of a text separated by pauses.
    """
    phrases, start = [], 0
    for index, letter in enumerate(text):
        if letter in PAUSES or index == len(text) - 1:
            end = index if letter in PAUSES else index + 1
            if any(character.isalnum() for character in text[start:end]):
                # The last mark is the most expressive one, for example in "?!"
                mark = text[end:end + 4].strip().split(" ")[0]
                phrases.append((start, end, "?" if "?" in mark else mark[:1]))
            start = index + 1
    return phrases


def get_pitch(position: float, left: int, mark: str, expression: str) -> float:
    """
    Get the pitch of a syllable compared to the normal one of the voice.

    Parameters
    ----------
    position : float
        Position in the phrase, between 0 and 1.
    left : int
        Number of syllables after this one in the phrase.
    mark : str
        Punctuation mark at the end of the phrase.
    expression : str
        Expression of the character.

    Returns
    -------
    float
        Factor to apply to the pitch.
    """
    average, amplitude = EXPRESSIONS.get(expression, (1., 1.))
    # The voice goes down slowly, with a slight accent every three syllables
    variation = 0.06 - 0.11 * position + (0.03 if left % 3 == 0 else -0.01)
    if mark == "?":
        variation += 0.07 * max(0, 3 - left)
    elif mark == "!":
        variation += 0.05
    elif mark == "," and left == 0:
        variation += 0.05
    elif left == 0:
        variation -= 0.05
    return average * (1 + amplitude * variation)


@lru_cache(maxsize=20)
def has_voice(voice_id: str) -> bool:
    return os.path.exists(os.path.join(VOICES_FOLDER, f"{voice_id}.wav"))


@lru_cache(maxsize=20)
def load_voice(voice_id: str) -> array:
    with wave.open(os.path.join(VOICES_FOLDER, f"{voice_id}.wav"), "rb") as file:
        samples = array("h", file.readframes(file.getnframes()))
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


@lru_cache(maxsize=600)
def get_syllable(voice_id: str, consonant: str, vowel: str, pitch_level: int) -> array:
    """
    Get the samples of a syllable, read faster or slower to change its pitch.
    """
    samples = load_voice(voice_id)
    start = SYLLABLE_SIZE * (
        CONSONANTS.index(consonant) * len(VOWELS) + VOWELS.index(vowel))
    samples = samples[start:start + SYLLABLE_SIZE]
    speed = 1 + pitch_level * PITCH_STEP
    result = array("h")
    for index in range(int((SYLLABLE_SIZE - 1) / speed)):
        position = index * speed
        first = int(position)
        ratio = position - first
        result.append(int(samples[first] * (1 - ratio) + samples[first + 1] * ratio))
    return result


def create_speech(text: str, voice_id: str, expression: str, delay: float) -> array:
    """
    Create the sound of a whole text.

    Parameters
    ----------
    text : str
        Text to say, without tags.
    voice_id : str
        Voice of the character.
    expression : str
        Expression of the character.
    delay : float
        Time between two letters of the text, in seconds.

    Returns
    -------
    array
        Samples of the sound, empty if there is nothing to say.
    """
    times = get_letter_times(text=text, delay=delay)
    syllables = get_syllables(text)
    duration = min(max(LETTERS_PER_SYLLABLE * delay, SYLLABLE_DURATIONS[0]), SYLLABLE_DURATIONS[1])
    speech = array("h")

    for start, end, mark in get_phrases(text):
        phrase_syllables = [
            syllable for syllable in syllables if start <= syllable[0] < end] or [(start, "", "e")]
        start_time = times[start]
        is_thinking = text.count("(", 0, start) > text.count(")", 0, start)
        phrase_voice_id = voice_id + THOUGHTS_SUFFIX
        if not is_thinking or not has_voice(phrase_voice_id):
            phrase_voice_id = voice_id
        # The syllables are regular, so some of them are not said if the text is too fast
        number = max(1, round((times[end - 1] + delay - start_time) / duration))
        step = (times[end - 1] + delay - start_time) / number
        step = min(max(step, SYLLABLE_DURATIONS[0]), SYLLABLE_DURATIONS[1])
        for index in range(number):
            _, consonant, vowel = phrase_syllables[index * len(phrase_syllables) // number]
            pitch = get_pitch(
                position=index / number, left=number - 1 - index, mark=mark,
                expression=expression)
            add_syllable(
                speech=speech,
                syllable=get_syllable(
                    phrase_voice_id, consonant, vowel, round((pitch - 1) / PITCH_STEP)),
                start=round((start_time + index * step) * SAMPLE_RATE),
                duration=round(step * SAMPLE_RATE),
                is_first=index == 0, is_last=index == number - 1)
    return speech


def add_syllable(
        speech: array, syllable: array, start: int, duration: int, is_first: bool,
        is_last: bool) -> None:
    """
    Add a syllable to a speech, linked to the previous one.

    Parameters
    ----------
    speech : array
        Samples of the speech, modified by the function.
    syllable : array
        Samples of the syllable.
    start : int
        Position of the beginning of the syllable.
    duration : int
        Number of samples before the next syllable.
    is_first : bool
        Whether the syllable is the first one of a phrase.
    is_last : bool
        Whether the syllable is the last one of a phrase.
    """
    fade_in = round((START_DURATION if is_first else LINK_DURATION) * SAMPLE_RATE)
    fade_out = round((END_DURATION if is_last else LINK_DURATION) * SAMPLE_RATE)
    samples = syllable[:duration + (fade_out // 2 if is_last else fade_out)]
    fade_out = min(fade_out, len(samples) - fade_in)
    for index in range(fade_in):
        samples[index] = int(samples[index] * index / fade_in)
    for index in range(fade_out):
        samples[-1 - index] = int(samples[-1 - index] * index / fade_out)

    # Mix the part in common with the previous syllable
    if start > len(speech):
        speech.frombytes(bytes(2 * (start - len(speech))))
    number_common = min(len(speech) - start, len(samples))
    for index in range(number_common):
        value = speech[start + index] + samples[index]
        speech[start + index] = max(-32768, min(32767, value))
    speech.extend(samples[number_common:])


def fade_out(sound: Sound) -> None:
    """
    Stop a sound in a few frames, since a sudden stop is heard as a crackle.
    """
    step = sound.volume / FADE_OUT_FRAMES

    def reduce_volume(*_) -> bool:
        if sound.state == "play" and sound.volume > 1.5 * step:
            sound.volume -= step
            return True
        sound.stop()
        sound.unload()
        return False

    Clock.schedule_interval(reduce_volume, 0)

#############
### Class ###
#############


class TalkingText():
    """
    Class to display a text letter by letter while a character says it.
    """

    # Several files are used in turn, since the previous one can still be read
    number_files = 3

    def __init__(self, on_update: Callable[[int], None], on_end: Callable | None = None) -> None:
        """
        Parameters
        ----------
        on_update : Callable[[int], None]
            Function called with the number of letters to display.
        on_end : Callable | None, optional (default is None)
            Function called when all the letters are displayed.
        """
        self.on_update = on_update
        self.on_end = on_end
        self.sound: Sound | None = None
        self.times: list[float] = []
        self.file_index = 0
        self.is_talking = False

    def start(
            self, text: str, voice_id: str, expression: str = "neutral", delay: float = 0.03,
            volume: float = 1) -> None:
        """
        Begin to display and to say a text.

        Parameters
        ----------
        text : str
            Text to say, without tags.
        voice_id : str
            Voice of the character.
        expression : str, optional (default is "neutral")
            Expression of the character.
        delay : float, optional (default is 0.03)
            Time between two letters, in seconds.
        volume : float, optional (default is 1)
            Volume of the voice.
        """
        self.stop()
        self.times = get_letter_times(text=text, delay=delay)
        if volume > 0:
            speech = create_speech(
                text=text, voice_id=voice_id, expression=expression, delay=delay)
            self.sound = self.load_speech(speech) if len(speech) > 0 else None
            if self.sound is not None:
                self.sound.volume = volume
                self.sound.play()
        self.is_talking = True
        self.start_time = Clock.get_time()
        Clock.schedule_interval(self.update, 0)

    def load_speech(self, speech: array) -> Sound | None:
        """
        Load a speech in Kivy, which can only read files.
        """
        self.file_index = (self.file_index + 1) % self.number_files
        path = os.path.join(
            TEMPORARY_FOLDER, f"olympe_voice_{os.getpid()}_{self.file_index}.wav")
        if sys.byteorder == "big":
            speech.byteswap()
        try:
            with wave.open(path, "wb") as file:
                file.setparams((1, 2, SAMPLE_RATE, 0, "NONE", ""))
                file.writeframes(speech.tobytes())
        except OSError:
            # The game can continue without the voices
            return None
        return SoundLoader.load(path)

    def update(self, *_) -> None:
        number_letters = bisect_right(self.times, Clock.get_time() - self.start_time)
        self.on_update(number_letters)
        if number_letters == len(self.times):
            self.is_talking = False
            Clock.unschedule(self.update)
            if self.on_end is not None:
                self.on_end()

    def stop(self) -> None:
        """
        Stop the voice and the text.
        """
        self.is_talking = False
        Clock.unschedule(self.update)
        if self.sound is not None:
            fade_out(self.sound)
            self.sound = None
