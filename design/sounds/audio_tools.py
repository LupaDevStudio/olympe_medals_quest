"""
Tools to measure and to save sounds, shared by the sound effects and the musics.
"""

###############
### Imports ###
###############

### Python imports ###

import wave
from pathlib import Path

### Dependencies ###

import numpy as np

#################
### Constants ###
#################

# Highest value allowed in the files, to avoid the saturation
MAX_PEAK = 0.89

#################
### Functions ###
#################


def measure_loudness(signal: np.ndarray, sample_rate: int) -> float:
    """
    Measure the loudness perceived by the ear (ITU-R BS.1770).

    Parameters
    ----------
    signal : np.ndarray
        Signal between -1 and 1, with one column for each channel.
    sample_rate : int
        Number of samples per second.

    Returns
    -------
    float
        Loudness in LUFS.
    """
    signal = signal.reshape(len(signal), -1)
    # The ear is less sensitive to the low sounds and more to the high ones
    frequencies = np.fft.rfftfreq(len(signal), 1 / sample_rate)
    ratio = 1j * np.maximum(frequencies, 1e-3)
    shelf_1, shelf_2 = 1500 / 1.26, 1500 * 1.26
    high_shelf = (ratio + shelf_1) / (ratio + shelf_2) * shelf_2 / shelf_1
    high_pass = (ratio / (ratio + 38))**2
    weighted = np.fft.irfft(
        np.fft.rfft(signal, axis=0) * (high_shelf * high_pass)[:, None], len(signal), axis=0)

    # Only the blocks loud enough are taken into account
    size = min(int(0.4 * sample_rate), len(signal))
    starts = range(0, len(signal) - size + 1, max(size // 4, 1))
    powers = np.array([(weighted[start:start + size]**2).mean(axis=0).sum() for start in starts])
    powers = powers[powers > 10**-6.9]
    if len(powers) == 0:
        return -70.
    powers = powers[powers > 0.1 * powers.mean()]
    return float(-0.691 + 10 * np.log10(powers.mean()))


def normalize(signal: np.ndarray, sample_rate: int, loudness: float) -> np.ndarray:
    """
    Change the volume to get a given loudness, without saturation.
    """
    signal = signal * 10**((loudness - measure_loudness(signal, sample_rate)) / 20)
    peak = np.abs(signal).max()
    return signal * min(1, MAX_PEAK / peak) if peak > 0 else signal


def save_wav(path: Path, signal: np.ndarray, sample_rate: int) -> None:
    """
    Save a signal with only one channel.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(sample_rate)
        file.writeframes((np.clip(signal, -1, 1) * 32767).astype("<i2").tobytes())
