"""
Cut the recordings of La Sonothèque used in the dialogs, and give them the same volume.

Usage, from the root folder of the project, with the files downloaded from
https://lasonotheque.org in a folder (the number of each sound is in the name of its file):
    python design/sounds/prepare_dialog_sounds.py "PATH/TO/THE/RECORDINGS"
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import sys
from pathlib import Path

### Dependencies ###

import numpy as np
import soundfile

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_tools import (
    MAX_PEAK,
    measure_loudness,
    save_wav
)

#################
### Constants ###
#################

SOUNDS_FOLDER = Path(__file__).resolve().parent.parent.parent / "resources" / "sounds"
SAMPLE_RATE = 32000

# Loudness in LUFS of the events, of the sounds heard behind the voices, and of the continuous ones
EVENT, AMBIENCE, BACKGROUND = -17, -21, -28

# Lowest frequency in hertz of the recordings where the wind or the steps make the microphone rumble
HIGH_PASS = {514: 110}
# Highest frequency in hertz of the recordings which must seem to come from behind a wall
LOW_PASS = {6229: 2200}

# Name in the game: (loudness, duration of the final fade, parts)
# Part: (number of the recording, start, end, time in the result, speed, volume)
SOUNDS: dict[str, tuple[float, float, list[tuple[int, float, float, float, float, float]]]] = {
    "angry_cat": (EVENT, 0.15, [(1901, 3.82, 5.5, 0, 1, 1)]),
    "applause": (EVENT, 3, [(21, 2, 11, 0, 1, 1)]),
    # Somebody who drops to the floor
    "body_fall": (EVENT, 0.2, [(2453, 0.1, 1, 0, 1, 1)]),
    "bone_crack": (EVENT, 0.2, [(596, 26.53, 27.25, 0, 1, 1)]),
    "bubbles": (AMBIENCE, 0.5, [(150, 11.3, 18.4, 0, 1, 1)]),
    "carpentry": (EVENT, 0.2, [(559, 3.02, 6, 0, 1, 1), (5, 7.1, 9.5, 3.1, 1, 1)]),
    "chair": (EVENT, 0.1, [(3053, 0.27, 0.85, 0, 0.75, 1), (3053, 0.27, 0.85, 0.85, 0.88, 0.8)]),
    "clapperboard": (EVENT, 0.2, [(1011, 16.15, 16.75, 0, 1, 1)]),
    "clay": (EVENT, 0.15, [(495, 7.78, 8.8, 0, 1, 1)]),
    "cutlery": (AMBIENCE, 1, [(1193, 11.4, 19.2, 0, 1, 1)]),
    "door_close": (EVENT, 0.2, [(1501, 0.15, 0.9, 0, 1, 1)]),
    "drops": (AMBIENCE, 1, [(1382, 1.02, 9.6, 0, 1, 1)]),
    "duck": (EVENT, 0.2, [(276, 0.25, 3, 0, 1, 1)]),
    # People shouting outside, from Pixabay
    "fans": (AMBIENCE - 3, 2.5, [(6229, 0.4, 10.4, 0, 1, 1)]),
    "gavel": (EVENT, 0.1, [(1589, 0.02, 0.69, 0, 1, 1)]),
    "goat": (EVENT, 0.1, [(280, 0.17, 0.95, 0, 1, 1)]),
    "hammer": (EVENT, 0.2, [(5, 7.1, 10.1, 0, 1, 1)]),
    "horn": (EVENT, 0.03, [(254, 0.02, 0.2, 0, 1, 1), (254, 0.02, 0.2, 0.3, 1, 1)]),
    "knock": (EVENT, 0.1, [(15, 3.34, 4.1, 0, 1, 1)]),
    "meow": (EVENT, 0.05, [(494, 0, 0.5, 0, 1, 1)]),
    "pans": (EVENT, 0.3, [(380, 0, 0.75, index, 1, 1) for index in range(8)]),
    "paper": (EVENT, 0.2, [(785, 13.5, 15, 0, 1, 1)]),
    "party": (EVENT, 1.2, [
        (1553, 0.05, 0.8, 0, 1, 1), (1553, 0.05, 0.8, 0.22, 0.87, 0.8),
        (1553, 0.05, 0.8, 0.5, 1.15, 0.9), (21, 3, 6, 0.1, 1, 0.5)]),
    "power_off": (EVENT, 0.2, [(1092, 0.27, 0.9, 0, 1, 1)]),
    "power_on": (EVENT, 0.2, [(1092, 2.4, 3, 0, 1, 1)]),
    # Somebody who is coming closer
    "running": (EVENT - 6, 0.1, [
        (514, 5.64 + 0.36 * step, 6 + 0.36 * step, 0.36 * step, 1, 0.12 * 1.42**step) for step in range(7)]),
    "sea": (BACKGROUND, 4, [(267, 20, 45, 0, 1, 1)]),
    "ship_horn": (EVENT, 0.4, [(3507, 0, 4.4, 0, 1, 1)]),
    "snores": (AMBIENCE, 0.3, [
        (170, 8.55, 10.15, 0, 1, 1), (170, 28.95, 30.45, 2.6, 1, 1), (170, 36.3, 37.75, 5.2, 1, 1)]),
    "stamp": (EVENT, 0.1, [(2460, 0.06, 0.5, 0, 1, 1)]),
    "toast": (EVENT, 0.1, [(1330, 0.03, 0.55, 0, 1, 1), (1330, 0.03, 0.55, 0.21, 1.06, 0.8)]),
    # Only the beginning, where the wheel does not slow down yet
    "wheel": (AMBIENCE, 1, [(140, 1, 11, 0, 1, 1)]),
}

#################
### Functions ###
#################


def read_part(folder: Path, number: int, start: float, end: float, speed: float) -> np.ndarray:
    """
    Read a part of a recording, with only one channel and the sample rate of the game.

    Parameters
    ----------
    folder : Path
        Folder of the recordings.
    number : int
        Number of the sound in La Sonothèque, or in Pixabay.
    start : float
        Beginning of the part in seconds.
    end : float
        End of the part in seconds.
    speed : float
        Speed of the part, which also changes its pitch.

    Returns
    -------
    np.ndarray
        Signal between -1 and 1.
    """
    paths = [*folder.glob(f"*ID_{number:04d}_*.*"), *folder.glob(f"*-{number}.mp3")]
    if len(paths) != 1:
        raise SystemExit(
            f"There must be one file for the sound {number}: https://lasonotheque.org/s{number:04d}.html")
    with soundfile.SoundFile(paths[0]) as file:
        rate = file.samplerate
        file.seek(int(start * rate))
        signal = file.read(int((end - start) * rate), always_2d=True).mean(axis=1)
    # Some recordings are not centred on zero
    signal = signal - signal.mean()
    # Remove the frequencies which are too high for the new sample rate
    new_length = int(len(signal) * SAMPLE_RATE / rate / speed)
    spectrum = np.fft.rfft(signal)[:new_length // 2 + 1]
    spectrum[:int(HIGH_PASS.get(number, 0) * len(signal) / rate)] = 0
    if number in LOW_PASS:
        frequencies = np.arange(len(spectrum)) * rate / len(signal)
        spectrum = spectrum / (1 + (frequencies / LOW_PASS[number])**4)
    return np.fft.irfft(spectrum, new_length) * new_length / len(signal)


def equalize(signal: np.ndarray, loudness: float) -> np.ndarray:
    """
    Give the same loudness to all the sounds, by rounding off the highest peaks of the short ones.
    """
    # The sounds shorter than the blocks of the measure would seem quieter than they are
    padded = np.pad(signal, (0, max(0, int(0.4 * SAMPLE_RATE) - len(signal))))
    signal = signal * 10**((loudness - measure_loudness(padded, SAMPLE_RATE)) / 20)
    knee = 0.6 * MAX_PEAK
    above = np.maximum(np.abs(signal) - knee, 0)
    limited = knee + (MAX_PEAK - knee) * np.tanh(above / (MAX_PEAK - knee))
    return np.where(above > 0, np.sign(signal) * limited, signal)


def create_sound(folder: Path, name: str) -> np.ndarray:
    """
    Assemble the parts of a sound.
    """
    loudness, fade, parts = SOUNDS[name]
    signals = [
        (int(time * SAMPLE_RATE), volume * read_part(folder, number, start, end, speed))
        for number, start, end, time, speed, volume in parts]
    result = np.zeros(max(position + len(signal) for position, signal in signals))
    for position, signal in signals:
        edge = min(len(signal), int(0.004 * SAMPLE_RATE))
        signal[:edge] *= np.linspace(0, 1, edge)
        signal[-edge:] *= np.linspace(1, 0, edge)
        result[position:position + len(signal)] += signal
    length = int(fade * SAMPLE_RATE)
    result[-length:] *= np.cos(np.linspace(0, np.pi / 2, length))**2
    return equalize(result, loudness)

#################
### Execution ###
#################


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n", maxsplit=1)[0])
    parser.add_argument("folder", type=Path, help="folder of the recordings")
    folder = parser.parse_args().folder
    for name in SOUNDS:
        signal = create_sound(folder, name)
        save_wav(SOUNDS_FOLDER / f"{name}.wav", signal, SAMPLE_RATE)
        print(
            f"{name}: {len(signal) / SAMPLE_RATE:.1f} s, "
            f"{measure_loudness(signal, SAMPLE_RATE):.1f} LUFS, peak {np.abs(signal).max():.2f}")


if __name__ == "__main__":
    main()
