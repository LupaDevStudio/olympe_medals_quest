"""
Generate the missing musics of the game with ComfyUI and ACE Music v1 Flash.

Usage, from the root folder of the project (numpy, Pillow and soundfile are required):
    python design/sounds/generate_musics.py models --download "PATH/TO/ComfyUI"
    python design/sounds/generate_musics.py check
    python design/sounds/generate_musics.py generate
    python design/sounds/generate_musics.py choose emotion 2
    python design/sounds/generate_musics.py install
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import io
import shutil
import sys
import urllib.parse
from fnmatch import fnmatch
from pathlib import Path

### Dependencies ###

import numpy as np
import soundfile

### Local imports ###

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parent / "image_generation")]
from audio_tools import (
    normalize,
    remove_hiss,
    soften_treble
)
from generate_images import (
    DEFAULT_SERVER,
    ComfyUI,
    download_models,
    get_seed,
    load_json,
    print_models,
    save_bytes,
    save_json,
    set_input
)

#################
### Constants ###
#################

MUSICS_FOLDER = FOLDER.parents[1] / "resources" / "musics"
OUTPUT_FOLDER = FOLDER / "output"
MODELS_PATH = FOLDER / "models.json"
WORKFLOWS_FOLDER = FOLDER / "workflows"
CREDITS_PATH = FOLDER.parents[1] / "licenses" / "credits.json"
# Previous music of the game replaced by several ones, when all of them are installed
SPLIT_MUSICS = {"game": [f"game_{level}" for level in range(1, 6)]}
# Text displayed in the credits for the generated musics
MODEL_CREDIT = "Created with ACE Music v1 Flash"
AUTHOR = "Lupa Dev Studio"

# Loudness of the musics of the game, in LUFS
LOUDNESS = -17.5
# Below this level, the beginning and the end of a music are removed
SILENCE_LEVEL = 0.004
# Duration of the overlap between the end and the beginning of a loop, in seconds
LOOP_OVERLAP = 2.5
# Number of samples written at the same time
BLOCK_SIZE = 2**16

#############
### Class ###
#############


class MusicComfyUI(ComfyUI):
    """
    Client of ComfyUI for the workflows creating sounds.
    """

    def read_result(self, result: dict) -> bytes:
        """
        Get the content of the audio file created by a workflow.
        """
        for output in result.get("outputs", {}).values():
            for file in output.get("audio", []):
                return self.request("/view?" + urllib.parse.urlencode(file))
        for message in result.get("status", {}).get("messages", []):
            if message[0] == "execution_error":
                raise SystemExit(
                    f"Error in the node {message[1].get('node_type')}: "
                    f"{message[1].get('exception_message')}")
        raise SystemExit("ComfyUI did not return any music.")

#################
### Functions ###
#################


def select_musics(patterns: list[str]) -> dict[str, dict]:
    """
    Find the musics corresponding to at least one pattern, all of them by default.
    """
    musics = load_json(FOLDER / "musics.json")
    selection = {
        name: music for name, music in musics.items()
        if patterns == [] or any(fnmatch(name, pattern) for pattern in patterns)}
    if selection == {}:
        raise SystemExit("Unknown music. The names are: " + ", ".join(musics))
    return selection


def get_variant_path(name: str, number: int) -> Path:
    return OUTPUT_FOLDER / name / f"{number}.flac"


def get_choices() -> dict[str, int]:
    path = OUTPUT_FOLDER / "choices.json"
    return load_json(path) if path.exists() else {}


def get_labels(name: str) -> dict[str, str]:
    """
    Get the style of the variants of a music, when it has several ones.
    """
    path = OUTPUT_FOLDER / "labels.json"
    return load_json(path).get(name, {}) if path.exists() else {}


def save_label(name: str, number: int, label: str) -> None:
    """
    Save the style of a variant, which stays the right one if the prompts change.
    """
    path = OUTPUT_FOLDER / "labels.json"
    labels = load_json(path) if path.exists() else {}
    save_json(path, {**labels, name: {**labels.get(name, {}), str(number): label}})


def choose_variant(name: str, number: int | None) -> None:
    """
    Save the variant of a music to put in the game, or cancel the choice without any number.
    """
    if number is None:
        save_json(OUTPUT_FOLDER / "choices.json", {
            key: value for key, value in get_choices().items() if key != name})
        return
    if not get_variant_path(name=name, number=number).exists():
        raise SystemExit(f"The variant {number} of {name} does not exist.")
    save_json(OUTPUT_FOLDER / "choices.json", {**get_choices(), name: number})


def prepare_workflow(music: dict, seed: int) -> dict:
    """
    Prepare the workflow creating a music.
    """
    workflow = load_json(WORKFLOWS_FOLDER / "text_to_music.json")
    # An empty text for the lyrics means that nobody sings
    inputs = {
        "caption": music["prompt"], "lyrics": "", "duration": music["duration"], "seed": seed}
    set_input(workflow, "Score", **inputs)
    set_input(workflow, "Music", **inputs)
    set_input(workflow, "Sampler", seed=seed)
    return workflow


def generate_musics(
        comfy: MusicComfyUI, musics: dict[str, dict], number_variants: int,
        first_number: int = 1) -> None:
    """
    Generate the variants of the musics which do not exist yet, from a given number.
    """
    for name, music in musics.items():
        for number in range(first_number, number_variants + 1):
            path = get_variant_path(name=name, number=number)
            if path.exists():
                continue
            print(f"{name} {number}/{number_variants}...", flush=True)
            # Each variant has the next style of the list
            styles = music.get("alternatives", [{}])
            style = styles[(number - 1) % len(styles)]
            content = comfy.run(prepare_workflow(
                music={**music, **style}, seed=get_seed(name, number)))
            save_bytes(path, content)
            save_label(name=name, number=number, label=style.get("label", ""))
    print(f"Listen to the musics in {OUTPUT_FOLDER}")


def trim_silence(signal: np.ndarray) -> np.ndarray:
    loud = np.flatnonzero(np.abs(signal).max(axis=1) > SILENCE_LEVEL)
    return signal[loud[0]:loud[-1] + 1] if len(loud) > 0 else signal


def create_loop(signal: np.ndarray, size: int) -> np.ndarray:
    """
    Mix the end of a music with its beginning, to repeat it without interruption.

    Parameters
    ----------
    signal : np.ndarray
        Signal with one column for each channel.
    size : int
        Number of samples of the overlap.

    Returns
    -------
    np.ndarray
        Signal shorter than the first one, whose last sample precedes the first one.
    """
    size = min(size, len(signal) // 4)
    progress = np.linspace(0, np.pi / 2, size)[:, None]
    result = signal[:len(signal) - size].copy()
    result[:size] = signal[:size] * np.sin(progress) + signal[-size:] * np.cos(progress)
    return result


def prepare_music(path: Path, is_looping: bool = True) -> bytes:
    """
    Get a music as it is in the game: without silence, hiss nor shrill sounds, looped and with the right
    volume.

    Parameters
    ----------
    path : Path
        Variant created by the model.
    is_looping : bool, optional (default is True)
        Whether the end is mixed with the beginning.

    Returns
    -------
    bytes
        Content of a file with the format ogg, which does not add any silence at the end, contrary
        to mp3.
    """
    signal, sample_rate = soundfile.read(path, always_2d=True)
    signal = remove_hiss(trim_silence(signal), sample_rate=sample_rate)
    signal = soften_treble(signal, sample_rate=sample_rate)
    if is_looping:
        signal = create_loop(signal, size=int(LOOP_OVERLAP * sample_rate))
    signal = normalize(signal, sample_rate=sample_rate, loudness=LOUDNESS)
    content = io.BytesIO()
    with soundfile.SoundFile(
            content, "w", samplerate=sample_rate, channels=signal.shape[1],
            format="OGG", subtype="VORBIS") as file:
        for start in range(0, len(signal), BLOCK_SIZE):
            file.write(signal[start:start + BLOCK_SIZE])
    return content.getvalue()


def find_installed_music(name: str, folder: Path = MUSICS_FOLDER) -> Path | None:
    """
    Get the file of a music in the game, whatever its format.
    """
    return next(iter(sorted(folder.glob(f"{name}.*"))), None)


def remove_music(name: str, folder: Path) -> None:
    """
    Remove a music from the game, and keep the original ones in the folder output/backup.
    """
    path = find_installed_music(name=name, folder=folder)
    # The previous generated musics are not kept
    if path is not None and path.suffix != ".ogg":
        backup_folder = OUTPUT_FOLDER / "backup"
        backup_folder.mkdir(parents=True, exist_ok=True)
        shutil.move(path, backup_folder / path.name)


def update_credits(names: list[str], musics: dict[str, dict], removed: list[str]) -> None:
    """
    Replace the authors of the previous musics in the credits of the game.
    """
    credits_dict = load_json(CREDITS_PATH)
    for name in removed:
        credits_dict["musics"].pop(name, None)
    for name in names:
        credits_dict["musics"][name] = {
            "title_in_game": musics[name]["title"], "title": MODEL_CREDIT, "author": AUTHOR,
            "link": ""}
    save_json(CREDITS_PATH, credits_dict)


def install_musics(musics: dict[str, dict], folder: Path = MUSICS_FOLDER) -> list[str]:
    """
    Put the chosen variants in the game, the first one by default, and update the credits.

    The musics which are replaced are moved to the folder output/backup.

    Returns
    -------
    list[str]
        Names of the musics installed.
    """
    choices = get_choices()
    list_installed = []
    for name in musics:
        path = get_variant_path(name=name, number=choices.get(name, 1))
        if not path.exists():
            continue
        content = prepare_music(path, is_looping=musics[name].get("is_looping", True))
        remove_music(name=name, folder=folder)
        save_bytes(folder / f"{name}.ogg", content)
        list_installed.append(name)
    removed = [
        name for name, parts in SPLIT_MUSICS.items()
        if all((folder / f"{part}.ogg").exists() for part in parts)]
    for name in removed:
        remove_music(name=name, folder=folder)
    update_credits(names=list_installed, musics=musics, removed=removed)
    return list_installed

#################
### Execution ###
#################


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    parser.add_argument("--server", default=DEFAULT_SERVER, help="address of ComfyUI")
    commands = parser.add_subparsers(dest="command", required=True)
    models = commands.add_parser("models", help="show or download the model")
    models.add_argument("--download", type=Path, metavar="COMFYUI_FOLDER")
    commands.add_parser("check", help="check the model and the nodes installed in ComfyUI")
    for command, help_text in (
            ("list", "show the musics and their prompts"),
            ("generate", "generate the musics"),
            ("install", "put the chosen variants in the game")):
        command_parser = commands.add_parser(command, help=help_text)
        command_parser.add_argument("patterns", nargs="*", help="names, all by default")
        if command == "generate":
            command_parser.add_argument("--variants", type=int, default=4)
            command_parser.add_argument(
                "--redo", action="store_true", help="remove the existing variants before")
    choose = commands.add_parser("choose", help="choose the variant of one or several musics")
    choose.add_argument("choices", nargs="+", metavar="NAME NUMBER")
    arguments = parser.parse_args()

    comfy = MusicComfyUI(server=arguments.server)
    if arguments.command == "models":
        if arguments.download is None:
            print_models(path=MODELS_PATH)
        else:
            download_models(comfy_folder=arguments.download, models_path=MODELS_PATH)
        return
    if arguments.command == "check":
        missing = comfy.get_missing_elements(folder=WORKFLOWS_FOLDER)
        print("Missing:\n- " + "\n- ".join(missing) if missing else "Everything is ready.")
        return
    if arguments.command == "choose":
        names, numbers = arguments.choices[::2], arguments.choices[1::2]
        if len(names) != len(numbers) or not all(number.isdigit() for number in numbers):
            raise SystemExit("Give a number after each name.")
        for name, number in zip(names, numbers):
            choose_variant(name=name, number=int(number))
        return

    musics = select_musics(patterns=arguments.patterns)
    if arguments.command == "list":
        for name, music in musics.items():
            print(f"{name} ({music['duration']} s, {music['use']})\n    {music['prompt']}")
    elif arguments.command == "generate":
        if arguments.redo:
            if arguments.patterns == []:
                raise SystemExit("Give the names of the musics to generate again.")
            for name in musics:
                for path in (OUTPUT_FOLDER / name).glob("*.flac"):
                    path.unlink()
        generate_musics(comfy=comfy, musics=musics, number_variants=arguments.variants)
    elif arguments.command == "install":
        list_installed = install_musics(musics=musics)
        print(f"{len(list_installed)} musics installed: " + ", ".join(list_installed))


if __name__ == "__main__":
    main()
