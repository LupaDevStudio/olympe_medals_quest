"""
Check the page used to choose the generated images.

Launch it from the root folder with `python -m unittest design/image_generation/test_app.py`.
"""

###############
### Imports ###
###############

### Python imports ###

import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

### Dependencies ###

import numpy as np
import soundfile
from PIL import Image

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
import generate_images as kit
import media

#################
### Constants ###
#################

NAME = "characters/phil/happy.png"

###############
### Classes ###
###############


class FakeComfyUI():
    """
    Answer with plain images, and remember the seeds.
    """

    def __init__(self) -> None:
        self.seeds: list[int] = []

    def upload(self, path: Path) -> str:
        return path.name

    def run(self, workflow: dict) -> list[Image.Image]:
        seeds = [
            node["inputs"][key] for node in workflow.values()
            for key in ("seed", "noise_seed") if key in node["inputs"]]
        self.seeds += seeds
        # The seed is only used by the generation, not by the removal of the background
        number = 4 if seeds != [] else 1
        return [Image.new("RGBA", (64, 64), "#336699") for _ in range(number)]


class TestApp(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for module, name in (
                (kit, "images"), (media.generate_musics, "musics"), (media.generate_videos, "videos")):
            patch = mock.patch.object(module, "OUTPUT_FOLDER", Path(folder.name) / name)
            patch.start()
            self.addCleanup(patch.stop)
        self.output = kit.OUTPUT_FOLDER
        self.studio = app.Studio(server="http://127.0.0.1:1")
        self.create_variants("references/phil", 1)
        self.create_variants(NAME, 3)

    def create_variants(self, name: str, number: int) -> None:
        folder = self.output / "variants" / name
        folder.mkdir(parents=True, exist_ok=True)
        for index in range(1, number + 1):
            Image.new("RGB", (64, 64), "white").save(folder / f"{index}.png")

    def get_numbers(self) -> list[int]:
        return [int(path.stem) for path in kit.get_variants(NAME)]

    def test_choice(self):
        self.studio.write_note(NAME, "Too happy")
        self.studio.choose(NAME, 2)
        self.assertEqual(kit.get_choices(), {NAME: 2})
        # The remark was about the other variants
        self.assertEqual(self.studio.get_notes(), {})
        self.assertRaises(SystemExit, self.studio.choose, NAME, 9)
        self.assertRaises(SystemExit, self.studio.choose, "../secret", 1)
        self.studio.choose(NAME, None)
        self.assertEqual(kit.get_choices(), {})

    def test_new_variants_have_new_numbers(self):
        self.studio.comfy = FakeComfyUI()
        self.studio.execute({"name": NAME, "action": "add", "count": 4})
        self.assertEqual(self.studio.messages, [])
        self.assertEqual(self.get_numbers(), [1, 2, 3, 4, 5, 6, 7])
        self.studio.choose(NAME, 2)
        self.studio.write_note(NAME, "Too happy")
        self.studio.execute({"name": NAME, "action": "replace", "count": 4})
        self.assertEqual(self.studio.get_notes(), {})
        # The chosen variant is kept
        self.assertEqual(self.get_numbers(), [2, 8, 9, 10, 11])
        self.assertEqual(len(set(self.studio.comfy.seeds)), 2)

    def test_portrait_made_from_the_chosen_expression(self):
        name = "characters/frame_phil.jpg"
        self.create_variants(name, 2)
        self.studio.comfy = FakeComfyUI()
        self.studio.choose(NAME, 2)
        with mock.patch.object(
                self.studio.comfy, "upload", side_effect=lambda path: path.name) as upload:
            self.studio.execute({"name": name, "action": "replace", "count": 4})
        self.assertEqual(self.studio.messages, [])
        upload.assert_called_once_with(self.output / "variants" / NAME / "2.png")
        self.assertEqual([path.stem for path in kit.get_variants(name)], ["3", "4", "5", "6"])

    def test_nothing_is_removed_after_an_error(self):
        self.studio.add_jobs([NAME, "references/phil"], "replace")
        # The references are generated before the images which need them
        self.assertEqual([job["name"] for job in self.studio.jobs], ["references/phil", NAME])
        self.studio.execute({"name": NAME, "action": "replace", "count": 4})
        self.assertTrue(self.studio.messages[-1]["is_error"])
        self.assertEqual(self.get_numbers(), [1, 2, 3])
        self.assertEqual(self.studio.jobs, [])

    def test_state_during_the_choices(self):
        # The page asks for the state at any time, even while the choices are being saved
        is_finished = threading.Event()

        def choose() -> None:
            for index in range(300):
                self.studio.choose(NAME, index % 3 + 1)
            is_finished.set()

        thread = threading.Thread(target=choose)
        thread.start()
        while not is_finished.is_set():
            self.assertLessEqual(len(kit.get_choices()), 1)
            self.studio.get_state()
        thread.join()
        self.assertEqual(list(self.output.glob("*.tmp")), [])

    def test_groups(self):
        groups = {
            name: image["group"] for name, image in self.studio.get_description()["images"].items()}
        self.assertEqual(groups["characters/frame_phil.jpg"], "phil")
        self.assertEqual(groups["retouches/icarus"], "icarus")
        self.assertEqual(groups[NAME], "phil")
        self.assertEqual(groups["backgrounds/arena_pool.jpg"], "arenas")
        self.assertEqual(groups["backgrounds/office.jpg"], "backgrounds")

    def test_removed_correction(self):
        # The old files of a correction which does not exist anymore are not used
        self.create_variants("retouches/phil", 1)
        self.create_variants("retouches/icarus", 1)
        self.assertEqual(kit.get_character_name("phil"), "references/phil")
        self.assertEqual(kit.get_character_name("icarus"), "retouches/icarus")

    def test_needs(self):
        images = self.studio.get_description()["images"]
        self.assertEqual(images["references/phil"]["needs"], [])
        self.assertEqual(images["retouches/icarus"]["needs"], ["references/icarus"])
        self.assertEqual(images["characters/icarus/sad.png"]["needs"], ["retouches/icarus"])
        self.assertEqual(images[NAME]["needs"], ["references/phil"])
        self.assertEqual(images["characters/frame_phil.jpg"]["needs"], [NAME])
        self.assertEqual(
            images["characters/ariane/embarrassed_clay.png"]["needs"],
            ["characters/ariane/embarrassed.png", "characters/ariane/happy_clay.png"])

    def test_musics(self):
        name = "musics/emotion"
        content = io.BytesIO()
        noise = np.random.default_rng(0).uniform(-0.3, 0.3, (3 * 44100, 2))
        soundfile.write(content, noise, 44100, format="FLAC")
        collection = self.studio.collections["musics"]
        seeds: list[int] = []

        def run(workflow: dict) -> bytes:
            seeds.append(workflow[kit.get_node_id(workflow, "Sampler")]["inputs"]["seed"])
            return content.getvalue()

        collection.comfy = mock.Mock(run=run)
        self.studio.execute({"name": name, "action": "add", "count": 2, "size": "fast"})
        self.studio.choose(name, 2)
        self.studio.write_note(name, "Too fast")
        self.studio.execute({"name": name, "action": "replace", "count": 2, "size": "fast"})
        self.assertEqual(self.studio.messages, [])
        self.assertEqual(self.studio.get_notes(), {})
        state = next(image for image in self.studio.get_state()["images"] if image["name"] == name)
        self.assertEqual([variant["number"] for variant in state["variants"]], [2, 3, 4])
        self.assertEqual(state["choice"], 2)
        self.assertEqual(len(set(seeds)), 4)

        # The music played in the page is the one of the game
        music, content_type = self.studio.get_media(name, "2", "1")
        self.assertEqual((music[:4], content_type), (b"OggS", "audio/ogg"))
        folder = self.output.parent / "game"
        folder.mkdir()
        (folder / "emotion.mp3").write_bytes(b"previous")
        credits_path = self.output.parent / "credits.json"
        kit.save_json(credits_path, {"musics": {"emotion": {"author": "Somebody"}, "game": {}}})
        with mock.patch.object(
                media.generate_musics.install_musics, "__defaults__", (folder,)), \
                mock.patch.object(media.generate_musics, "CREDITS_PATH", credits_path):
            self.assertEqual(collection.install(), 1)
        # The previous music is replaced, with its author in the credits
        self.assertEqual([path.name for path in folder.iterdir()], ["emotion.ogg"])
        backup = media.generate_musics.OUTPUT_FOLDER / "backup" / "emotion.mp3"
        self.assertEqual(backup.read_bytes(), b"previous")
        self.assertNotEqual(kit.load_json(credits_path)["musics"]["emotion"]["author"], "Somebody")
        self.assertRaises(SystemExit, self.studio.choose, name, 1)
        self.assertRaises(SystemExit, self.studio.choose, "musics/../secret", 1)
        self.studio.choose(name, None)
        self.assertEqual(collection.get_choices(), {})

    def test_soft_high_frequencies(self):
        sys.path.append(str(kit.FOLDER.parent / "sounds"))
        import audio_tools  # pylint: disable=import-outside-toplevel
        rate = 44100
        time = np.arange(3 * rate) / rate

        def mix(level: float) -> np.ndarray:
            low, high = (np.sin(2 * np.pi * frequency * time) for frequency in (500, 5657))
            return np.stack([0.2 * (low + 10**(level / 20) * high)] * 2, axis=1)

        # A music which is already soft does not change
        for level, expected in ((-30, -30), (-10, -15), (0, -9)):
            result = audio_tools.soften_treble(mix(level), rate)
            spectrum = np.abs(np.fft.rfft(result[:, 0]))
            self.assertAlmostEqual(
                20 * np.log10(spectrum[3 * 5657] / spectrum[1500]), expected, delta=0.3)

    def test_styles_of_the_musics(self):
        sounds, prompts = media.generate_musics, []
        collection = self.studio.collections["musics"]
        styles = sounds.select_musics(["intrigue"])["intrigue"]["alternatives"]
        self.assertEqual(len(collection.describe("intrigue")["prompts"]), 8)

        def run(workflow: dict) -> bytes:
            prompts.append(workflow["2"]["inputs"]["caption"])
            return b"music"

        # A variant made before the styles does not have any
        kit.save_bytes(sounds.get_variant_path(name="intrigue", number=3), b"music")
        with mock.patch.object(collection, "comfy", mock.Mock(run=run)):
            collection.generate("intrigue", 8, "")
        # Each style is used once, whatever the first number
        self.assertEqual(sorted(prompts), sorted(style["prompt"] for style in styles))
        labels = [collection.get_label(path) for path in collection.get_variants("intrigue").values()]
        self.assertEqual(labels[0], "")
        self.assertEqual(sorted(labels[1:]), sorted(style["label"] for style in styles))

    def test_hiss(self):
        sys.path.append(str(kit.FOLDER.parent / "sounds"))
        import audio_tools  # pylint: disable=import-outside-toplevel
        rate = 44100
        time = np.arange(6 * rate) / rate
        generator = np.random.default_rng(0)
        hiss = 0.01 * generator.normal(size=(len(time), 2))
        notes = sum(0.1 * np.sin(2 * np.pi * frequency * time) for frequency in (440, 5000))
        # A percussion every half second
        hits = 0.3 * np.exp(-(time % 0.5) / 0.01) * generator.normal(size=len(time))

        def get_level(signal: np.ndarray, band: tuple[int, int]) -> float:
            """Level of the first channel in the middle of the signal, in decibels."""
            part = signal[2 * rate:4 * rate, 0]
            frequencies = np.fft.rfftfreq(len(part), 1 / rate)
            powers = np.abs(np.fft.rfft(part))**2
            return 10 * np.log10(powers[(frequencies > band[0]) & (frequencies < band[1])].sum())

        music = np.stack([notes] * 2, axis=1)
        result = audio_tools.remove_hiss(music + hiss, rate)
        self.assertEqual(result.shape, music.shape)
        self.assertLess(
            get_level(result, (7000, 20000)), get_level(hiss, (7000, 20000)) - 12)
        for frequency in (440, 5000):
            band = (frequency - 5, frequency + 5)
            self.assertAlmostEqual(get_level(result, band), get_level(music, band), delta=0.3)
        percussions = np.stack([hits] * 2, axis=1)
        self.assertAlmostEqual(
            get_level(audio_tools.remove_hiss(percussions + hiss, rate), (7000, 20000)),
            get_level(percussions, (7000, 20000)), delta=1)

    def test_musics_of_the_levels(self):
        sounds = media.generate_musics
        folder, credits_path = self.output.parent / "game", self.output.parent / "credits.json"
        folder.mkdir()
        (folder / "game.mp3").write_bytes(b"previous")
        kit.save_json(credits_path, {"musics": {"game": {"author": "Somebody"}}})
        noise = np.random.default_rng(0).uniform(-0.3, 0.3, (44100, 2))
        musics = {name: music for name, music in sounds.select_musics(["game_[1-5]"]).items()}
        self.assertEqual(len(musics), 5)
        with mock.patch.object(sounds, "CREDITS_PATH", credits_path):
            for index, name in enumerate(musics):
                # The previous music is kept as long as one level needs it
                self.assertTrue((folder / "game.mp3").exists())
                path = sounds.get_variant_path(name=name, number=1)
                path.parent.mkdir(parents=True)
                soundfile.write(path, noise, 44100)
                sounds.install_musics({name: musics[name]}, folder)
                self.assertEqual(len(kit.load_json(credits_path)["musics"]), min(index + 2, 5))
        self.assertFalse((folder / "game.mp3").exists())
        self.assertTrue((sounds.OUTPUT_FOLDER / "backup" / "game.mp3").exists())

    def test_current_musics(self):
        states = {image["name"]: image for image in self.studio.get_state()["images"]}
        for path in media.generate_musics.MUSICS_FOLDER.iterdir():
            # The main music is replaced by one music for each level of the sports complex
            name = "musics/game_3" if path.stem == "game" else f"musics/{path.stem}"
            self.assertTrue(states[name]["has_current"], name)
            self.assertEqual(self.studio.get_media(name, "current", "")[0], path.read_bytes())

    def test_videos(self):
        name = "videos/office"
        self.assertEqual(
            self.studio.get_description()["images"][name]["needs"], ["backgrounds/office.jpg"])
        self.create_variants("backgrounds/office.jpg", 1)
        collection = self.studio.collections["videos"]
        collection.comfy = mock.Mock(upload=lambda path: path.name, run=lambda workflow: b"video")
        self.studio.add_jobs([name], "add", 2)
        self.studio.execute(self.studio.jobs.pop())
        self.studio.add_jobs([name], "add", 1, "sharp")
        self.studio.execute(self.studio.jobs.pop())
        self.assertEqual(self.studio.messages, [])
        state = next(image for image in self.studio.get_state()["images"] if image["name"] == name)
        self.assertEqual(
            [(variant["number"], variant["model"]) for variant in state["variants"]],
            [(1, "rapide"), (2, "rapide"), (3, "nette")])
        self.studio.choose(name, 3)
        self.studio.execute({"name": name, "action": "replace", "count": 1, "size": "fast"})
        self.assertEqual(list(collection.get_variants("office")), [3, 4])
        self.assertEqual(self.studio.get_media(name, "4", "1"), (b"video", "video/mp4"))

    def test_installation_with_a_damaged_image(self):
        names = ["backgrounds/office.jpg", "backgrounds/medals.jpg"]
        for name in names:
            self.create_variants(name, 1)
            self.studio.choose(name, 1)
        (self.output / "variants" / names[0] / "1.png").write_bytes(b"damaged")
        folder = self.output.parent / "game"
        install_images = kit.install_images
        self.studio.current = {"name": "", "action": "install"}
        with mock.patch.object(app.subprocess, "run", return_value=mock.Mock(returncode=0)), \
                mock.patch.object(
                    kit, "install_images",
                    side_effect=lambda **arguments: install_images(folder=folder, **arguments)):
            self.studio.execute(self.studio.current)
        # The other images are installed, and the user knows which one is damaged
        self.assertTrue((folder / names[1]).exists())
        self.assertIn(names[0], self.studio.messages[-1]["text"])
        self.assertTrue(self.studio.messages[-1]["is_error"])
        self.assertIn("/", self.studio.current["progress"])

    def test_harmonization(self):
        name = "passes/ferry.jpg"
        self.create_variants("backgrounds/ferry.jpg", 1)
        self.studio.comfy = FakeComfyUI()
        self.studio.execute({"name": name, "action": "add", "count": 4})
        self.assertEqual(self.studio.messages, [])
        # The harmonized version is chosen by default, but the choice of the user is kept
        self.assertEqual(kit.get_choices(), {name: 2})
        self.studio.choose(name, 1)
        self.studio.execute({"name": name, "action": "add", "count": 4})
        self.assertEqual(kit.get_choices(), {name: 1})
        self.studio.execute({"name": name, "action": "replace", "count": 4})
        self.assertEqual(kit.get_choices(), {name: 6})
        self.assertEqual([path.stem for path in kit.get_variants(name)], ["5", "6"])

    def test_same_seed_for_the_canteens(self):
        self.studio.comfy = FakeComfyUI()
        for name in ("canteen", "canteen_dark"):
            self.create_variants(f"backgrounds/{name}.jpg", 1)
            self.studio.execute({"name": f"passes/{name}.jpg", "action": "add", "count": 4})
        self.assertEqual(self.studio.messages, [])
        seeds = self.studio.comfy.seeds
        self.assertEqual((len(seeds), len(set(seeds))), (2, 1))
        self.studio.execute({"name": "passes/canteen.jpg", "action": "add", "count": 4})
        self.assertEqual(len(set(self.studio.comfy.seeds)), 2)
        self.assertEqual(
            [kit.get_model_name(path) for path in kit.get_variants("passes/canteen_dark.jpg")],
            ["originale", "couleurs", "Z-Image, homogénéisée"])
        self.assertEqual(kit.get_choices()["passes/canteen_dark.jpg"], 3)

    def test_export(self):
        images = self.studio.images
        self.assertRaises(SystemExit, app.create_archive, images)
        names = ["backgrounds/office.jpg", "backgrounds/arena_pool.jpg", "title/illustration.jpg"]
        for name in names:
            self.create_variants(name, 2)
            self.studio.choose(name, 2)
        self.create_variants("backgrounds/ferry.jpg", 1)
        self.studio.choose(NAME, 1)
        archive = zipfile.ZipFile(io.BytesIO(app.create_archive(images)))
        # Neither the images without any choice nor the expressions are exported
        self.assertEqual(sorted(archive.namelist()), [
            "arenes/arena_pool.jpg", "decors/office.jpg", "descriptions.json",
            "planches/arenes_1.jpg", "planches/decors_1.jpg", "planches/titre_1.jpg",
            "titre/illustration.jpg"])
        self.assertEqual(
            json.loads(archive.read("descriptions.json"))["backgrounds/office.jpg"]["variant"], 2)

    def test_server(self):
        server = ThreadingHTTPServer((app.HOST, 0), app.Handler)
        app.Handler.studio = self.studio
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        address = f"http://{app.HOST}:{server.server_address[1]}"

        def send(path: str, content: dict | None = None, **headers: str) -> bytes:
            request = urllib.request.Request(
                address + path, data=None if content is None else json.dumps(content).encode(),
                headers={"Content-Type": "application/json", **headers})
            with urllib.request.urlopen(request) as response:
                return response.read()

        self.assertIn(b"<html", send("/"))
        self.assertEqual(
            send(f"/image?name={NAME}&number=1&version=1")[8:12], b"WEBP")
        state = json.loads(send("/choose", {"name": NAME, "number": 3}))
        choice = next(image for image in state["images"] if image["name"] == NAME)["choice"]
        self.assertEqual(choice, 3)
        # The browser asks for a part of a video to move in it
        video = media.generate_videos.OUTPUT_FOLDER / "office" / "1_480.mp4"
        kit.save_bytes(video, b"0123456789")
        url = "/media?name=videos/office&number=1&version=1"
        self.assertEqual(send(url), b"0123456789")
        for part, expected in (
                ("bytes=2-4", b"234"), ("bytes=7-", b"789"), ("bytes=-3", b"789"),
                ("bytes=8-99", b"89")):
            self.assertEqual(send(url, Range=part), expected)
        for wrong_url, part in ((url, "bytes=20-"), (url.replace("office", "secret"), "")):
            with self.assertRaises(urllib.error.HTTPError) as context:
                send(wrong_url, Range=part)
            self.assertEqual(context.exception.code, 416 if part != "" else 404)
        # Another website cannot use it
        for headers in ({"Origin": "https://example.com"}, {"Host": "example.com"}):
            with self.assertRaises(urllib.error.HTTPError) as context:
                send("/choose", {"name": NAME, "number": 1}, **headers)
            self.assertEqual(context.exception.code, 403)
        self.assertEqual(kit.get_choices(), {NAME: 3})


if __name__ == "__main__":
    unittest.main()
