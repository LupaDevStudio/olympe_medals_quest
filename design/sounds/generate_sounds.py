"""
Generate the sound effects of the game.

All the sounds are computed, so they are free of rights.

Usage, from the root folder of the project (numpy is required):
    python design/sounds/generate_sounds.py
"""

###############
### Imports ###
###############

### Python imports ###

import sys
from pathlib import Path

### Dependencies ###

import numpy as np

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_tools import (
    normalize,
    save_wav
)

#################
### Constants ###
#################

SOUNDS_FOLDER = Path(__file__).resolve().parents[2] / "resources" / "sounds" / "effects"
SAMPLE_RATE = 32000
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
GENERATOR = np.random.default_rng(7)

#############
### Tools ###
#############


def get_frequency(note: str) -> float:
    """
    Get the frequency of a note such as "A4".
    """
    return 440 * 2**((NOTES.index(note[:-1]) - 9) / 12 + int(note[-1]) - 4)


def get_times(duration: float) -> np.ndarray:
    return np.arange(int(duration * SAMPLE_RATE)) / SAMPLE_RATE


def mix(*layers: tuple[float, np.ndarray]) -> np.ndarray:
    """
    Add several sounds, each one with the moment when it begins.
    """
    size = max(int(start * SAMPLE_RATE) + len(sound) for start, sound in layers)
    result = np.zeros(size)
    for start, sound in layers:
        index = int(start * SAMPLE_RATE)
        result[index:index + len(sound)] += sound
    return result


def filter_noise(duration: float, low: float, high: float) -> np.ndarray:
    """
    Create a noise with only the frequencies between two limits.
    """
    size = int(duration * SAMPLE_RATE)
    frequencies = np.maximum(np.fft.rfftfreq(size, 1 / SAMPLE_RATE), 1)
    gain = 1 / (1 + (low / frequencies)**4) / (1 + (frequencies / high)**4)
    noise = np.fft.irfft(np.fft.rfft(GENERATOR.standard_normal(size)) * gain, size)
    return noise / noise.std() / 3


def shape(sound: np.ndarray, attack: float, release: float) -> np.ndarray:
    """
    Make a sound begin and finish gradually.
    """
    times = np.arange(len(sound)) / SAMPLE_RATE
    end = len(sound) / SAMPLE_RATE
    return sound * np.clip(times / attack, 0, 1) * np.clip((end - times) / release, 0, 1)


def sweep(first: float, last: float, duration: float) -> np.ndarray:
    """
    Create a pure sound going from a frequency to another one.
    """
    times = get_times(duration)
    frequencies = first * (last / first)**(times / duration)
    return np.sin(2 * np.pi * np.cumsum(frequencies) / SAMPLE_RATE)


def bell(note: str, duration: float, brightness: float = 1) -> np.ndarray:
    """
    Create the sound of a small metal bar.
    """
    times = get_times(duration)
    frequency = get_frequency(note)
    sound = sum(
        level * np.sin(2 * np.pi * ratio * frequency * times) * np.exp(-times * speed / duration)
        for ratio, level, speed in (
            (1, 1, 5), (2, 0.35 * brightness, 7), (3.01, 0.22 * brightness, 11),
            (5.4, 0.12 * brightness, 22)))
    return shape(sound, attack=0.002, release=0.03)


def brass(note: str, duration: float, fall: float = 0) -> np.ndarray:
    """
    Create the sound of a trumpet.

    Parameters
    ----------
    note : str
        Note such as "A4".
    duration : float
        Duration in seconds.
    fall : float, optional (default is 0)
        Number of semitones lost at the end of the note.

    Returns
    -------
    np.ndarray
        Signal.
    """
    times = get_times(duration)
    progress = times / duration
    vibrato = 0.012 * np.sin(2 * np.pi * 5.5 * times) * np.clip(times / 0.25 - 0.6, 0, 1)
    pitch = get_frequency(note) * 2**(-fall * progress**2 / 12) * (1 + vibrato)
    phase = 2 * np.pi * np.cumsum(pitch) / SAMPLE_RATE
    # The high harmonics appear after the first ones, like with a real instrument
    opening = np.clip(times / 0.06, 0, 1) * (1 - 0.35 * progress)
    sound = sum(
        np.sin(number * phase) / number * np.exp(-0.33 * number * (1.5 - opening))
        for number in range(1, 13))
    return shape(sound, attack=0.02, release=min(0.12, duration / 3))


def clap() -> np.ndarray:
    """
    Create the sound of two hands, always slightly different.
    """
    center = GENERATOR.uniform(900, 2300)
    sound = filter_noise(0.06, 0.6 * center, 1.7 * center)
    return sound * np.exp(-get_times(0.06) / GENERATOR.uniform(0.006, 0.014))


def applause(duration: float, number: int) -> np.ndarray:
    """
    Create the applause of a crowd, which begins quickly and stops slowly.
    """
    starts = duration * GENERATOR.beta(1.3, 2.2, number)
    return mix(
        (0, np.zeros(int(duration * SAMPLE_RATE))),
        *((start, GENERATOR.uniform(0.25, 1) * clap()) for start in starts))


def cheer(duration: float) -> np.ndarray:
    """
    Create the clamour of a crowd, made of many voices saying "aaah".
    """
    times = get_times(duration)
    source = np.zeros(len(times))
    for _ in range(45):
        pitch = GENERATOR.uniform(140, 420)
        rise = 1 + GENERATOR.uniform(0.05, 0.3) * np.clip(times / (0.4 * duration), 0, 1)
        wobble = 1 + 0.02 * np.sin(2 * np.pi * GENERATOR.uniform(3, 7) * times + pitch)
        phase = 2 * np.pi * np.cumsum(pitch * rise * wobble) / SAMPLE_RATE + pitch
        source += sum(np.sin(number * phase) / number for number in range(1, 9))
    # Resonances of an open mouth
    frequencies = np.fft.rfftfreq(len(times), 1 / SAMPLE_RATE)
    gain = sum(
        level * np.exp(-((frequencies - center) / width)**2)
        for center, width, level in ((800, 260, 1), (1250, 300, 0.6), (2700, 500, 0.2)))
    voices = np.fft.irfft(np.fft.rfft(source) * gain, len(times))
    sound = voices / voices.std() / 3 + 0.5 * filter_noise(duration, 500, 2600)
    return sound * np.clip(times / 0.25, 0, 1) * np.clip((duration - times) / (0.6 * duration), 0, 1)

##############
### Sounds ###
##############


def create_click() -> np.ndarray:
    times = get_times(0.07)
    return sweep(950, 620, 0.07) * np.exp(-times / 0.014) \
        + 0.25 * filter_noise(0.07, 1500, 5000) * np.exp(-times / 0.003)


def create_back() -> np.ndarray:
    times = get_times(0.09)
    return sweep(620, 380, 0.09) * np.exp(-times / 0.02)


def create_popup() -> np.ndarray:
    return shape(sweep(330, 700, 0.12), 0.01, 0.09) \
        + 0.12 * shape(filter_noise(0.12, 800, 3500), 0.03, 0.08)


def create_page() -> np.ndarray:
    # The page is lifted, then it flies away
    return shape(filter_noise(0.2, 900, 3200), 0.05, 0.13) \
        + 0.5 * shape(filter_noise(0.2, 2500, 6000), 0.1, 0.08)


def create_refused() -> np.ndarray:
    times = get_times(0.09)
    note = shape(np.sin(2 * np.pi * 175 * times) + 0.4 * np.sin(2 * np.pi * 525 * times), 0.005, 0.03)
    return mix((0, note), (0.12, 0.85 * note))


def create_fight_start() -> np.ndarray:
    # A roll of drums, then a gong with the crowd
    hits = [
        (0.9 * (index / 26)**0.93, (0.25 + 0.75 * index / 26) * create_drum(160, 0.12))
        for index in range(26)]
    times = get_times(2.2)
    gong = sum(
        level * np.sin(2 * np.pi * frequency * times + frequency) * np.exp(-times / length)
        for frequency, level, length in (
            (98, 1, 0.9), (147, 0.7, 0.8), (233, 0.6, 0.6), (311, 0.45, 0.5), (523, 0.25, 0.3),
            (740, 0.2, 0.2)))
    gong = shape(gong, 0.004, 0.5)
    return mix(*hits, (0.95, 1.1 * create_drum(90, 0.4)), (0.95, gong), (1.05, 0.6 * cheer(2)))


def create_drum(frequency: float, duration: float) -> np.ndarray:
    times = get_times(duration)
    return sweep(1.5 * frequency, 0.8 * frequency, duration) * np.exp(-4 * times / duration) \
        + 0.5 * filter_noise(duration, 300, 3500) * np.exp(-14 * times / duration)


def create_crowd() -> np.ndarray:
    return mix((0, cheer(2.2)), (0.15, 0.9 * applause(2.4, 260)))


def create_score() -> np.ndarray:
    # The points quickly go up
    notes = [get_frequency("G4") * 2**(step / 12) for step in (0, 2, 4, 5, 7, 9, 11, 12)]
    layers = []
    for index, frequency in enumerate(notes):
        times = get_times(0.07)
        tick = shape(np.sin(2 * np.pi * frequency * times), 0.002, 0.03) * np.exp(-times / 0.03)
        layers.append((0.06 * index, 0.7 * tick))
    return mix(*layers, (0.48, bell("G5", 0.5, brightness=0.5)))


def create_injury() -> np.ndarray:
    times = get_times(0.35)
    whine = shape(sweep(620, 210, 0.45), 0.02, 0.2) * (
        1 + 0.3 * np.sin(2 * np.pi * 14 * get_times(0.45)))
    return mix(
        (0, 1.4 * create_drum(110, 0.35)),
        (0, 0.6 * filter_noise(0.35, 100, 900) * np.exp(-times / 0.05)),
        (0.16, 0.45 * whine))


def create_victory() -> np.ndarray:
    # Three short notes, then a big chord with the crowd
    layers = [(start, 0.8 * brass(note, 0.13)) for start, note in (
        (0, "G4"), (0.15, "G4"), (0.3, "G4"))]
    layers += [(0.45, 0.6 * brass(note, 0.32)) for note in ("C5", "E4", "G4")]
    layers += [(0.8, 0.55 * brass(note, 0.2)) for note in ("A4", "F4", "C5")]
    layers += [(1.03, 0.6 * brass(note, 1.2)) for note in ("E5", "C5", "G4", "C4")]
    layers += [(1.03, 0.8 * create_drum(80, 0.5)), (1, 0.45 * create_crowd())]
    return mix(*layers)


def create_defeat() -> np.ndarray:
    # The trumpet which laughs at the losers
    layers = [(0.34 * index, brass(note, 0.3, fall=0.6))
              for index, note in enumerate(("A#3", "A3", "G#3"))]
    times = get_times(1.1)
    last = brass("G3", 1.1, fall=2.5) * (1 + 0.35 * np.sin(2 * np.pi * 6 * times))
    return mix(*layers, (1.02, last))


def create_medal(notes: list[str], delay: float, number_sparkles: int) -> np.ndarray:
    """
    Create a small melody of bells, more and more brilliant with the value of the medal.
    """
    layers = [(delay * index, bell(note, 1.1)) for index, note in enumerate(notes)]
    end = delay * (len(notes) - 1)
    layers += [
        (end + 0.1 + 0.07 * index, 0.22 * bell(note, 0.5, brightness=1.5))
        for index, note in enumerate(["C7", "E7", "G7", "E7", "G7", "C8"][:number_sparkles])]
    return mix(*layers)


def create_achievement() -> np.ndarray:
    layers = [(0.07 * index, 0.7 * bell(note, 0.6))
              for index, note in enumerate(("D5", "F#5", "A5"))]
    return mix(*layers, (0.21, bell("D6", 1.1, brightness=1.4)))


def create_objective() -> np.ndarray:
    return mix((0, 0.8 * bell("G5", 0.35, brightness=0.6)), (0.12, bell("C6", 0.7, brightness=0.8)))


# Function creating each sound and its loudness, in LUFS
SOUNDS = {
    "click": (create_click, -27),
    "back": (create_back, -27),
    "popup": (create_popup, -27),
    "refused": (create_refused, -25),
    "fight_start": (create_fight_start, -18),
    "crowd": (create_crowd, -20),
    "score": (create_score, -23),
    "injury": (create_injury, -20),
    "victory": (create_victory, -17),
    "defeat": (create_defeat, -19),
    "medal_bronze": (lambda: create_medal(["E5", "G5"], 0.13, 0), -20),
    "medal_silver": (lambda: create_medal(["E5", "G5", "C6"], 0.12, 3), -20),
    "medal_gold": (lambda: create_medal(["C5", "E5", "G5", "C6", "E6"], 0.1, 6), -19),
    "achievement": (create_achievement, -20),
    "objective": (create_objective, -21),
    "page": (create_page, -29)
}

#################
### Execution ###
#################


if __name__ == "__main__":
    for sound_id, (create_sound, loudness) in SOUNDS.items():
        signal = normalize(create_sound(), sample_rate=SAMPLE_RATE, loudness=loudness)
        save_wav(SOUNDS_FOLDER / f"{sound_id}.wav", signal=signal, sample_rate=SAMPLE_RATE)
        print(f"{sound_id}: {len(signal) / SAMPLE_RATE:.2f} s")
