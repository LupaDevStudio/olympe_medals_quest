"""
Generate the syllables spoken by the characters during the dialogs.

Each voice is saved in one file containing all its syllables one after the other. They are
assembled by the game according to the text.

Usage, from the root folder of the project (numpy is required):
    python design/voices/generate_voices.py
"""

###############
### Imports ###
###############

### Python imports ###

import wave
from math import cos, exp, pi
from pathlib import Path

### Dependencies ###

import numpy as np

#################
### Constants ###
#################

VOICES_FOLDER = Path(__file__).resolve().parents[2] / "resources" / "voices"

# Same values as in `src/audio/speech.ts`, which reads the syllables in this order
SAMPLE_RATE = 16000
CONSONANTS = ("", "p", "s", "m")
VOWELS = ("a", "e", "i", "o", "u")
SYLLABLE_SIZE = round(0.24 * SAMPLE_RATE)

# Resonances of the mouth for each vowel, in Hz
FORMANTS = {
    "a": (780, 1300, 2550),
    "e": (480, 1850, 2550),
    "i": (310, 2150, 2900),
    "o": (460, 880, 2450),
    "u": (330, 900, 2300)
}

# pitch: in Hz, tract: size of the mouth (the higher, the smaller), breath: quantity of air
VOICES = {
    "olympe": {"pitch": 290, "tract": 1.15, "breath": 0.03},
    "phil": {"pitch": 172, "tract": 1.02, "breath": 0.03},
    # Same voice, quieter and muffled, since it is only heard by Phil
    "phil_thoughts": {
        "pitch": 164, "tract": 1.0, "breath": 0.01, "softness": 0.6, "loudness": 0.5},
    "hector": {"pitch": 138, "tract": 0.97, "breath": 0.06},
    "ariane": {"pitch": 262, "tract": 1.12, "breath": 0.07},
    "narcisse": {"pitch": 148, "tract": 0.99, "breath": 0.02},
    "diana": {"pitch": 345, "tract": 1.21, "breath": 0.03},
    "theresa": {"pitch": 225, "tract": 1.07, "breath": 0.09},
    "simon": {"pitch": 98, "tract": 0.87, "breath": 0.04},
    "atlas": {"pitch": 112, "tract": 0.91, "breath": 0.02},
    "midas": {"pitch": 160, "tract": 0.95, "breath": 0.02},
    "daphne": {"pitch": 280, "tract": 1.10, "breath": 0.05},
    "clerk": {"pitch": 126, "tract": 0.94, "breath": 0.05},
    "icarus": {"pitch": 210, "tract": 1.07, "breath": 0.04},
    "clio": {"pitch": 244, "tract": 1.13, "breath": 0.01}
}

#################
### Functions ###
#################


def apply_resonance(signal: np.ndarray, frequency: float, bandwidth: float) -> np.ndarray:
    """
    Amplify a signal around a frequency, as the mouth does.
    """
    radius = exp(-pi * bandwidth / SAMPLE_RATE)
    factor_1 = 2 * radius * cos(2 * pi * frequency / SAMPLE_RATE)
    factor_2 = -radius**2
    result = np.zeros(len(signal))
    previous_1 = previous_2 = 0.
    for index, value in enumerate(signal):
        current = value + factor_1 * previous_1 + factor_2 * previous_2
        result[index] = current
        previous_1, previous_2 = current, previous_1
    return result / np.abs(result).max()


def soften(signal: np.ndarray, size: int) -> np.ndarray:
    return np.convolve(signal, np.hanning(size + 2)[1:-1] / np.hanning(size + 2).sum(), "same")


def create_syllable(
        consonant: str, vowel: str, pitch: float, tract: float, breath: float,
        softness: float, loudness: float, generator: np.random.Generator) -> np.ndarray:
    """
    Create one syllable, whose vowel is constant to be linked to the next one.

    Parameters
    ----------
    consonant : str
        Type of consonant: p (short), s (blown), m (hummed) or an empty string.
    vowel : str
        Vowel of the syllable.
    pitch, tract, breath, softness, loudness : float
        Characteristics of the voice.
    generator : np.random.Generator
        Generator of the noise.

    Returns
    -------
    np.ndarray
        Signal between -1 and 1.
    """
    times = np.arange(SYLLABLE_SIZE) / SAMPLE_RATE
    noise = generator.standard_normal(SYLLABLE_SIZE)
    harmonics = range(1, int(0.45 * SAMPLE_RATE / pitch))
    source = sum(
        np.sin(2 * pi * number * pitch * times) / number**(1.25 + softness)
        for number in harmonics) + breath * noise

    first, second, third = (frequency * tract for frequency in FORMANTS[vowel])
    signal = apply_resonance(source, first, 110) \
        + (0.5 - 0.3 * softness) * apply_resonance(source, second, 150) \
        + (0.16 - 0.12 * softness) * apply_resonance(source, third, 220) \
        + 0.45 * np.sin(2 * pi * pitch * times)
    signal /= np.sqrt((signal**2).mean())

    # The consonants are soft, otherwise the speech is jerky. The highest and the loudest parts of
    # the noise are removed, since they sound like crackles
    soft_noise = np.clip(soften(np.diff(noise, prepend=0), 5), -0.6, 0.6) * (1 - 0.6 * softness)
    if consonant == "m":
        hum = 1.1 * np.sin(2 * pi * pitch * times) + 0.3 * np.sin(4 * pi * pitch * times)
        opening = np.clip((times - 0.018) / 0.035, 0, 1)
        signal = signal * opening + hum * (1 - opening)
    elif consonant == "p":
        closing = 1 - 0.75 * np.exp(-((times - 0.012) / 0.012)**2)
        signal = signal * closing + 0.3 * soft_noise * np.exp(-times / 0.006)
    elif consonant == "s":
        blow = np.exp(-((times - 0.022) / 0.014)**2)
        signal = signal * (1 - 0.6 * blow) + 0.3 * soft_noise * blow
    # Each syllable becomes slightly quieter, to be distinguished from the next one
    return 0.3 * loudness * signal * (0.6 + 0.4 * np.exp(-np.maximum(times - 0.04, 0) / 0.07))


def save_voice(voice_id: str, voice: dict) -> None:
    """
    Save all the syllables of a voice.
    """
    generator = np.random.default_rng(0)
    signal = np.concatenate([
        create_syllable(
            consonant=consonant, vowel=vowel, generator=generator,
            **{"softness": 0, "loudness": 1, **voice})
        for consonant in CONSONANTS for vowel in VOWELS])
    samples = (np.clip(signal, -0.98, 0.98) * 32767).astype("<i2")
    Path(VOICES_FOLDER).mkdir(exist_ok=True)
    with wave.open(str(Path(VOICES_FOLDER) / f"{voice_id}.wav"), "wb") as file:
        file.setparams((1, 2, SAMPLE_RATE, 0, "NONE", ""))
        file.writeframes(samples.tobytes())

#################
### Execution ###
#################


if __name__ == "__main__":
    for voice_id, voice in VOICES.items():
        save_voice(voice_id=voice_id, voice=voice)
        print(f"{voice_id} saved")
