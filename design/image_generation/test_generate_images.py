"""
Check that the image generation kit covers all the images of the game.

Launch it from the root folder with `python -m unittest design/image_generation/test_generate_images.py`.
"""

###############
### Imports ###
###############

### Python imports ###

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

### Dependencies ###

from PIL import (
    Image,
    ImageChops,
    ImageDraw,
    ImageOps
)

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cutouts
import generate_images as kit
import harmonize

#################
### Constants ###
#################

RESOURCES_FOLDER = kit.PROJECT_FOLDER / "resources"
DIALOGS = kit.load_json(RESOURCES_FOLDER / "languages" / "dialogs_french.json")
SPORTS = kit.load_json(RESOURCES_FOLDER / "sports.json")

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
        # The thumbnails are created from the backgrounds
        list_files = {
            path.relative_to(kit.IMAGES_FOLDER).as_posix()
            for path in kit.IMAGES_FOLDER.rglob("*")
            if path.is_file() and path.parent.name != "thumbnails"}
        list_kept = set(kit.load_json(kit.FOLDER / "prompts.json")["kept_images"])
        list_generated = {
            name for name in kit.load_images_dict()
            if not name.startswith(("references/", "retouches/"))}
        self.assertLessEqual(list_files, list_generated | list_kept)

    def test_expressions_of_the_dialogs_have_a_prompt(self):
        images = kit.load_images_dict()
        for frames in DIALOGS.values():
            for frame in frames:
                if "character" in frame:
                    character_id = {"phil_coach": "phil", "journalist": "ariane"}.get(
                        frame["character"], frame["character"])
                    expression = frame.get("expression", "neutral")
                    self.assertIn(f"characters/{character_id}/{expression}.png", images)

    def test_closed_eyes_are_in_the_pose(self):
        # The strength only applies to the face, and would leave the eyes half open
        for character_id, character in kit.load_json(
                kit.FOLDER / "prompts.json")["characters"].items():
            for name, details in character["expressions"].items():
                for alternative in details if isinstance(details, list) else [details]:
                    for text in ("closed eyes", "eyes closed", "gently closed"):
                        self.assertNotIn(text, alternative.get("face", ""), (character_id, name))

    def test_models_are_generated_before(self):
        images = kit.load_images_dict()
        names = list(images)
        for name, image in images.items():
            for model in image.get("references", []):
                if "/" in model:
                    self.assertLess(names.index(model), names.index(name), name)

    def test_backgrounds_have_a_prompt(self):
        images = kit.load_images_dict()
        backgrounds = {
            frame["background"] for frames in DIALOGS.values() for frame in frames}
        for name in backgrounds - {"sports_complex"}:
            self.assertTrue(
                f"backgrounds/{name}.jpg" in images or f"backgrounds/{name}.png" in images,
                name)

    def test_sports_have_an_arena(self):
        images = kit.load_images_dict()
        for sport_id, sport in SPORTS.items():
            self.assertEqual(
                images[f"backgrounds/arena_{sport['arena']}.jpg"]["kind"], "arena", sport_id)
        # All the arenas are used
        self.assertEqual(
            {f"backgrounds/arena_{sport['arena']}.jpg" for sport in SPORTS.values()},
            {name for name, image in images.items() if image["kind"] == "arena"})

    def test_modified_background(self):
        images = kit.load_images_dict()
        image = images["backgrounds/canteen_dark.jpg"]
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                self.assertRaises(SystemExit, kit.get_reference_paths, image)
                create_variant(folder=output, name="backgrounds/canteen.jpg", kind="background")
                self.assertIn("canteen.jpg", kit.get_reference_paths(image)[0].parts)
                create_variant(
                    folder=output, name="backgrounds/canteen_dark.jpg", kind="background_edit")
                game = output / "game"
                kit.install_images({"backgrounds/canteen_dark.jpg": image}, folder=game)
                with Image.open(game / "backgrounds" / "canteen_dark.jpg") as result:
                    self.assertEqual(result.size, (1080, 1920))

    def test_prompts_are_complete(self):
        for name, image in kit.load_images_dict().items():
            self.assertNotIn("{", image["prompt"], name)

    def test_workflows(self):
        image = {"kind": "expression", "prompt": "Smile"}
        for list_files in (["a.png"], ["a.png", "b.png"]):
            workflow = kit.prepare_edit_workflow(image, 1, list_files, batch_size=2)
            for node in workflow.values():
                for value in node["inputs"].values():
                    if isinstance(value, list):
                        self.assertIn(value[0], workflow)

    def test_zoom(self):
        name, place_name = "backgrounds/olympe_phone.jpg", "backgrounds/office.jpg"
        size = kit.GENERATION_SIZE["background"]
        place = Image.new("RGB", size, "#3A5A80")
        draw = ImageDraw.Draw(place)
        # A telephone on the right, and a navy armchair which is bigger
        draw.rectangle((540, 880, 660, 960), fill="#101014")
        draw.rectangle((200, 750, 450, 900), fill="#20284A")
        list_zooms: list[Image.Image] = []

        class Upscaler():
            """Only give back the image, twice bigger."""

            def upload(self, path: Path) -> str:
                with Image.open(path) as image:
                    list_zooms.append(image.convert("RGB"))
                return path.name

            def run(self, workflow: dict) -> list[Image.Image]:
                return [ImageOps.scale(list_zooms[-1], 2)]

        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                create_variant(folder=output, name=place_name, kind="background")
                place.save(output / "variants" / place_name / "1.png")
                images = {name: kit.load_images_dict()[name]}
                kit.generate_images(Upscaler(), images, number_variants=2, batch_size=4)
                # The telephone is centred, and the two variants have a different width
                for zoom in list_zooms:
                    x, y = zoom.width // 2, round(kit.ZOOM_CENTER * zoom.height)
                    self.assertEqual(zoom.getpixel((x, y)), (16, 16, 20))
                self.assertLess(list_zooms[0].width, list_zooms[1].width)
                with Image.open(output / "variants" / name / "2.png") as result:
                    self.assertEqual(result.size, kit.GAME_SIZE["zoom"])
                # The point chosen by the user is only used for the same variant of the place
                for variant, color in ((1, (32, 40, 74)), (2, (16, 16, 20))):
                    kit.save_json(output / "zooms.json", {
                        name: {"variant": variant, "point": [325 / size[0], 825 / size[1]]}})
                    kit.generate_images(
                        Upscaler(), images, number_variants=variant + 2, batch_size=4,
                        first_number=variant + 2)
                    zoom = list_zooms[-1]
                    self.assertEqual(zoom.getpixel(
                        (zoom.width // 2, round(kit.ZOOM_CENTER * zoom.height))), color)

    def test_places_have_one_style(self):
        styles = kit.load_json(kit.FOLDER / "prompts.json")["styles"]
        looks = [
            styles[style].split(" Vertical composition")[0]
            for style in styles if style.startswith("background")]
        self.assertTrue(styles["arena"].startswith(looks[0]))
        for name, image in kit.load_images_dict().items():
            if image["kind"] in ("background", "arena"):
                descriptions = image.get("alternatives", [image])
                for description in descriptions:
                    self.assertEqual(
                        sum(description["prompt"].count(look) for look in looks), 1, name)
                # Each description which is compared is different, and has a name
                self.assertEqual(
                    len({description["prompt"] for description in descriptions}),
                    len(descriptions), name)
                if len(descriptions) > 1:
                    self.assertTrue(all("label" in description for description in descriptions))

    def test_harmonization(self):
        images = kit.load_images_dict()
        place_name, name = "backgrounds/ferry.jpg", "passes/ferry.jpg"
        size = kit.GENERATION_SIZE["background"]
        list_denoise: list[float] = []

        class FakeComfy():
            """Draw a plain image, which is much lighter than the place."""

            def upload(self, path: Path) -> str:
                return path.name

            def run(self, workflow: dict) -> list[Image.Image]:
                list_denoise.append(
                    workflow[kit.get_node_id(workflow, "Sampler")]["inputs"]["denoise"])
                return [Image.new("RGB", size, "#DDDDDD")]

        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output / "output"):
                place = Image.new("RGB", size, "#406080")
                ImageDraw.Draw(place).rectangle((0, 0, size[0], size[1] // 2), fill="#000000")
                kit.save_png(kit.OUTPUT_FOLDER / "variants" / place_name / "1.png", place)
                kit.generate_images(FakeComfy(), {name: images[name]}, 2, batch_size=4)
                variants = kit.get_variants(name)
                self.assertEqual(
                    [kit.get_model_name(path) for path in variants],
                    ["originale", "Z-Image, homogénéisée"])
                self.assertEqual(list_denoise, [0.32])
                with Image.open(variants[0]) as result:
                    self.assertEqual(result.tobytes(), place.tobytes())
                colors = harmonize.prepare_place(
                    place, images[name]["smoothing"], images[name]["saturation"])
                with Image.open(variants[1]) as result:
                    # The shadows are never black
                    self.assertGreater(colors.getpixel((400, 200))[2], 15)
                    # The model does not change the light of the place
                    for position in ((400, 300), (400, 1300)):
                        for value, expected in zip(
                                result.getpixel(position), colors.getpixel(position)):
                            self.assertAlmostEqual(value, expected, delta=2)

                # The chosen version replaces the place in the game
                kit.choose_variant(place_name, 1)
                self.assertEqual(kit.get_final_variant(place_name).stem, "1")
                kit.choose_variant(name, 2)
                final_path = kit.get_final_variant(place_name)
                self.assertEqual(final_path, kit.OUTPUT_FOLDER / "finished" / "ferry.jpg" / "2.png")
                self.assertEqual(kit.get_model_name(final_path), "Z-Image, homogénéisée")
                # The veil of the shadows is removed
                with Image.open(final_path) as final, Image.open(variants[1]) as result:
                    self.assertLess(final.getpixel((400, 200))[2], result.getpixel((400, 200))[2])
                self.assertEqual(kit.install_images(
                    {key: images[key] for key in (place_name, name)}, output / "game"),
                    [place_name])
                with Image.open(output / "game" / place_name) as result:
                    self.assertGreater(result.getpixel((500, 200))[2], 5)

    def test_background_between_the_locks(self):
        background, hair, line = (205, 205, 205), (230, 180, 90), (60, 40, 20)
        portrait = Image.new("RGB", (400, 400), background)
        draw = ImageDraw.Draw(portrait)
        draw.rectangle((100, 50, 300, 399), fill=hair, outline=line, width=3)
        # A gap near the outside, a light button, and a grey jacket under the hair
        draw.ellipse((106, 120, 118, 180), fill=background, outline=line, width=2)
        draw.ellipse((190, 190, 210, 210), fill=background, outline=line, width=2)
        draw.rectangle((103, 320, 297, 399), fill=background)
        cutout = portrait.copy()
        mask = Image.new("L", portrait.size, 0)
        ImageDraw.Draw(mask).rectangle((100, 50, 300, 399), fill=255)
        cutout.putalpha(mask)
        result = cutouts.remove_gaps(cutout, cutouts.find_background(portrait), bottom=0.7)
        self.assertEqual(result.getpixel((112, 150))[3], 0)
        for position in ((200, 200), (150, 150), (110, 350), (103, 150), (122, 150)):
            self.assertEqual(result.getpixel(position), cutout.getpixel(position), position)
        images = kit.load_images_dict()
        self.assertIn("hair_bottom", images["characters/ariane/neutral.png"])
        self.assertNotIn("hair_bottom", images["characters/phil/neutral.png"])

    def test_removed_details(self):
        image = Image.linear_gradient("L").convert("RGB")
        expected = image.copy()
        ImageDraw.Draw(image).text((100, 100), "FALSE", fill="white")
        box = [0.35, 0.35, 0.65, 0.5]
        for element in ({"box": box}, {"box": box, "source": [0.02, 0.35], "is_mirrored": True}):
            result = harmonize.repair(image, [element])
            difference = ImageChops.difference(result, expected).convert("L")
            self.assertLess(difference.getextrema()[1], 6)
        images = kit.load_images_dict()
        for name in kit.load_json(kit.FOLDER / "prompts.json")["corrections"]:
            self.assertIn(name, images)
            if name.startswith("passes/"):
                continue
            self.assertIsNotNone(images[f"passes/{Path(name).name}"]["correction"])

    def test_all_the_places_are_harmonized_once(self):
        images = kit.load_images_dict()
        places = [
            reference for name, image in images.items() if image["kind"] in kit.PASS_KINDS
            for reference in image["references"]]
        self.assertEqual(len(places), len(set(places)))
        # These places are the models of style, or are made from them
        models = {
            f"backgrounds/{name}.jpg" for name in (
                "office", "corridor_office", "medals", "hector_phone", "olympe_phone",
                "stygia_letter", "gala_dinner")}
        self.assertEqual(
            {name for name in images if name.startswith("backgrounds/") and name.endswith(".jpg")},
            set(places) | models)

    def test_nobody_is_mentioned_in_the_empty_places(self):
        # The model draws the persons used to describe the point of view
        for name, image in kit.load_images_dict().items():
            if image["kind"] in ("background", "arena"):
                for text in ("standing person", "viewer", "somebody"):
                    self.assertNotIn(text, image["prompt"], name)

    def test_several_descriptions_of_an_image(self):
        name = "backgrounds/arena_pool.jpg"
        image = {
            **kit.load_images_dict()[name],
            "alternatives": [{"prompt": "Day", "label": "day"}, {"prompt": "Night"}]}
        list_prompts: list[str] = []

        class FakeComfy():
            def run(self, workflow: dict) -> list[Image.Image]:
                list_prompts.append(
                    workflow[kit.get_node_id(workflow, "Prompt")]["inputs"]["text"])
                size = workflow[kit.get_node_id(workflow, "Size")]["inputs"]
                return [Image.new("RGB", (size["width"], size["height"]))]

        with tempfile.TemporaryDirectory() as temporary_folder:
            with mock.patch.object(kit, "OUTPUT_FOLDER", Path(temporary_folder)):
                kit.generate_images(FakeComfy(), {name: image}, number_variants=2, batch_size=4)
                self.assertEqual(list_prompts, ["Day", "Night"])
                self.assertEqual(
                    kit.get_model_name(kit.get_variants(name)[0]), "Z-Image, day")

    def test_image_read_while_it_is_written(self):
        with tempfile.TemporaryDirectory() as temporary_folder:
            path = Path(temporary_folder) / "1.png"
            kit.save_png(path, Image.new("RGB", (64, 64)), model="first")

            def stop(temporary_path: Path, _) -> None:
                # The new image is complete in another file, and the previous one does not change
                self.assertEqual(kit.get_model_name(temporary_path), "second")
                self.assertEqual(kit.get_model_name(path), "first")
                raise OSError("No space left")

            with mock.patch.object(Path, "replace", stop), self.assertRaises(OSError):
                kit.save_png(path, Image.new("RGB", (64, 64)), model="second")
            self.assertEqual(kit.get_model_name(path), "first")
            self.assertEqual(list(path.parent.iterdir()), [path])
            # An incomplete image does not prevent from using the page
            path.write_bytes(b"half")
            self.assertEqual(kit.get_model_name(path), "")

    def test_style_from_several_portraits(self):
        image = kit.load_images_dict()["references/olympe"]
        files = [alternative["original"]["file"] for alternative in image["alternatives"]]
        self.assertEqual(files, ["daphne.png", "ariane.png"])
        with tempfile.TemporaryDirectory() as temporary_folder:
            with mock.patch.object(kit, "OUTPUT_FOLDER", Path(temporary_folder)):
                for alternative, name in zip(image["alternatives"], files):
                    path, = kit.get_reference_paths({**image, **alternative})
                    self.assertEqual(path.name, name)

    def test_references_have_the_same_framing(self):
        for character_id, image in kit.load_images_dict().items():
            if image["kind"] != "reference":
                continue
            base = kit.create_base(image["original"])
            self.assertEqual(base.size, kit.GENERATION_SIZE["reference"], character_id)
            # The clothes go down to the bottom, and nothing touches the top
            self.assertNotEqual(
                base.getpixel((base.width // 2, base.height - 1)), base.getpixel((0, 0)))
            self.assertEqual(base.getpixel((base.width // 2, 20)), base.getpixel((0, 0)))

    def test_alignment(self):
        characters = kit.load_json(kit.FOLDER / "prompts.json")["characters"]
        for character_id in ("daphne", "simon"):
            reference = kit.create_base(characters[character_id]["original"])
            moved = kit.transform_image(reference, 0.85, 0.03, -0.02)
            zoom, _, _ = kit.find_alignment(reference, moved)
            self.assertAlmostEqual(zoom, 1 / 0.85, delta=0.02)
            aligned = kit.align_image(reference, moved)
            self.assertLess(
                abs(kit.find_alignment(reference, aligned)[0] - 1), 0.011)

    def test_redo(self):
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                for name in ("references/olympe", "references/phil"):
                    create_variant(folder=output, name=name, kind="reference")
                    kit.choose_variant(name, 1)
                kit.remove_variants({"references/olympe": {}})
                self.assertEqual(kit.get_variants("references/olympe"), [])
                self.assertEqual(len(kit.get_variants("references/phil")), 1)
                self.assertEqual(kit.get_choices(), {"references/phil": 1})

    def test_closed_eyes(self):
        # The eyes must be closed in the two prompts, or be half open in the result
        image = kit.load_images_dict()["characters/olympe/delighted.png"]
        for key in ("prompt", "neutral_prompt"):
            self.assertIn("eyes are gently closed", image[key])
            self.assertNotIn("amber eyes", image[key])

    def test_keep_chosen(self):
        arguments = [
            "generate_images.py", "generate", "references/olympe", "references/phil",
            "--redo", "--keep-chosen"]
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output), \
                    mock.patch.object(kit, "generate_images") as generate, \
                    mock.patch("sys.argv", arguments):
                for name in ("references/olympe", "references/phil"):
                    create_variant(folder=output, name=name, kind="reference")
                kit.choose_variant("references/olympe", 1)
                kit.main()
                self.assertEqual(list(generate.call_args.kwargs["images"]), ["references/phil"])
                self.assertEqual(len(kit.get_variants("references/olympe")), 1)
                self.assertEqual(kit.get_variants("references/phil"), [])

    def test_alternatives(self):
        name = "characters/olympe/embarrassed.png"
        image = kit.load_images_dict()[name]
        comfy = mock.Mock()
        comfy.upload.return_value = "a.png"
        comfy.run.side_effect = lambda workflow: [Image.new("RGBA", (768, 768), "grey")]
        number = len(image["alternatives"])
        self.assertGreater(number, 1)
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                create_variant(folder=output, name="references/olympe", kind="reference")
                kit.generate_images(comfy, {name: image}, number_variants=number, batch_size=4)
        texts = [
            call.args[0][kit.get_node_id(call.args[0], "Prompt")]["inputs"]["text"]
            for call in comfy.run.call_args_list[:number]]
        self.assertEqual(texts, [element["prompt"] for element in image["alternatives"]])

    def test_title_with_several_references(self):
        references = ["olympe", "phil", "diana", "hector"]
        image = {
            **kit.load_images_dict()["backgrounds/olympe_ending.png"],
            "alternatives": [{
                "references": references[:number],
                "prompt": " ".join(f"image {index + 1}" for index in range(number))}
                for number in (1, 3, 4, 2)]}
        description = image
        for alternative in image["alternatives"]:
            # Same succession as during the generation
            description = {**description, **alternative}
            number = len(description["references"])
            # The prompt mentions all the references, and only them
            for index in range(1, 5):
                self.assertEqual(f"image {index}" in description["prompt"], index <= number)
            files = [f"{Path(character_id).stem}.png" for character_id in description["references"]]
            workflow = kit.prepare_edit_workflow(description, seed=1, list_files=files)

            # All the nodes are linked, and the guider uses all the references in order
            for node in workflow.values():
                for value in node["inputs"].values():
                    if isinstance(value, list):
                        self.assertIn(value[0], workflow)
            guider = workflow[kit.get_node_id(workflow, "Guider")]["inputs"]
            for name in ("positive", "negative"):
                node, found = workflow[guider[name][0]], []
                while node["class_type"] == "ReferenceLatent":
                    encoder = workflow[node["inputs"]["latent"][0]]
                    resizer = workflow[encoder["inputs"]["pixels"][0]]
                    found.append(workflow[resizer["inputs"]["image"][0]]["inputs"]["image"])
                    node = workflow[node["inputs"]["conditioning"][0]]
                self.assertEqual(found[::-1], files)

    def test_completed_poster(self):
        name = "title/illustration.jpg"
        size = kit.GENERATION_SIZE["ending"]

        class FakeComfy():
            def upload(self, path: Path) -> str:
                return path.name

            def run(self, workflow: dict) -> list[Image.Image]:
                return [Image.new("RGB", size, "green")]

        with tempfile.TemporaryDirectory() as temporary_folder:
            with mock.patch.object(kit, "OUTPUT_FOLDER", Path(temporary_folder)):
                for element in (name, "references/olympe", "references/phil", "references/diana"):
                    kit.save_png(
                        kit.OUTPUT_FOLDER / "variants" / element / "2.png",
                        Image.new("RGB", size, "red"))
                kit.choose_variant(name, 2)
                kit.generate_images(
                    FakeComfy(), {name: kit.load_images_dict()[name]}, number_variants=4,
                    batch_size=4, first_number=3)
                images = [Image.open(path) for path in kit.get_variants(name)]
                self.assertEqual(len(images), 3)
                # Only the bottom changes in the first one
                for image, top in zip(images[1:], ("red", "green")):
                    for height, color in ((0.1, top), (0.79, top), (0.9, "green")):
                        self.assertEqual(
                            image.getpixel((400, round(height * size[1]))),
                            Image.new("RGB", (1, 1), color).getpixel((0, 0)))

    def test_strength_of_the_expressions(self):
        image = kit.load_images_dict()["characters/hector/proud.png"]
        self.assertIn("tie", image["neutral_prompt"])
        workflow = kit.prepare_edit_workflow({**image, "strength": 0.5}, 1, ["a.png"])
        texts = [
            node["inputs"]["text"] for node in workflow.values()
            if node["class_type"] == "CLIPTextEncode"]
        self.assertCountEqual(texts, [image["prompt"], image["neutral_prompt"]])
        self.assertEqual(workflow[kit.get_node_id(workflow, "Guider")]["inputs"]["cfg"], 0.5)

    def test_comparison_of_strengths(self):
        name = "characters/olympe/happy.png"
        image = {**kit.load_images_dict()[name], "strengths": [0.4, 1]}
        comfy = mock.Mock()
        comfy.upload.return_value = "a.png"
        comfy.run.side_effect = lambda workflow: [Image.new("RGBA", (768, 768), "grey")]
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                create_variant(folder=output, name="references/olympe", kind="reference")
                kit.generate_images(comfy, {name: image}, number_variants=4, batch_size=4)
                self.assertEqual(len(kit.get_variants(name)), 2)
        workflows = [call.args[0] for call in comfy.run.call_args_list[:2]]
        values = [
            (workflow[kit.get_node_id(workflow, "Guider")]["inputs"]["cfg"],
             workflow[kit.get_node_id(workflow, "Seed")]["inputs"]["noise_seed"])
            for workflow in workflows]
        self.assertEqual([cfg for cfg, _ in values], [0.4, 1])
        self.assertEqual(values[0][1], values[1][1])

    def test_alignment_with_a_pose(self):
        characters = kit.load_json(kit.FOLDER / "prompts.json")["characters"]
        reference = kit.create_base(characters["daphne"]["original"])
        # The shoulders do not move to compensate the pose of the head
        moved = kit.transform_image(reference, 1, 0.03, 0)
        self.assertEqual(
            kit.align_image(reference, moved, has_pose=True).tobytes(), moved.tobytes())
        self.assertNotEqual(kit.align_image(reference, moved).tobytes(), moved.tobytes())

    def test_retouch_replaces_the_reference(self):
        images = kit.load_images_dict()
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                create_variant(folder=output, name="references/icarus", kind="reference")
                happy = images["characters/icarus/happy.png"]
                self.assertIn("references", kit.get_reference_paths(happy)[0].parts)
                create_variant(folder=output, name="retouches/icarus", kind="retouch")
                self.assertIn("retouches", kit.get_reference_paths(happy)[0].parts)
                self.assertIn(
                    "references", kit.get_reference_paths(images["retouches/icarus"])[0].parts)

    def test_sheet(self):
        with tempfile.TemporaryDirectory() as temporary_folder:
            output = Path(temporary_folder)
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                names = [f"icons/{number}.png" for number in range(16)]
                for name in names:
                    create_variant(folder=output, name=name, kind="icon")
                kit.create_sheet({name: {} for name in names}, output / "sheet.png")
                self.assertTrue((output / "sheet_2.png").exists())
                kit.create_sheet({names[0]: {}}, output / "sheet.png")
                self.assertFalse((output / "sheet_2.png").exists())
                with Image.open(output / "sheet.png") as sheet:
                    self.assertEqual(sheet.size, (520, 284))

    def test_installation(self):
        images = {
            name: image for name, image in kit.load_images_dict().items()
            if name in (
                "adaptative_logo_back.png", "adaptative_logo_front.png", "logo.png",
                "references/olympe", "characters/olympe/neutral.png",
                "characters/olympe/happy.png", "characters/full_olympe.png", "opening.jpg",
                "characters/frame_olympe.jpg", "backgrounds/stadium.jpg", "icons/hurt.png",
                "backgrounds/speed_room.jpg", "medals/gold.png", "flags/noxia.jpg")}
        with tempfile.TemporaryDirectory() as temporary_folder:
            output, game = Path(temporary_folder) / "output", Path(temporary_folder) / "game"
            with mock.patch.object(kit, "OUTPUT_FOLDER", output):
                for name, image in images.items():
                    if image["kind"] not in kit.DERIVED_KINDS:
                        create_variant(folder=output, name=name, kind=image["kind"])
                installed = set(kit.install_images(images, folder=game))
                del images["references/olympe"]
                self.assertEqual(installed, set(images))
            for name, image in images.items():
                with Image.open(game / name) as result:
                    if image["kind"] != "compose":
                        self.assertEqual(result.size, kit.GAME_SIZE[image["kind"]], name)
                    if name.endswith(".png") and image["kind"] not in ("square", "compose"):
                        self.assertEqual(result.getpixel((0, 0))[3], 0, name)


if __name__ == "__main__":
    unittest.main()
