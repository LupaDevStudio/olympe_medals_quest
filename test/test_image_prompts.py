"""
Check that the image generation kit covers all the images of the game.
"""

###############
### Imports ###
###############

### Python imports ###

import tempfile
import unittest
from pathlib import Path
from unittest import mock

### Dependencies ###

from PIL import (
    Image,
    ImageDraw
)

### Local imports ###

from design.image_generation import generate_images as kit

#################
### Functions ###
#################


def create_variant(folder: Path, name: str, kind: str) -> None:
    """
    Create a false generated image, a white disc on a black background.
    """
    size = kit.GENERATION_SIZE[kind]
    path = folder / "variants" / name / "1.png"
    path.parent.mkdir(parents=True)
    image = Image.new("L", size, 0)
    ImageDraw.Draw(image).ellipse((200, 200, 600, 600), fill=255)
    image.convert("RGB").save(path)
    if kind in kit.TRANSPARENT_KINDS:
        cutout = image.convert("RGBA")
        cutout.putalpha(image)
        cutout.save(kit.get_cutout_path(path))

###############
### Classes ###
###############


class TestImagePrompts(unittest.TestCase):

    def test_all_images_have_a_prompt(self):
        list_files = {
            path.relative_to(kit.IMAGES_FOLDER).as_posix()
            for path in kit.IMAGES_FOLDER.rglob("*") if path.is_file()}
        list_kept = set(kit.load_json(kit.FOLDER / "prompts.json")["kept_images"])
        list_generated = {
            name for name in kit.load_images_dict() if not name.startswith("references/")}
        self.assertEqual(list_files, list_generated | list_kept)

    def test_prompts_are_complete(self):
        for name, image in kit.load_images_dict().items():
            self.assertNotIn("{", image["prompt"], name)
            for path in image.get("files", []):
                self.assertTrue(path.exists(), path)

    def test_workflows(self):
        image = {"kind": "expression", "prompt": "Smile"}
        for quality in kit.QUALITY_SETTINGS:
            for list_files in (["a.png"], ["a.png", "b.png"]):
                workflow = kit.prepare_edit_workflow(image, 1, list_files, quality, "text")
                for node in workflow.values():
                    for value in node["inputs"].values():
                        if isinstance(value, list):
                            self.assertIn(value[0], workflow)

    def test_installation(self):
        images = {
            name: image for name, image in kit.load_images_dict().items()
            if name in (
                "adaptative_logo_back.png", "adaptative_logo_front.png", "logo.png",
                "characters/olympe/happy.png", "characters/full_olympe.png", "opening.jpg",
                "characters/frame_olympe.jpg", "backgrounds/stadium.jpg", "icons/hurt.png",
                "backgrounds/speed_room.jpg", "medals/gold.png", "flags/noxia.jpg")}
        with tempfile.TemporaryDirectory() as temporary_folder:
            output, game = Path(temporary_folder) / "output", Path(temporary_folder) / "game"
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                for name, image in images.items():
                    if image["kind"] != "compose":
                        create_variant(folder=output, name=name, kind=image["kind"])
                self.assertEqual(set(kit.install_images(images, folder=game)), set(images))
            for name, image in images.items():
                with Image.open(game / name) as result:
                    if image["kind"] != "compose":
                        self.assertEqual(result.size, kit.GAME_SIZE[image["kind"]], name)
                    if name.endswith(".png") and image["kind"] not in ("square", "compose"):
                        self.assertEqual(result.getpixel((0, 0))[3], 0, name)


if __name__ == "__main__":
    unittest.main()
