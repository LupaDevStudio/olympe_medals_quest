"""
Page to choose the generated images, musics and videos, and to generate others, in the browser.

Usage, from the root folder of the project, with ComfyUI opened to generate something:
    python design/image_generation/app.py
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import io
import json
import re
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

### Dependencies ###

from PIL import Image

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_images as kit
from export import create_archive
from media import MUSICS_ERROR, Collection, create_collections

#################
### Constants ###
#################

HOST = "127.0.0.1"
DEFAULT_PORT = 8350
PAGE_PATH = kit.FOLDER / "app.html"
NAMES_PATH = kit.PROJECT_FOLDER / "resources" / "languages" / "characters_french.json"
# Executed after the installation, in this order
INSTALL_SCRIPTS = [
    kit.PROJECT_FOLDER / "design" / "create_room_thumbnails.py",
    kit.PROJECT_FOLDER / "scripts" / "generate_assets.py"]
THUMBNAIL_SIZE = 360
MAX_BODY_SIZE = 1_000_000
MAX_VARIANTS = 12

#################
### Functions ###
#################


def get_group(name: str, characters: list[str]) -> str:
    """
    Get the group in which an image is displayed: a character or a type of image.
    """
    parts = Path(name).with_suffix("").parts
    character_id = parts[-1].split("_")[-1] if len(parts) == 2 else parts[1] if len(parts) > 2 else ""
    if parts[0] in ("references", "retouches", "characters") and character_id in characters:
        return character_id
    if parts[0] == "passes":
        return "passes"
    if parts[-1].startswith("arena_"):
        return "arenas"
    return parts[0] if parts[0] in ("backgrounds", "title") else "others"


def get_time(path: Path) -> float:
    """
    Get the date of a file, or 0 if it has just been removed.
    """
    try:
        return path.stat().st_mtime
    except FileNotFoundError:
        return 0


@lru_cache(maxsize=None)
def get_model_name(path: Path, time: float) -> str:
    """
    Get the model of a variant. The time of the file is given to read it again if it changes.
    """
    return kit.get_model_name(path)


def get_state_of_image(name: str, image: dict, choices: dict[str, int]) -> dict:
    """
    Get the variants of an image, and whether they were made before the current reference.
    """
    reference_time = 0.
    if image["kind"] != "reference":
        for reference in image.get("references", []):
            path = kit.get_chosen_variant(
                kit.get_character_name(reference, use_retouch=image["kind"] != "retouch"))
            if path is not None:
                reference_time = max(reference_time, get_time(path))
    variants = []
    for path in kit.get_variants(name):
        time = get_time(path)
        variants.append({
            "number": int(path.stem), "model": get_model_name(path, time),
            # The address changes with the file, so that the browser does not show an old one
            "version": int(max(time, get_time(kit.get_cutout_path(path))) * 1000),
            "is_old": time < reference_time})
    return {"name": name, "variants": variants, "choice": choices.get(name)}


def get_states_of_collection(group: str, collection: Collection) -> list[dict]:
    """
    Get the variants of all the musics or of all the videos.
    """
    choices = collection.get_choices()
    states = []
    for name in collection.get_names():
        source = collection.get_source(name)
        source_time = 0. if source is None else get_time(source)
        states.append({
            "name": f"{group}/{name}", "choice": choices.get(name),
            "has_current": collection.get_current(name) is not None, "variants": [
                {"number": number, "model": collection.get_label(path),
                 "version": int(get_time(path) * 1000), "is_old": get_time(path) < source_time}
                for number, path in collection.get_variants(name).items()]})
    return states


@lru_cache(maxsize=2000)
def create_thumbnail(path: Path, _version: str, size: int) -> bytes:
    """
    Create a light version of an image. The version is only there to update the cache.
    """
    with Image.open(path) as image:
        image = image.convert("RGBA")
        if size > 0:
            image.thumbnail((size, size))
        content = io.BytesIO()
        image.save(content, "WEBP", quality=90)
    return content.getvalue()

###############
### Classes ###
###############


class Studio():
    """
    Choices of the user, and generations executed one after the other.
    """

    def __init__(self, server: str, batch_size: int = 4) -> None:
        self.comfy = kit.ComfyUI(server=server)
        self.batch_size = batch_size
        # The names of the musics and of the videos start with their section, like the images
        self.collections = create_collections(server)
        self.images = {
            name: image for name, image in kit.load_images_dict().items()
            if image["kind"] not in kit.DERIVED_KINDS}
        self.characters = list(kit.load_json(kit.FOLDER / "prompts.json")["characters"])
        self.lock = threading.Condition()
        self.jobs: list[dict] = []
        self.current: dict | None = None
        self.messages: list[dict] = []
        self.number_messages = 0
        if MUSICS_ERROR != "":
            self.add_message(MUSICS_ERROR, is_error=True)

    def find_collection(self, name: str) -> tuple[Collection | None, str]:
        """
        Get the collection of a file and its name in it, or None for the images.
        """
        group, _, short_name = name.partition("/")
        collection = self.collections.get(group)
        if collection is not None and short_name not in collection.get_names():
            raise SystemExit(f"Unknown name: {name}")
        return collection, short_name

    ### Choices ###

    @property
    def notes_path(self) -> Path:
        return kit.OUTPUT_FOLDER / "notes.json"

    def get_notes(self) -> dict[str, str]:
        return kit.load_json(self.notes_path) if self.notes_path.exists() else {}

    def choose(self, name: str, number: int | None) -> None:
        """
        Choose a variant, or cancel the choice without any number.
        """
        self.check_name(name)
        collection, short_name = self.find_collection(name)
        with self.lock:
            if collection is not None:
                collection.choose(short_name, None if number is None else int(number))
                if number is not None:
                    self.write_note(name, "")
                return
            if number is not None:
                kit.choose_variant(name=name, number=int(number))
                # The remark was about the variants which did not suit
                self.write_note(name, "")
                return
            choices = kit.get_choices()
            if choices.pop(name, None) is not None:
                kit.save_json(kit.OUTPUT_FOLDER / "choices.json", choices)

    def write_note(self, name: str, text: str) -> None:
        self.check_name(name)
        with self.lock:
            notes = {**self.get_notes(), name: str(text).strip()}
            kit.save_json(self.notes_path, {key: note for key, note in notes.items() if note})

    def center_zoom(self, name: str, x: float, y: float) -> None:
        """
        Choose the point of the model on which a zoom is centred, in proportion of its size.
        """
        self.check_name(name)
        place = kit.get_chosen_variant(self.images[name]["references"][0])
        if place is None:
            raise SystemExit("Choose the place first.")
        zoom = {
            "variant": int(place.stem), "point": [min(max(float(value), 0), 1) for value in (x, y)]}
        with self.lock:
            kit.save_json(kit.OUTPUT_FOLDER / "zooms.json", {**kit.get_zooms(), name: zoom})

    def check_name(self, name: str) -> None:
        if name not in self.images and self.find_collection(name)[0] is None:
            raise SystemExit(f"Unknown image: {name}")

    ### Generations ###

    def add_jobs(self, names: list[str], action: str, count: int = 4, size: str = "fast") -> None:
        """
        Add some work to do.

        Parameters
        ----------
        names : list[str]
            Images to generate, empty to install the choices.
        action : str
            "add" for more variants, "replace" to also remove the previous ones, or "install".
        count : int, optional (default is 4)
            Number of variants to generate for each image.
        size : str, optional (default is "fast")
            Size of the videos: fast or sharp.
        """
        if action not in ("add", "replace", "install"):
            raise SystemExit(f"Unknown action: {action}")
        for name in names:
            self.check_name(name)
        count = min(max(int(count), 1), MAX_VARIANTS)
        with self.lock:
            waiting = [job["name"] for job in self.jobs]
            self.jobs += [
                {"name": name, "action": action, "count": count, "size": size}
                for name in ([""] if action == "install" else self.sort(names)) if name not in waiting]
            self.lock.notify_all()

    def sort(self, names: list[str]) -> list[str]:
        # The references are needed by the other images
        order = list(self.images)
        return sorted(names, key=lambda name: order.index(name) if name in order else len(order))

    def cancel(self) -> None:
        with self.lock:
            self.jobs = []

    def add_message(self, text: str, is_error: bool = False) -> None:
        self.number_messages += 1
        self.messages = [
            *self.messages[-4:], {"id": self.number_messages, "text": text, "is_error": is_error}]

    def generate(self, name: str, action: str, count: int, size: str = "fast") -> None:
        """
        Generate new variants, whose numbers and thus whose seeds have never been used.
        """
        collection, short_name = self.find_collection(name)
        if collection is not None:
            old_files = collection.get_variants(short_name)
            collection.generate(short_name, count, size)
            self.write_note(name, "")
            if action == "replace":
                with self.lock:
                    chosen = collection.get_choices().get(short_name)
                    for number, path in old_files.items():
                        if number != chosen:
                            path.unlink(missing_ok=True)
            return
        old_variants = kit.get_variants(name)
        last_number = max((int(path.stem) for path in old_variants), default=0)
        image = self.images[name]
        if image["kind"] in kit.PASS_KINDS:
            # The original place is always compared with the other version
            count = len(image["alternatives"])
            last_number += -last_number % count
        kit.generate_images(
            comfy=self.comfy, images={name: self.images[name]},
            number_variants=last_number + count, batch_size=self.batch_size,
            first_number=last_number + 1)
        # The remark was about the previous variants
        self.write_note(name, "")
        if image["kind"] in kit.PASS_KINDS and (
                action == "replace" or name not in kit.get_choices()):
            # The harmonized version is used by default, and the user only changes the exceptions
            kit.choose_variant(name, last_number + count)
        if action == "replace":
            with self.lock:
                chosen = kit.get_choices().get(name)
                for path in old_variants:
                    if int(path.stem) != chosen:
                        path.unlink(missing_ok=True)
                        kit.get_cutout_path(path).unlink(missing_ok=True)

    def install(self) -> None:
        """
        Put the chosen images and musics in the game, and update the list of its files.
        """
        choices = kit.get_choices()
        images = {
            name: image for name, image in kit.load_images_dict().items()
            if name in choices or image["kind"] == "compose" or (
                image["kind"] == "neutral" and
                kit.get_character_name(image["references"][0]) in choices)}
        problems: list[str] = []
        installed = kit.install_images(
            images=images, problems=problems, report=lambda done, total: self.current is not None
            and self.current.update(progress=f"{done}/{total}"))
        text = f"{len(installed)} images"
        if "musics" in self.collections:
            text += f" et {self.collections['musics'].install()} musiques"
        for script in INSTALL_SCRIPTS:
            result = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True, check=False)
            if result.returncode == 0:
                continue
            raise SystemExit(
                f"{text} installées, mais la liste des fichiers du jeu n'a pas été mise à jour : {result.stderr.strip()[-300:]}")
        if problems != []:
            raise SystemExit(
                f"{text} installées dans le jeu, sauf celles-ci, à générer de nouveau :\n"
                + "\n".join(problems))
        self.add_message(f"Installation terminée : {text} dans le jeu. Vous pouvez les envoyer.")

    def work(self) -> None:
        """
        Execute the jobs, until the program is closed.
        """
        while True:
            with self.lock:
                while self.jobs == []:
                    self.lock.wait()
                self.current = self.jobs.pop(0)
            self.execute(self.current)
            self.current = None

    def execute(self, job: dict) -> None:
        try:
            if job["action"] == "install":
                self.install()
            else:
                self.generate(**job)
        # The kit stops with this exception when something is wrong
        except (Exception, SystemExit) as error:  # pylint: disable=broad-exception-caught
            # The next ones would fail too
            is_closed = "does not answer" in str(error)
            if is_closed:
                self.cancel()
            self.add_message(
                f"ComfyUI ne répond pas sur {self.comfy.server}. Est-il ouvert ?" if is_closed
                else f"{job['name']} : {error}".removeprefix(" : "), is_error=True)

    ### State ###

    def get_description(self) -> dict:
        """
        Get what never changes: the images, their group and their prompt.
        """
        names = kit.load_json(NAMES_PATH)
        return {
            "groups": {key: names.get(key, {}).get("name", key) for key in self.characters},
            "images": {
                name: {
                    "group": get_group(name, self.characters), "kind": image["kind"],
                    "prompts": [
                        alternative["prompt"] for alternative in image.get("alternatives", [image])],
                    "needs": self.get_needs(image), "is_zoom": image["kind"] == "zoom",
                    "is_optional": image.get("is_optional", False)}
                for name, image in self.images.items()} | {
                    f"{group}/{name}": {
                        "group": group, "kind": collection.kind, "is_zoom": False,
                        "is_optional": False, **collection.describe(name)}
                    for group, collection in self.collections.items()
                    for name in collection.get_names()}}

    def get_needs(self, image: dict) -> list[str]:
        """
        Get the images which must be chosen before the generation of another one.
        """
        names = []
        for reference in image.get("references", []):
            retouch = f"retouches/{reference}"
            if "/" in reference:
                names.append(reference)
            elif image["kind"] != "retouch" and retouch in self.images:
                names.append(retouch)
            else:
                names.append(f"references/{reference}")
        return names

    def get_state(self) -> dict:
        choices = kit.get_choices()
        return {
            "images": [
                get_state_of_image(name, image, choices) for name, image in self.images.items()] + [
                    state for group, collection in self.collections.items()
                    for state in get_states_of_collection(group, collection)],
            "notes": self.get_notes(), "zooms": kit.get_zooms(), "jobs": self.jobs, "current": self.current,
            "messages": self.messages}

    def get_image(self, name: str, number: str, version: str, size: int) -> bytes:
        self.check_name(name)
        for path in kit.get_variants(name):
            if path.stem == number:
                cutout = kit.get_cutout_path(path)
                if name.startswith("passes/"):
                    path = kit.finish_pass(path)
                return create_thumbnail(cutout if cutout.exists() else path, version, size)
        raise SystemExit(f"Unknown variant: {number}")

    def get_media(self, name: str, number: str, version: str) -> tuple[bytes, str]:
        """
        Get the content of a music or of a video, and its type.
        """
        collection, short_name = self.find_collection(name)
        path = None
        if collection is not None and number == "current":
            current_path = collection.get_current(short_name)
            if current_path is not None:
                return current_path.read_bytes(), {
                    ".mp3": "audio/mpeg"}.get(current_path.suffix, collection.content_type)
        elif collection is not None and number.isdigit():
            path = collection.get_variants(short_name).get(int(number))
        if path is None:
            raise SystemExit(f"Unknown variant: {name} {number}")
        return collection.read(short_name, path, version), collection.content_type


class Handler(BaseHTTPRequestHandler):
    """
    Answers to the requests of the page.
    """

    studio: Studio

    def is_allowed(self) -> bool:
        """
        Refuse the requests made by other websites opened in the browser.
        """
        address = f":{self.server.server_address[1]}"
        hosts = (HOST + address, "localhost" + address)
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (
            origin is None or origin.removeprefix("http://") in hosts)

    def answer(self, content: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header(
            "Cache-Control", "max-age=86400" if content_type == "image/webp" else "no-store")
        self.end_headers()
        self.wfile.write(content)

    def answer_part(self, content: bytes, content_type: str) -> None:
        """
        Answer with the part of a file asked by the browser, to move in a music or in a video.
        """
        size = len(content)
        found = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end = 0, size - 1
        if found is not None and found.group(1) != "":
            start = int(found.group(1))
            end = min(int(found.group(2) or end), end)
        elif found is not None and found.group(2) != "":
            start = max(size - int(found.group(2)), 0)
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200 if found is None else 206)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        if found is not None:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "max-age=86400")
        self.end_headers()
        try:
            self.wfile.write(content[start:end + 1])
        # The browser stops the download when the music is not displayed anymore
        except ConnectionError:
            self.close_connection = True

    def answer_json(self, content: dict, status: int = 200) -> None:
        self.answer(json.dumps(content).encode(), "application/json", status)

    def do_GET(self) -> None:  # pylint: disable=invalid-name
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        if not self.is_allowed():
            self.answer_json({"error": "Forbidden"}, 403)
        elif url.path == "/":
            self.answer(PAGE_PATH.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/description":
            self.answer_json(self.studio.get_description())
        elif url.path == "/state":
            self.answer_json(self.studio.get_state())
        elif url.path == "/image":
            try:
                self.answer(self.studio.get_image(
                    query.get("name", ""), query.get("number", ""), query.get("version", ""),
                    0 if "full" in query else THUMBNAIL_SIZE), "image/webp")
            except (SystemExit, OSError) as error:
                self.answer_json({"error": str(error)}, 404)
        elif url.path == "/export":
            try:
                content = create_archive(self.studio.images)
                # The same file in the folder of the kit, in case the download is refused
                kit.save_bytes(kit.OUTPUT_FOLDER / "export" / "images_choisies.zip", content)
                self.answer(content, "application/zip")
            except (SystemExit, OSError) as error:
                self.answer_json({"error": str(error)}, 404)
        elif url.path == "/media":
            try:
                content, content_type = self.studio.get_media(
                    query.get("name", ""), query.get("number", ""), query.get("version", ""))
            except (SystemExit, OSError) as error:
                self.answer_json({"error": str(error)}, 404)
                return
            self.answer_part(content, content_type)
        else:
            self.answer_json({"error": "Unknown address"}, 404)

    def do_POST(self) -> None:  # pylint: disable=invalid-name
        length = int(self.headers.get("Content-Length", 0))
        if not self.is_allowed() or length > MAX_BODY_SIZE or \
                self.headers.get("Content-Type") != "application/json":
            self.answer_json({"error": "Forbidden"}, 403)
            return
        actions = {
            "/choose": self.studio.choose, "/note": self.studio.write_note,
            "/zoom": self.studio.center_zoom,
            "/jobs": self.studio.add_jobs, "/cancel": self.studio.cancel}
        try:
            actions[self.path](**json.loads(self.rfile.read(length)))
            self.answer_json(self.studio.get_state())
        except (SystemExit, KeyError, TypeError, ValueError) as error:
            self.answer_json({"error": str(error)}, 400)

    def log_message(self, *args) -> None:  # pylint: disable=arguments-differ
        # Only the progress of the generations is displayed in the terminal
        pass

#################
### Execution ###
#################


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n", maxsplit=1)[0])
    parser.add_argument("--server", default=kit.DEFAULT_SERVER, help="address of ComfyUI")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="port of the page")
    parser.add_argument(
        "--batch", type=int, default=4, help="variants generated at the same time")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    arguments = parser.parse_args()

    Handler.studio = Studio(server=arguments.server, batch_size=arguments.batch)
    threading.Thread(target=Handler.studio.work, daemon=True).start()
    server = ThreadingHTTPServer((HOST, arguments.port), Handler)
    address = f"http://{HOST}:{arguments.port}"
    print(f"Page opened on {address}. Press Ctrl+C to close it.", flush=True)
    if not arguments.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Closed.")


if __name__ == "__main__":
    main()
