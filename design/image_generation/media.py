"""
Musics and animated images displayed in the page, next to the images.

Each collection uses the script which generates these files from the command line.
"""

###############
### Imports ###
###############

### Python imports ###

import sys
import threading
from functools import lru_cache
from pathlib import Path

### Local imports ###

import generate_images as kit

DESIGN_FOLDER = kit.FOLDER.parent
sys.path += [str(DESIGN_FOLDER / "sounds"), str(DESIGN_FOLDER / "video_generation")]
import generate_videos
MUSICS_ERROR = ""
try:
    import generate_musics
# The images can be generated without the dependencies of the musics
except ImportError as error:
    generate_musics = None
    MUSICS_ERROR = (
        f"Les musiques ne sont pas affichées, car il manque {error.name}. Installez-le avec "
        f"« pip install {error.name} », puis relancez la page.")

#################
### Constants ###
#################

SIZE_NAMES = {"fast": "rapide", "sharp": "nette"}

###############
### Classes ###
###############


class Collection():
    """
    Files of the same type which are generated, compared and chosen in the page.

    Attributes
    ----------
    group : str
        Section of the page, which is also the beginning of the names of the files.
    kind : str
        Way to display the files: music or video.
    content_type : str
        Type of the files given to the browser.
    """

    group = ""
    kind = ""
    content_type = ""

    def get_names(self) -> list[str]:
        raise NotImplementedError

    def describe(self, name: str) -> dict:
        """
        Get what the page displays about a file: its description and what it needs.
        """
        raise NotImplementedError

    def get_variants(self, name: str) -> dict[int, Path]:
        raise NotImplementedError

    def get_label(self, path: Path) -> str:  # pylint: disable=unused-argument
        """
        Get what distinguishes a variant from the others.
        """
        return ""

    def get_current(self, name: str) -> Path | None:  # pylint: disable=unused-argument
        """
        Get the file which is now in the game, to compare it with the variants.
        """
        return None

    def get_source(self, name: str) -> Path | None:  # pylint: disable=unused-argument
        """
        Get the image from which a file is made, if there is one.
        """
        return None

    def get_choices(self) -> dict[str, int]:
        raise NotImplementedError

    def choose(self, name: str, number: int | None) -> None:
        raise NotImplementedError

    def generate(self, name: str, count: int, size: str) -> None:
        """
        Create new variants, whose numbers have never been used.
        """
        raise NotImplementedError

    def read(self, name: str, path: Path, version: str) -> bytes:  # pylint: disable=unused-argument
        """
        Get the content of a variant for the browser.
        """
        return path.read_bytes()


class Musics(Collection):
    """
    Musics of the game.
    """

    group = "musics"
    kind = "music"
    content_type = "audio/ogg"

    def __init__(self, server: str) -> None:
        self.comfy = generate_musics.MusicComfyUI(server=server)
        self.musics = generate_musics.select_musics([])
        self.lock = threading.Lock()

    def get_names(self) -> list[str]:
        return list(self.musics)

    def describe(self, name: str) -> dict:
        music = self.musics[name]
        return {
            "prompts": [style["prompt"] for style in music.get("alternatives", [music])],
            "needs": [],
            "use": f"{music['use']} ({music['duration']} s)"}

    def get_variants(self, name: str) -> dict[int, Path]:
        paths = (generate_musics.OUTPUT_FOLDER / name).glob("*.flac")
        return dict(sorted((int(path.stem), path) for path in paths if path.stem.isdigit()))

    def get_label(self, path: Path) -> str:
        return generate_musics.get_labels(path.parent.name).get(path.stem, "")

    def get_choices(self) -> dict[str, int]:
        return generate_musics.get_choices()

    def choose(self, name: str, number: int | None) -> None:
        generate_musics.choose_variant(name, number)

    def generate(self, name: str, count: int, size: str) -> None:
        last_number = max(self.get_variants(name), default=0)
        generate_musics.generate_musics(
            comfy=self.comfy, musics={name: self.musics[name]},
            number_variants=last_number + count, first_number=last_number + 1)

    def get_current(self, name: str) -> Path | None:
        # The musics replacing another one are compared with it
        names = [name] + [
            previous for previous, parts in generate_musics.SPLIT_MUSICS.items() if name in parts]
        paths = [generate_musics.find_installed_music(element) for element in names]
        return next((path for path in paths if path is not None), None)

    def read(self, name: str, path: Path, version: str) -> bytes:
        # The browser asks for the same file several times
        with self.lock:
            return self.prepare(path, version, self.musics[name].get("is_looping", True))

    @staticmethod
    @lru_cache(maxsize=8)
    def prepare(path: Path, _version: str, is_looping: bool) -> bytes:
        """
        Get a music as it will be in the game. The version is only there to update the cache.
        """
        return generate_musics.prepare_music(path, is_looping)

    def install(self) -> int:
        """
        Put the chosen musics in the game, and get their number.
        """
        choices = self.get_choices()
        return len(generate_musics.install_musics(
            {name: music for name, music in self.musics.items() if name in choices}))


class Videos(Collection):
    """
    Images of the game which are animated in a loop.
    """

    group = "videos"
    kind = "video"
    content_type = "video/mp4"

    def __init__(self, server: str) -> None:
        self.comfy = generate_videos.VideoComfyUI(server)
        self.movements = kit.load_json(generate_videos.PROMPTS_PATH)["movements"]
        self.images = {name: generate_videos.get_image_name(name) for name in self.movements}

    def get_names(self) -> list[str]:
        return list(self.movements)

    def describe(self, name: str) -> dict:
        return {"prompts": [self.movements[name]], "needs": [self.images[name]], "use": ""}

    def get_variants(self, name: str) -> dict[int, Path]:
        return generate_videos.get_variants(name)

    def get_label(self, path: Path) -> str:
        size_name = generate_videos.get_size_name(path)
        return SIZE_NAMES.get(size_name, size_name)

    def get_source(self, name: str) -> Path | None:
        return kit.get_final_variant(self.images[name])

    def get_choices(self) -> dict[str, int]:
        return generate_videos.get_choices()

    def choose(self, name: str, number: int | None) -> None:
        generate_videos.choose_variant(name, number)

    def generate(self, name: str, count: int, size: str) -> None:
        if size not in generate_videos.SIZES:
            raise SystemExit(f"Unknown size: {size}")
        existing = [
            path for path in self.get_variants(name).values()
            if generate_videos.get_size_name(path) == size]
        generate_videos.generate_videos(
            self.comfy, [name], generate_videos.SIZES[size], len(existing) + count)


def create_collections(server: str) -> dict[str, Collection]:
    """
    Create the collections which can be used, with their section.
    """
    collections: list[Collection] = [Videos(server)]
    if generate_musics is not None:
        collections.append(Musics(server))
    return {collection.group: collection for collection in collections}
