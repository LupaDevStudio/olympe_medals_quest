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
# Maximum level of the high frequencies, in decibels compared to the ones between 200 and 2000 Hz.
# It comes from the first musics of the game, which are never tiring
REFERENCE_BAND = (200, 2000)
MAX_TREBLE_LEVELS = {(2000, 4000): -10, (4000, 8000): -15, (8000, 16000): -20}
# Maximum reduction of a band, in decibels, to keep the clarity of the instruments
MAX_REDUCTION = 9
# The musics created by the model often have a constant hiss in the high frequencies
HISS_START = (1500, 3000)
HISS_REDUCTION = 20
# Duration used to find the constant part of the sound, in seconds
HISS_WINDOW = 1.5
# Level above the noise from which a sound is considered as a note, in decibels
NOTE_LEVEL = 9
FRAME_SIZE = 2048

#################
### Functions ###
#################


def get_fast_size(size: int) -> int:
    """
    Get the first size above the given one for which the Fourier transform is fast.
    """
    while True:
        rest = size
        for factor in (2, 3, 5):
            while rest % factor == 0:
                rest //= factor
        if rest == 1:
            return size
        size += 1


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
    size = get_fast_size(len(signal))
    frequencies = np.fft.rfftfreq(size, 1 / sample_rate)
    ratio = 1j * np.maximum(frequencies, 1e-3)
    shelf_1, shelf_2 = 1500 / 1.26, 1500 * 1.26
    high_shelf = (ratio + shelf_1) / (ratio + shelf_2) * shelf_2 / shelf_1
    high_pass = (ratio / (ratio + 38))**2
    weighted = np.fft.irfft(
        np.fft.rfft(signal, size, axis=0) * (high_shelf * high_pass)[:, None], size,
        axis=0)[:len(signal)]

    # Only the blocks loud enough are taken into account
    size = min(int(0.4 * sample_rate), len(signal))
    starts = range(0, len(signal) - size + 1, max(size // 4, 1))
    powers = np.array([(weighted[start:start + size]**2).mean(axis=0).sum() for start in starts])
    powers = powers[powers > 10**-6.9]
    if len(powers) == 0:
        return -70.
    powers = powers[powers > 0.1 * powers.mean()]
    return float(-0.691 + 10 * np.log10(powers.mean()))


def smooth(values: np.ndarray, size: int, axis: int) -> np.ndarray:
    """
    Compute the moving average of an array along an axis.
    """
    widths = [(0, 0)] * values.ndim
    widths[axis] = (size // 2, size - 1 - size // 2)
    padded = np.pad(values, widths, mode="edge")
    return np.lib.stride_tricks.sliding_window_view(padded, size, axis=axis).mean(axis=-1)


def compute_hiss_gains(powers: np.ndarray, frequencies: np.ndarray, frame_rate: float) -> np.ndarray:
    """
    Find how much each part of a spectrogram must be reduced to remove the hiss.

    The hiss is constant in time and spread over the frequencies. Thus, the notes, which are
    higher than the frequencies around them, and the percussions, which are higher than the
    moments around them, are kept.

    Parameters
    ----------
    powers : np.ndarray
        Power of each frame (rows) and each frequency (columns).
    frequencies : np.ndarray
        Frequencies of the columns, in Hertz.
    frame_rate : float
        Number of frames per second.

    Returns
    -------
    np.ndarray
        Gains between 0 and 1, with the same shape as the powers.
    """
    # Level of the noise in each band: the median ignores the notes
    size, step = 17, 8
    bands = np.lib.stride_tricks.sliding_window_view(powers, size, axis=1)[:, ::step]
    levels = smooth(np.median(bands, axis=2), size=3, axis=0) + 1e-20
    centers = frequencies[size // 2::step][:levels.shape[1]]

    # Constant part of this noise, from the quietest moments around each frame
    half = max(round(HISS_WINDOW * frame_rate / 2), 1)
    padded = np.pad(levels, ((half, half), (0, 0)), mode="reflect" if len(levels) > half else "edge")
    windows = np.lib.stride_tricks.sliding_window_view(padded, 2 * half + 1, axis=0)
    hiss = smooth(np.percentile(windows[..., ::4], 30, axis=2), size=9, axis=0)

    min_gain = 10**(-HISS_REDUCTION / 20)
    band_gains = np.sqrt(np.clip(1 - 1.6 * hiss / levels, min_gain**2, 1))
    positions = np.clip(
        np.interp(frequencies, centers, np.arange(len(centers))), 0, len(centers) - 1)
    lower = np.minimum(positions.astype(int), len(centers) - 2)
    weights = positions - lower

    def extend(values: np.ndarray) -> np.ndarray:
        return values[:, lower] * (1 - weights) + values[:, lower + 1] * weights

    # The notes last several frames, contrary to the random peaks of the noise
    ratios = smooth(powers, size=9, axis=0) / extend(smooth(levels, size=9, axis=0))
    notes = np.clip((10 * np.log10(ratios + 1e-12) - NOTE_LEVEL + 3) / 3, 0, 1)
    gains = np.maximum(extend(band_gains), smooth(notes, size=3, axis=1))
    # Nothing changes in the low frequencies
    strength = np.interp(frequencies, HISS_START, (0, 1))
    return 1 - strength * (1 - gains)


def remove_hiss(signal: np.ndarray, sample_rate: int) -> np.ndarray:
    """
    Remove the constant background noise of a music.

    Parameters
    ----------
    signal : np.ndarray
        Signal between -1 and 1, with one column for each channel.
    sample_rate : int
        Number of samples per second.

    Returns
    -------
    np.ndarray
        Signal without hiss, with the same length.
    """
    step = FRAME_SIZE // 4
    padded = np.pad(signal, ((FRAME_SIZE, 2 * FRAME_SIZE), (0, 0)))
    window = np.sqrt(np.hanning(FRAME_SIZE + 1)[:-1])
    frames = np.lib.stride_tricks.sliding_window_view(padded, FRAME_SIZE, axis=0)[::step]
    spectrum = np.fft.rfft(frames * window, axis=2)
    # The same gains for all the channels, to keep the stereo image
    gains = compute_hiss_gains(
        powers=(np.abs(spectrum)**2).sum(axis=1),
        frequencies=np.fft.rfftfreq(FRAME_SIZE, 1 / sample_rate), frame_rate=sample_rate / step)
    frames = np.fft.irfft(spectrum * gains[:, None], FRAME_SIZE, axis=2) * window
    result = np.zeros_like(padded, dtype=float)
    for index, frame in enumerate(frames):
        result[index * step:index * step + FRAME_SIZE] += frame.T
    # Sum of the squares of the overlapping windows
    return result[FRAME_SIZE:FRAME_SIZE + len(signal)] / 2


def soften_treble(signal: np.ndarray, sample_rate: int) -> np.ndarray:
    """
    Reduce the high frequencies of a music if they are too loud.

    Parameters
    ----------
    signal : np.ndarray
        Signal between -1 and 1, with one column for each channel.
    sample_rate : int
        Number of samples per second.

    Returns
    -------
    np.ndarray
        Signal whose high frequencies are at most as loud as in the other musics of the game.
    """
    size = get_fast_size(len(signal))
    spectrum = np.fft.rfft(signal, size, axis=0)
    frequencies = np.fft.rfftfreq(size, 1 / sample_rate)
    powers = (np.abs(spectrum)**2).sum(axis=1)

    def get_level(band: tuple[int, int]) -> float:
        is_inside = (frequencies >= band[0]) & (frequencies < band[1])
        return 10 * np.log10(powers[is_inside].sum() + 1e-12)

    reference = get_level(REFERENCE_BAND)
    centers, reductions = [REFERENCE_BAND[1] * 0.7], [0.]
    for band, max_level in MAX_TREBLE_LEVELS.items():
        excess = get_level(band) - reference - max_level
        centers.append(np.sqrt(band[0] * band[1]))
        # The reduction never becomes smaller for the higher frequencies, to sound natural
        reductions.append(max(min(max(excess, 0), MAX_REDUCTION), reductions[-1]))
    gains = np.interp(np.log(np.maximum(frequencies, 1)), np.log(centers), reductions)
    return np.fft.irfft(spectrum * 10**(-gains / 20)[:, None], size, axis=0)[:len(signal)]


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
