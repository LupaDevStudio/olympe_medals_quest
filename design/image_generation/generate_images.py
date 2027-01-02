"""
Generate the images of the game with ComfyUI, choose the best ones and install them.

Usage, from the root folder of the project, with ComfyUI opened:
    python design/image_generation/generate_images.py check
    python design/image_generation/generate_images.py generate "references/*"
    python design/image_generation/generate_images.py choose references/olympe 3
    python design/image_generation/generate_images.py generate "characters/olympe/*"
    python design/image_generation/generate_images.py install "characters/olympe/*"
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import fnmatch
import functools
import io
import itertools
import json
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zlib
from collections.abc import Callable
from pathlib import Path

### Dependencies ###

from PIL import (
    Image,
    ImageChops,
    ImageDraw,
    ImageFilter,
    ImageFont,
    ImageOps,
    ImageStat,
    PngImagePlugin
)

#################
### Constants ###
#################

FOLDER = Path(__file__).resolve().parent
PROJECT_FOLDER = FOLDER.parent.parent
IMAGES_FOLDER = PROJECT_FOLDER / "resources" / "images"
FONT_PATH = PROJECT_FOLDER / "resources" / "fonts" / "Oxanium-Bold.ttf"
WORKFLOWS_FOLDER = FOLDER / "workflows"
OUTPUT_FOLDER = FOLDER / "output"
# First portraits of the characters, giving their style and their face to the references
ORIGINALS_FOLDER = FOLDER / "originals"

DEFAULT_SERVER = "http://127.0.0.1:8188"
# Maximum time to wait for one image, in seconds
TIMEOUT = 3600

# Size of the generation, must be divisible by 16
GENERATION_SIZE = {
    "background": (864, 1536),
    "background_edit": (864, 1536),
    "arena": (1536, 880),
    "background_pass": (864, 1536),
    "arena_pass": (1536, 880),
    "icon": (1024, 1024),
    "reference": (1024, 1024),
    "retouch": (1024, 1024),
    "expression": (768, 768),
    "frame": (768, 768),
    "full_body": (832, 1248),
    "ending": (832, 1472),
    "zoom": (1080, 1920)
}
# Size of the images in the game
GAME_SIZE = {
    "background": (1080, 1920),
    "background_edit": (1080, 1920),
    "arena": (1080, 617),
    "background_pass": (1080, 1920),
    "arena_pass": (1080, 617),
    "icon": (512, 512),
    "expression": (640, 640),
    "neutral": (640, 640),
    "frame": (512, 512),
    "full_body": (1024, 1538),
    "ending": (1080, 1920),
    "zoom": (1080, 1920)
}
STYLE_OF_KIND = {
    "background": "background",
    "arena": "arena",
    "icon": "icon"
}
TRANSPARENT_KINDS = ["reference", "retouch", "expression", "full_body"]
# Kinds made by modifying an existing image
EDIT_KINDS = [
    "background_edit", "reference", "retouch", "expression", "frame", "full_body", "ending"]
# Places made more similar to each other
PASS_KINDS = ["background_pass", "arena_pass"]
# Models of the other kinds, which are neither made from a text nor by modifying an image
MODEL_NAMES = {"zoom": "Real-ESRGAN"}
# Kinds made from images already generated, without any model
DERIVED_KINDS = ["compose", "neutral"]

FRAME_BORDER = 14
JPG_QUALITY = 88
# Luminance under which an icon is transparent, and above which it is opaque
ICON_LEVELS = (50, 190)
# Intensity of the expressions: 0 is the neutral face, 1 is what the model does by itself
EXPRESSION_STRENGTH = 0.7
# Vertical position of the centre of a zoom, in proportion of the image
ZOOM_CENTER = 0.36
# Height of the transition between the kept part of an image and the modified one
TRANSITION = 0.04
# Detection of a black object in a place: width of the reduced image, part of its height where the
# object can be, maximum level of its colours and minimum number of pixels
DETECTION_WIDTH = 200
DETECTION_AREA = (0.4, 0.75)
BLACK_LEVEL = 45
MIN_OBJECT_PIXELS = 60
# Top of the head and height of the face in the references, in proportion of the image
HEAD_TOP, HEAD_HEIGHT = 0.13, 0.42
BACKGROUND_COLOR = "#D3D3D3"
# Size of the images compared to align an expression with its reference
ALIGNMENT_SIZE = 96
# Part of the image containing the head, starting from the top
ALIGNMENT_HEAD = 0.6
ALIGNMENT_ZOOMS = (0.8, 1.35)
# Difference of zoom ignored when the head is tilted
POSE_TOLERANCE = 0.03

####################
### Descriptions ###
####################


def load_json(path: Path) -> dict | list:
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save_bytes(path: Path, content: bytes) -> None:
    """
    Save a file in one go, so that another program never reads it while it is incomplete.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary_path.write_bytes(content)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def save_json(path: Path, content: dict) -> None:
    save_bytes(path, json.dumps(content, indent=4, ensure_ascii=False).encode("utf-8"))


def save_png(path: Path, image: Image.Image, model: str = "") -> None:
    """
    Save an image in one go, like the other files, with the name of its model if there is one.
    """
    information = PngImagePlugin.PngInfo()
    if model != "":
        information.add_text("model", model)
    content = io.BytesIO()
    image.save(content, format="PNG", pnginfo=information)
    save_bytes(path, content.getvalue())


def describe_expression(prompts: dict[str, str], character: dict, details: dict) -> dict:
    """
    Create the prompts of an expression.

    Parameters
    ----------
    prompts : dict[str, str]
        Models of the prompts of the characters.
    character : dict
        Description of the character.
    details : dict
        Face, and optionally pose, gesture and strength of the expression. An expression made from
        others has their names in "based_on", and only the description of what changes in "edit".

    Returns
    -------
    dict
        Prompts with the expression and with a neutral face, strength and presence of a pose.
    """
    if "edit" in details:
        prompt, neutral_prompt = (
            prompts["edit"].format(eyes="", features=character["features"], edit=edit)
            for edit in (details["edit"], prompts["no_edit"]))
        return {
            "prompt": prompt,
            "neutral_prompt": neutral_prompt,
            "has_pose": False,
            "strength": details.get("strength", 1)
        }
    # The two prompts only differ by the face, to not reduce the pose and the gesture
    prompt, neutral_prompt = (
        prompts["expression"].format(
            face=face, pose=details.get("pose", ""), gesture=details.get("gesture", ""),
            # Their colour would open the eyes which must be closed
            eyes="" if "closed" in details.get("pose", "") else f"{character['eyes']}, ",
            features=character["features"]).replace("  ", " ").replace("  ", " ")
        for face in (details["face"], prompts["neutral_face"]))
    return {
        "prompt": prompt,
        "neutral_prompt": neutral_prompt,
        "has_pose": "pose" in details,
        "strength": details.get("strength", EXPRESSION_STRENGTH)
    }


def complete_prompt(data: dict, kind: str, prompt: str, style: str | None = None) -> str:
    """
    Replace the variables of a prompt and add its style, by default the one of its kind of image.
    """
    for variable, value in data["variables"].items():
        prompt = prompt.replace("{" + variable + "}", value)
    if style is not None:
        return f"{prompt} {data['styles'][style]}"
    if kind in EDIT_KINDS and kind != "background_edit":
        return prompt + " " + data["styles"]["character"]
    if kind in ("background_edit", "compose", "zoom"):
        return prompt
    return f"{prompt} {data['styles'].get(STYLE_OF_KIND[kind], '')}".strip()


def describe_passes(data: dict) -> dict[str, dict]:
    """
    Get the images giving the same rendering to all the places, from the chosen ones.

    Their variants are the original place, then the same one with other colours, without its small
    textures and slightly drawn again by the model. The darkest places also have a version which is
    not drawn again.
    """
    passes = {}
    for group in data["harmonization"].values():
        for name, text in group["places"].items():
            prompt = f"{text} {data['styles']['pass']}".strip()
            labels = {"originale": None, **group["strengths"]}
            passes[f"passes/{name}.jpg"] = {
                "kind": "arena_pass" if name.startswith("arena_") else "background_pass",
                "references": [f"backgrounds/{name}.jpg"], "prompt": prompt,
                "correction": data["corrections"].get(f"backgrounds/{name}.jpg"),
                "smoothing": group["smoothing"], "saturation": group["saturation"],
                "alternatives": [
                    {"label": label, "denoise": denoise, "prompt": prompt}
                    for label, denoise in labels.items()]}
    return passes


def finish_pass(path: Path) -> Path:
    """
    Get the final version of a place drawn again by the model: deeper, sharper and corrected.

    It is saved next to the other temporary images, and created again only if it has changed.
    """
    # The original place and the one which is not drawn again are already finished
    if not get_model_name(path).startswith("Z-Image"):
        return path
    from harmonize import remove_veil, repair  # pylint: disable=import-outside-toplevel

    name = path.parent.name
    # The name of the file is the same, because it gives the number of the variant
    final_path = OUTPUT_FOLDER / "finished" / name / path.name
    if final_path.exists() and final_path.stat().st_mtime >= path.stat().st_mtime:
        return final_path
    with Image.open(path) as image:
        result = image.convert("RGB")
    correction = load_json(FOLDER / "prompts.json")["corrections"].get(f"passes/{name}")
    if correction is not None and correction["variant"] == int(path.stem):
        result = repair(result, correction["repairs"])
    save_png(final_path, remove_veil(result), model=get_model_name(path))
    return final_path


def get_final_variant(name: str) -> Path | None:
    """
    Get the chosen variant of an image, or the one of its harmonization if it is chosen too.
    """
    pass_name = f"passes/{Path(name).stem}.jpg"
    if name.startswith("backgrounds/") and pass_name in get_choices():
        path = get_chosen_variant(pass_name)
        return None if path is None else finish_pass(path)
    return get_chosen_variant(name)


def get_model_name(path: Path) -> str:
    """
    Get the name of the model which has generated a variant, empty for the oldest ones.
    """
    try:
        with Image.open(path) as image:
            return image.info.get("model", "")
    # The file is incomplete, for example if the generation was stopped while it was written
    except OSError:
        return ""


def load_images_dict() -> dict[str, dict]:
    """
    Load the description of all the images, in the order in which they must be generated.

    Returns
    -------
    dict[str, dict]
        The kind, the complete prompt and the references of each image. The keys are the paths in
        the folder of the images of the game, except for the references of the characters.
    """
    data = load_json(FOLDER / "prompts.json")
    prompts = data["character_prompts"]
    images: dict[str, dict] = {}

    for character_id, character in data["characters"].items():
        # A new character can take its style from several portraits, to compare them
        originals = character["original"] if isinstance(character["original"], list) \
            else [character["original"]]
        template = prompts[
            "new_character" if originals[0].get("is_new_character", False)
            else "reference"]
        changed_hairstyle = character.get("changed_hairstyle", "")
        images[f"references/{character_id}"] = {
            "kind": "reference",
            "prompt": " ".join([
                template.format(
                    description=character["description"],
                    hairstyle="" if changed_hairstyle else "the same hairstyle, "),
                changed_hairstyle, character.get("changes", ""),
                prompts["background"]]).replace("  ", " ").replace("  ", " "),
            "original": originals[0]
        }
        if len(originals) > 1:
            images[f"references/{character_id}"]["alternatives"] = [
                {"original": original, "prompt": images[f"references/{character_id}"]["prompt"]}
                for original in originals]

    # Corrections of the chosen references, used instead of them for all the other images
    for character_id, character in data["characters"].items():
        if "retouch" in character:
            images[f"retouches/{character_id}"] = {
                "kind": "retouch",
                "prompt": prompts["retouch"].format(
                    eyes=f"{character['eyes']}, ", features=character["features"],
                    retouch=character["retouch"]),
                "references": [character_id]
            }

    for character_id, character in data["characters"].items():
        images[f"characters/{character_id}/neutral.png"] = {
            "kind": "neutral",
            "prompt": f"Cutout of references/{character_id}.",
            "references": [character_id]
        }
        for expression, details in character["expressions"].items():
            # An expression can have several descriptions, to compare them
            alternatives = [
                describe_expression(prompts, character, alternative)
                for alternative in (details if isinstance(details, list) else [details])]
            images[f"characters/{character_id}/{expression}.png"] = {
                "kind": "expression",
                # An expression can be made from another one, to keep its details
                "references": [
                    f"characters/{character_id}/{model}.png" for model in details["based_on"]]
                if "based_on" in details else [character_id],
                "alternatives": alternatives,
                **alternatives[0]
            }
        # The secondary characters are not displayed in the credits
        if "frame_color" in character:
            images[f"characters/frame_{character_id}.jpg"] = {
                "kind": "frame",
                # The background is described, or is one of the places of the game
                "prompt": prompts["frame_scene"] if "frame_scene" in character
                else prompts["frame"].format(background=character["frame_background"]),
                # Everybody is smiling in the credits
                "references": [f"characters/{character_id}/happy.png"] + (
                    [character["frame_scene"]] if "frame_scene" in character else []),
                "color": character["frame_color"]
            }

        for name, image in images.items():
            if image["kind"] in ("neutral", "expression") and \
                    name.startswith(f"characters/{character_id}/") and "hair_bottom" in character:
                # The background is visible between the locks of long hair
                image["hair_bottom"] = character["hair_bottom"]

    for name, image in data["images"].items():
        images[name] = {
            **image, "name": name, "prompt": complete_prompt(
                data, kind=image["kind"], prompt=image["prompt"], style=image.get("style"))}
        # The same description can be compared with several styles
        if "styles" in image:
            image = {**image, "alternatives": [
                {"label": label, "style": style, "prompt": image["prompt"]}
                for label, style in image["styles"].items()]}
        # An image can have several compositions, to compare them
        if "alternatives" in image:
            images[name]["alternatives"] = [
                {"references": image.get("references", []), **alternative, "prompt": complete_prompt(
                    data, kind=alternative.get("kind", image["kind"]), prompt=alternative["prompt"],
                    style=alternative.get("style"))}
                for alternative in image["alternatives"]]
            images[name].update(images[name]["alternatives"][0])
            # All the characters must be ready before the generation
            images[name]["references"] = image.get("references", [])

    images.update(describe_passes(data))

    # The composed images need the others, and some portraits need a place
    def get_order(item: tuple[str, dict]) -> int:
        _, image = item
        if image["kind"] in ("compose", *PASS_KINDS):
            return 2
        return int(image["kind"] == "frame" and len(image["references"]) > 1)

    return dict(sorted(images.items(), key=get_order))


def select_images(patterns: list[str], use_optional: bool = False) -> dict[str, dict]:
    """
    Select the images whose path matches one of the patterns.

    The optional images are only kept if they are asked explicitly.
    """
    images = load_images_dict()
    if patterns == []:
        return {
            name: image for name, image in images.items()
            if use_optional or not image.get("is_optional", False)}
    selected = {
        name: image for name, image in images.items()
        if any(fnmatch.fnmatch(name, pattern) for pattern in patterns)}
    if selected == {}:
        raise SystemExit("No image matches. See the available names with the command list.")
    return selected

###############
### Choices ###
###############


def get_variants(name: str) -> list[Path]:
    """
    Get the variants already generated of an image, in order.
    """
    folder = OUTPUT_FOLDER / "variants" / name
    return sorted(
        (path for path in folder.glob("*.png") if path.stem.isdigit()),
        key=lambda path: int(path.stem))


def get_choices() -> dict[str, int]:
    path = OUTPUT_FOLDER / "choices.json"
    return load_json(path) if path.exists() else {}


def get_chosen_variant(name: str) -> Path | None:
    """
    Get the variant chosen by the user, or the first one by default.
    """
    variants = get_variants(name)
    number = str(get_choices().get(name, 1))
    chosen = [path for path in variants if path.stem == number]
    if chosen != []:
        return chosen[0]
    return variants[0] if variants != [] else None


@functools.lru_cache
def get_retouched_characters() -> set[str]:
    """
    Get the characters whose reference has a correction. The files of a removed one are ignored.
    """
    characters = load_json(FOLDER / "prompts.json")["characters"]
    return {character_id for character_id, character in characters.items() if "retouch" in character}


def get_character_name(character_id: str, use_retouch: bool = True) -> str:
    """
    Get the name of the image used as a model of a character, retouched if it exists.
    """
    # The references of the backgrounds are other backgrounds
    if "/" in character_id:
        return character_id
    name = f"retouches/{character_id}"
    if use_retouch and character_id in get_retouched_characters() and get_variants(name) != []:
        return name
    return f"references/{character_id}"


def get_cutout_path(variant: Path) -> Path:
    return variant.with_name(variant.stem + "_cutout.png")


def choose_variant(name: str, number: int) -> None:
    if number not in [int(path.stem) for path in get_variants(name)]:
        raise SystemExit(f"The variant {number} of {name} does not exist.")
    choices = get_choices()
    choices[name] = number
    save_json(OUTPUT_FOLDER / "choices.json", choices)


def remove_variants(images: dict[str, dict]) -> None:
    """
    Remove the variants of the images and their choice, to generate them again.
    """
    choices = {name: number for name, number in get_choices().items() if name not in images}
    for name in images:
        shutil.rmtree(OUTPUT_FOLDER / "variants" / name, ignore_errors=True)
    if (OUTPUT_FOLDER / "choices.json").exists():
        save_json(OUTPUT_FOLDER / "choices.json", choices)

###############
### ComfyUI ###
###############


class ComfyUI():
    """
    Client of the local API of ComfyUI.
    """

    def __init__(self, server: str) -> None:
        self.server = server.rstrip("/")

    def request(self, path: str, data: bytes | None = None, content_type: str = "") -> bytes:
        headers = {"Content-Type": content_type} if content_type else {}
        request = urllib.request.Request(self.server + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            details = error.read().decode(errors="replace")
            raise SystemExit(f"ComfyUI refused the request {path}:\n{details}") from error
        except urllib.error.URLError as error:
            raise SystemExit(
                f"ComfyUI does not answer on {self.server}. Is it opened?") from error

    def upload(self, path: Path) -> str:
        """
        Send an image to ComfyUI and return its name there.
        """
        # The name depends on the content, to never use an old version of the image
        content = path.read_bytes()
        name = f"olympe_{zlib.crc32(content):08x}.png"
        boundary = uuid.uuid4().hex
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"'
            "\r\nContent-Type: image/png\r\n\r\n").encode() + content + \
            f"\r\n--{boundary}--\r\n".encode()
        answer = self.request(
            "/upload/image", body, f"multipart/form-data; boundary={boundary}")
        return json.loads(answer)["name"]

    def run(self, workflow: dict) -> list[Image.Image]:
        """
        Execute a workflow and return the images saved by it.
        """
        body = json.dumps({"prompt": workflow}).encode()
        prompt_id = json.loads(self.request("/prompt", body, "application/json"))["prompt_id"]
        end_time = time.time() + TIMEOUT
        while time.time() < end_time:
            history = json.loads(self.request(f"/history/{prompt_id}"))
            if prompt_id in history:
                return self.read_result(history[prompt_id])
            time.sleep(1)
        raise SystemExit("ComfyUI takes too much time to generate the image.")

    def read_result(self, result: dict) -> list[Image.Image]:
        list_images = [
            Image.open(io.BytesIO(self.request("/view?" + urllib.parse.urlencode(image))))
            for output in result.get("outputs", {}).values()
            for image in output.get("images", [])]
        if list_images != []:
            return list_images
        for message in result.get("status", {}).get("messages", []):
            if message[0] == "execution_error":
                raise SystemExit(
                    f"Error in the node {message[1].get('node_type')}: "
                    f"{message[1].get('exception_message')}")
        raise SystemExit("ComfyUI did not return any image.")

    def get_missing_elements(self, folder: Path = WORKFLOWS_FOLDER) -> list[str]:
        """
        Get the nodes and the models used by the workflows which are not installed.
        """
        nodes = json.loads(self.request("/object_info"))
        missing: list[str] = []
        for path in sorted(folder.glob("*.json")):
            for node in load_json(path).values():
                class_type = node["class_type"]
                if class_type not in nodes:
                    missing.append(f"node {class_type}")
                    continue
                for key, value in node["inputs"].items():
                    if key.endswith("_name") and str(value).endswith((".safetensors", ".gguf")):
                        definition = nodes[class_type]["input"]["required"][key]
                        # The list of files is first or in the options, according to the node
                        files = definition[0] if isinstance(definition[0], list) else \
                            definition[1].get("options", [])
                        if value not in files:
                            missing.append(f"model {value}")
        return sorted(set(missing))


def get_node_id(workflow: dict, title: str) -> str:
    """
    Get the id of the node with the given title.
    """
    for node_id, node in workflow.items():
        if node["_meta"]["title"] == title:
            return node_id
    raise KeyError(title)


def set_input(workflow: dict, title: str, **inputs) -> None:
    workflow[get_node_id(workflow, title)]["inputs"].update(inputs)


def get_seed(name: str, number: int) -> int:
    """
    Get a seed which is always the same for a variant.
    """
    return zlib.crc32(f"{name}-{number}".encode())


def prepare_text_workflow(image: dict, seed: int, batch_size: int = 1) -> dict:
    """
    Prepare the workflow creating one or several images from a text.
    """
    workflow = load_json(WORKFLOWS_FOLDER / "text_to_image.json")
    width, height = GENERATION_SIZE[image["kind"]]
    set_input(workflow, "Prompt", text=image["prompt"])
    set_input(workflow, "Size", width=width, height=height, batch_size=batch_size)
    set_input(workflow, "Sampler", seed=seed)
    return workflow


def draw_again(comfy: ComfyUI, image: dict, seed: int) -> Image.Image:
    """
    Create a variant of the harmonization of a place.

    Parameters
    ----------
    comfy : ComfyUI
        Client of ComfyUI.
    image : dict
        Description of the variant. Without any denoising, the model is not used.
    seed : int
        Seed of the generation.

    Returns
    -------
    Image.Image
        Place with the same composition as the chosen one.
    """
    # Numpy is only necessary for this part of the kit
    from harmonize import keep_colors, prepare_place, repair  # pylint: disable=import-outside-toplevel

    source_path, = get_reference_paths(image)
    with Image.open(source_path) as source:
        source = source.convert("RGB")
    # The details to remove are only at the same place in this variant
    correction = image["correction"]
    if correction is not None and correction["variant"] == int(source_path.stem):
        source = repair(source, correction["repairs"])
    if image["denoise"] is None:
        return source
    place = prepare_place(source, image["smoothing"], image["saturation"])
    if image["denoise"] == 0:
        return place
    size = GENERATION_SIZE[image["kind"]]
    path = OUTPUT_FOLDER / "bases" / f"{Path(image['references'][0]).stem}_pass.png"
    save_png(path, ImageOps.fit(place, size, Image.Resampling.LANCZOS))
    workflow = load_json(WORKFLOWS_FOLDER / "image_to_image.json")
    set_input(workflow, "Image", image=comfy.upload(path))
    set_input(workflow, "Prompt", text=image["prompt"])
    set_input(workflow, "Sampler", seed=seed, denoise=image["denoise"])
    return keep_colors(place, comfy.run(workflow)[0])


def keep_top(original: Image.Image, image: Image.Image, limit: float) -> Image.Image:
    """
    Only keep the changes of the lower part of an image, with a soft transition.

    Parameters
    ----------
    original : Image.Image
        Image before the modification.
    image : Image.Image
        Modified image, with the same framing.
    limit : float
        End of the part which does not change, in proportion of the height.

    Returns
    -------
    Image.Image
        Image whose upper part is the original one.
    """
    original = original.convert("RGB").resize(image.size, Image.Resampling.LANCZOS)
    start, size = round(limit * image.height), max(round(TRANSITION * image.height), 1)
    mask = Image.new("L", image.size, 255)
    mask.paste(0, (0, 0, image.width, start))
    gradient = Image.linear_gradient("L").resize((image.width, size))
    mask.paste(gradient, (0, start))
    return Image.composite(image, original, mask)


def add_reference(workflow: dict, number: int, file_name: str) -> None:
    """
    Add a reference at the end of a workflow modifying at least two images.

    Parameters
    ----------
    workflow : dict
        Workflow to complete.
    number : int
        Number of the reference, starting from 3.
    file_name : str
        Name in ComfyUI of the image.
    """
    titles = [
        "Reference {}", "Resize reference {}", "Encode reference {}",
        "Add reference {} (prompt)", "Add reference {} (negative prompt)"]
    first_id = max(int(node_id) for node_id in workflow) + 1
    new_ids = {
        get_node_id(workflow, title.format(2)): str(first_id + index)
        for index, title in enumerate(titles)}
    for title in titles:
        old_id = get_node_id(workflow, title.format(2))
        node = json.loads(json.dumps(workflow[old_id]))
        node["_meta"]["title"] = title.format(number)
        # The nodes are linked to the copies, instead of those of the second reference
        node["inputs"] = {
            key: [new_ids.get(value[0], value[0]), value[1]] if isinstance(value, list) else value
            for key, value in node["inputs"].items()}
        workflow[new_ids[old_id]] = node

    set_input(workflow, f"Reference {number}", image=file_name)
    for kind, name in (("prompt", "positive"), ("negative prompt", "negative")):
        previous_id = get_node_id(workflow, f"Add reference {number - 1} ({kind})")
        new_id = get_node_id(workflow, f"Add reference {number} ({kind})")
        set_input(workflow, f"Add reference {number} ({kind})", conditioning=[previous_id, 0])
        set_input(workflow, "Guider", **{name: [new_id, 0]})


def prepare_edit_workflow(
        image: dict, seed: int, list_files: list[str], batch_size: int = 1) -> dict:
    """
    Prepare the workflow modifying one or several images.

    Parameters
    ----------
    image : dict
        Description of the image to generate.
    seed : int
        Seed of the generation.
    list_files : list[str]
        Names in ComfyUI of the images to modify.
    batch_size : int, optional (default is 1)
        Number of images to generate at the same time.

    Returns
    -------
    dict
        Workflow ready to be sent.
    """
    workflow = load_json(WORKFLOWS_FOLDER / "edit_image.json")
    width, height = GENERATION_SIZE[image["kind"]]
    set_input(workflow, "Prompt", text=image["prompt"])
    set_input(workflow, "Size", width=width, height=height, batch_size=batch_size)
    set_input(workflow, "Steps", width=width, height=height)
    set_input(workflow, "Seed", noise_seed=seed)
    set_input(workflow, "Reference 1", image=list_files[0])
    if image.get("strength", 1) != 1:
        # At each step, the result is mixed with the one of the same prompt with a neutral face
        prompt = workflow[get_node_id(workflow, "Prompt")]
        workflow[get_node_id(workflow, "Empty negative prompt")] = {
            "class_type": "CLIPTextEncode",
            "_meta": {"title": "Neutral prompt"},
            "inputs": {**prompt["inputs"], "text": image["neutral_prompt"]}
        }
        set_input(workflow, "Guider", cfg=image["strength"])

    if len(list_files) > 1:
        set_input(workflow, "Reference 2", image=list_files[1])
    else:
        set_input(
            workflow, "Guider",
            positive=[get_node_id(workflow, "Add reference 1 (prompt)"), 0],
            negative=[get_node_id(workflow, "Add reference 1 (negative prompt)"), 0])
        for title in (
                "Reference 2", "Resize reference 2", "Encode reference 2",
                "Add reference 2 (prompt)", "Add reference 2 (negative prompt)"):
            del workflow[get_node_id(workflow, title)]

    # Each additional reference has a copy of the nodes of the second one
    for number, file_name in enumerate(list_files[2:], start=3):
        add_reference(workflow, number=number, file_name=file_name)
    return workflow

#################
### Alignment ###
#################


def create_base(original: dict) -> Image.Image:
    """
    Place the original portrait of a character with the framing common to all the references.

    Parameters
    ----------
    original : dict
        File of the portrait and position of the head in it, in proportion of its size.

    Returns
    -------
    Image.Image
        Image to redraw, with the bottom of the clothes extended to fill it.
    """
    width, height = GENERATION_SIZE["reference"]
    portrait = Image.open(ORIGINALS_FOLDER / original["file"]).convert("RGBA")
    head = original["head"]
    scale = HEAD_HEIGHT * height / ((head["chin"] - head["top"]) * portrait.height)
    # The last lines are often half transparent
    portrait = portrait.crop((0, 0, portrait.width, portrait.height - 2))
    flat = Image.new("RGB", portrait.size, BACKGROUND_COLOR)
    flat.paste(portrait, (0, 0), portrait)
    flat = flat.resize(
        (round(flat.width * scale), round(flat.height * scale)), Image.Resampling.LANCZOS)

    base = Image.new("RGB", (width, height), BACKGROUND_COLOR)
    left = round(width / 2 - head["center"] * flat.width)
    top = round(HEAD_TOP * height - head["top"] * flat.height)
    base.paste(flat, (left, top))
    return extend_bottom(base, top + flat.height)


def extend_bottom(image: Image.Image, bottom: int) -> Image.Image:
    """
    Repeat the last line of the content down to the bottom of the image.
    """
    if bottom < image.height:
        line = image.crop((0, bottom - 1, image.width, bottom))
        image.paste(line.resize((image.width, image.height - bottom)), (0, bottom))
    return image


def transform_image(image: Image.Image, zoom: float, x: float, y: float) -> Image.Image:
    """
    Zoom on the head and move the image, in proportion of its size.
    """
    width, height = image.size
    center_x, center_y = width / 2, HEAD_TOP * height + HEAD_HEIGHT * height / 2
    return image.transform(
        image.size, Image.Transform.AFFINE, (
            1 / zoom, 0, center_x - (center_x + x * width) / zoom,
            0, 1 / zoom, center_y - (center_y + y * height) / zoom),
        Image.Resampling.BICUBIC, fillcolor=image.getpixel((1, 1)))


def find_alignment(reference: Image.Image, image: Image.Image) -> tuple[float, float, float]:
    """
    Find how to move an image to put the head at the same place as in the reference.

    The model often moves back a little when the arms are visible, for example if they are crossed.

    Parameters
    ----------
    reference : Image.Image
        Reference of the character, on a plain background.
    image : Image.Image
        Expression of the same character.

    Returns
    -------
    tuple[float, float, float]
        Zoom, horizontal and vertical movements.
    """
    size = (ALIGNMENT_SIZE, ALIGNMENT_SIZE)
    small_reference, small_image = (
        element.convert("RGB").resize(size, Image.Resampling.BOX)
        for element in (reference, image))
    # The background counts less than the character, and the body does not count
    background = Image.new("RGB", size, small_reference.getpixel((1, 1)))
    mask = ImageChops.difference(small_reference, background).convert("L").point(
        lambda value: 255 if value > 12 else 40)
    mask.paste(0, (0, round(ALIGNMENT_HEAD * size[1]), *size))

    def get_difference(alignment: tuple[float, float, float]) -> float:
        moved = transform_image(small_image, *alignment)
        return sum(ImageStat.Stat(ImageChops.difference(small_reference, moved), mask).mean)

    best = (1., 0., 0.)
    best_difference = get_difference(best)
    for zoom_step, move_step in ((0.04, 0.03), (0.02, 0.015), (0.01, 0.008), (0.005, 0.004)):
        is_improved = True
        while is_improved:
            is_improved = False
            zoom, x, y = best
            for i, j, k in itertools.product((-1, 0, 1), repeat=3):
                candidate = (zoom + i * zoom_step, x + j * move_step, y + k * move_step)
                if not ALIGNMENT_ZOOMS[0] <= candidate[0] <= ALIGNMENT_ZOOMS[1]:
                    continue
                difference = get_difference(candidate)
                if difference < best_difference - 1e-6:
                    best, best_difference, is_improved = candidate, difference, True
    return best


def align_image(
        reference: Image.Image, image: Image.Image, has_pose: bool = False) -> Image.Image:
    """
    Put the head at the same place and at the same size as in the reference.

    If the head has a different pose, only the zoom is corrected, to not move the shoulders.
    """
    zoom, x, y = find_alignment(reference, image)
    if has_pose:
        if abs(zoom - 1) <= POSE_TOLERANCE:
            return image
        x = 0
    result = transform_image(image, zoom, x, y)
    center_y = (HEAD_TOP + HEAD_HEIGHT / 2) * image.height
    bottom = int(center_y + y * image.height + (image.height - center_y) * zoom) - 2
    return extend_bottom(result, bottom)

##############
### Places ###
##############


def get_zooms() -> dict[str, dict]:
    """
    Get the points on which the user has centred the zooms, with the variant of the place.
    """
    path = OUTPUT_FOLDER / "zooms.json"
    zooms = load_json(path) if path.exists() else {}
    return {name: zoom for name, zoom in zooms.items() if isinstance(zoom, dict)}


def find_black_object(image: Image.Image) -> list[float] | None:
    """
    Find the centre of the biggest black object in the middle of a place, such as a telephone.

    Parameters
    ----------
    image : Image.Image
        Image of the place.

    Returns
    -------
    list[float] | None
        Centre of the object in proportion of the image, or None if there is not any.
    """
    width = DETECTION_WIDTH
    height = round(width * image.height / image.width)
    channels = image.convert("RGB").resize((width, height), Image.Resampling.BOX).split()
    brightest = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
    remaining = {
        (x, y) for x in range(width)
        for y in range(round(DETECTION_AREA[0] * height), round(DETECTION_AREA[1] * height))
        if brightest.getpixel((x, y)) < BLACK_LEVEL}
    largest: list[tuple[int, int]] = []
    while remaining:
        group, waiting = [], [remaining.pop()]
        while waiting:
            x, y = waiting.pop()
            group.append((x, y))
            neighbours = remaining & {
                (x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
            remaining -= neighbours
            waiting += neighbours
        largest = max(largest, group, key=len)
    if len(largest) < MIN_OBJECT_PIXELS:
        return None
    return [
        (min(values) + max(values) + 1) / 2 / size
        for values, size in zip(zip(*largest), (width, height))]


def create_zoom(path: Path, image: dict, width: float) -> Path:
    """
    Cut a part of a place, whose centre will be in the upper half of the result.

    The centre is the point chosen by the user for this variant of the place, or else the black
    object found in it.

    Parameters
    ----------
    path : Path
        Image of the place.
    image : dict
        Description of the image to create.
    width : float
        Width of the part, in proportion of the place.

    Returns
    -------
    Path
        Part of the place, which is not enlarged yet.
    """
    zoom = get_zooms().get(image["name"], {})
    with Image.open(path) as place:
        place = place.convert("RGB")
        x, y = zoom["point"] if zoom.get("variant") == int(path.stem) \
            else find_black_object(place) or image["center"]
        left = min(max(x - width / 2, 0), 1 - width)
        top = min(max(y - ZOOM_CENTER * width, 0), 1 - width)
        result = place.crop((
            round(left * place.width), round(top * place.height),
            round((left + width) * place.width), round((top + width) * place.height)))
    result_path = OUTPUT_FOLDER / "bases" / f"{Path(image['name']).stem}_zoom.png"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(result_path)
    return result_path


##################
### Generation ###
##################


def get_reference_paths(image: dict) -> list[Path]:
    """
    Get the images modified to create the given one.
    """
    if image["kind"] == "reference":
        path = OUTPUT_FOLDER / "bases" / f"{Path(image['original']['file']).stem}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        create_base(image["original"]).save(path)
        return [path]
    list_paths = []
    for character_id in image["references"]:
        path = get_chosen_variant(
            get_character_name(character_id, use_retouch=image["kind"] != "retouch"))
        if path is None:
            raise SystemExit(
                "Generate the reference first: generate "
                f'"{get_character_name(character_id, use_retouch=False)}"')
        list_paths.append(path)
    return list_paths


def generate_images(
        comfy: ComfyUI, images: dict[str, dict], number_variants: int, batch_size: int,
        first_number: int = 1) -> None:
    """
    Generate the missing variants of the images, then remove their background if needed.

    Parameters
    ----------
    comfy : ComfyUI
        Client of ComfyUI.
    images : dict[str, dict]
        Images to generate.
    number_variants : int
        Number of variants wanted for each image. Those already generated are kept.
    batch_size : int
        Maximum number of variants generated at the same time.
    first_number : int, optional (default is 1)
        Number of the first variant to generate, to ignore the previous ones.
    """
    # The images made by the same model are generated together, to load it only once
    ordered = sorted(
        ((name, image) for name, image in images.items() if image["kind"] not in DERIVED_KINDS),
        key=lambda item: item[1]["kind"] in EDIT_KINDS)
    list_cutouts: list[Path] = []

    # Check the references before launching a long generation
    for name, image in ordered:
        if any(
                get_character_name(reference, use_retouch=False) not in images
                for reference in image.get("references", [])):
            get_reference_paths(image)

    for index, (name, image) in enumerate(ordered):
        folder = OUTPUT_FOLDER / "variants" / name
        folder.mkdir(parents=True, exist_ok=True)
        strengths = image.get("strengths", [])
        # With several strengths, there is one variant for each, with the same seed
        is_comparison = len(strengths) > 1
        list_paths = [
            folder / f"{number}.png"
            for number in range(
                first_number, (len(strengths) if is_comparison else number_variants) + 1)]
        missing = [path for path in list_paths if not path.exists()]
        alternatives = image.get("alternatives", [])
        # The variants made by the same model are generated together, to load it only once
        if not is_comparison and alternatives != []:
            missing.sort(key=lambda path: (int(path.stem) - 1) % len(alternatives))
        step = 1 if is_comparison or len(alternatives) > 1 or image["kind"] == "zoom" \
            else batch_size
        for position in range(0, len(missing), step):
            batch = missing[position:position + step]
            start = time.time()
            number = int(batch[0].stem)
            # The same variant of all the expressions of a character shares its seed, to look alike
            seed_name = str(Path(name).parent) if image["kind"] == "expression" else name
            seed = get_seed(Path(seed_name).as_posix(), 1 if is_comparison else number)
            if image["kind"] in PASS_KINDS:
                # The different versions of the canteen must be drawn again in the same way
                seed = get_seed(
                    f"passes/{Path(name).stem.split('_')[0]}",
                    (number - 1) // len(alternatives) + 1)
            if len(alternatives) > 1 and not is_comparison:
                # The variants use the descriptions in turn
                image = {**image, **alternatives[(number - 1) % len(alternatives)]}
            if strengths != []:
                image = {**image, "strength": strengths[number - 1 if is_comparison else 0]}
            workflow = {}
            if image["kind"] in PASS_KINDS:
                results = [draw_again(comfy, image, seed)]
            elif image["kind"] == "zoom":
                # A place is enlarged without drawing it again, to keep exactly its style
                width = image["widths"][(number - 1) % len(image["widths"])]
                workflow = load_json(WORKFLOWS_FOLDER / "upscale_image.json")
                set_input(workflow, "Image", image=comfy.upload(
                    create_zoom(get_reference_paths(image)[0], image, width)))
            elif image["kind"] in EDIT_KINDS:
                list_files = [comfy.upload(path) for path in get_reference_paths(image)]
                workflow = prepare_edit_workflow(image, seed, list_files, len(batch))
            else:
                workflow = prepare_text_workflow(image, seed, len(batch))
            if workflow != {}:
                results = comfy.run(workflow)
            for path, result in zip(batch, results):
                result = result.convert("RGB")
                if image["kind"] in ("retouch", "expression"):
                    with Image.open(get_reference_paths(image)[0]) as reference:
                        result = align_image(
                            reference, result, has_pose=image.get("has_pose", False))
                if image.get("kept_top", 0) > 0:
                    with Image.open(get_reference_paths(image)[0]) as original:
                        result = keep_top(original, result, image["kept_top"])
                if image["kind"] == "zoom":
                    result = ImageOps.fit(
                        result, GENERATION_SIZE["zoom"], Image.Resampling.LANCZOS)
                model = MODEL_NAMES.get(
                    image["kind"], "FLUX" if image["kind"] in EDIT_KINDS else "Z-Image")
                if image["kind"] in PASS_KINDS and not image["denoise"]:
                    model = ""
                # The label tells which description is compared
                save_png(
                    path, result,
                    model=", ".join(text for text in (model, image.get("label", "")) if text != ""))
            print(
                f"[{index + 1}/{len(ordered)}] {name}: {len(batch)} variants, "
                f"{(time.time() - start) / len(batch):.0f} s per image", flush=True)
        if image["kind"] in TRANSPARENT_KINDS:
            list_cutouts += [path for path in list_paths if not get_cutout_path(path).exists()]

    for path in list_cutouts:
        workflow = load_json(WORKFLOWS_FOLDER / "remove_background.json")
        set_input(workflow, "Image", image=comfy.upload(path))
        save_png(get_cutout_path(path), comfy.run(workflow)[0].convert("RGBA"))
    print("Done. Look at the variants with the command sheet.")

##################
### Processing ###
##################


def crop_empty_borders(image: Image.Image) -> Image.Image:
    # The nearly transparent pixels are ignored
    box = image.getchannel("A").point(lambda value: 255 if value > 20 else 0).getbbox()
    return image if box is None else image.crop(box)


def center_image(image: Image.Image, size: tuple[int, int], ratio: float = 1) -> Image.Image:
    """
    Put an image in the centre of a transparent one, filling the given part of it.
    """
    content = ImageOps.contain(
        image, (round(size[0] * ratio), round(size[1] * ratio)), Image.Resampling.LANCZOS)
    result = Image.new("RGBA", size, (0, 0, 0, 0))
    result.paste(content, ((size[0] - content.width) // 2, (size[1] - content.height) // 2))
    return result


def clean_cutout(image: Image.Image) -> Image.Image:
    """
    Remove the light halo left by the background around a character.
    """
    image = image.convert("RGBA")
    alpha = image.getchannel("A").filter(ImageFilter.MinFilter(3))
    image.putalpha(alpha.point(lambda value: max(0, min(255, round((value - 20) * 255 / 215)))))
    return image


def process_icon(image: Image.Image, description: dict) -> Image.Image:
    """
    Convert a white drawing on a black background to a transparent icon.
    """
    low, high = ICON_LEVELS
    alpha = image.convert("L").point(
        lambda value: max(0, min(255, round((value - low) * 255 / (high - low)))))
    icon = Image.new("RGBA", image.size, description.get("color", "#FFFFFF"))
    icon.putalpha(alpha)
    icon = crop_empty_borders(icon)
    if "outline" not in description:
        return center_image(icon, GAME_SIZE["icon"])
    icon = center_image(icon, GAME_SIZE["icon"], ratio=0.94)
    background = Image.new("RGBA", icon.size, description["outline"])
    background.putalpha(icon.getchannel("A").filter(ImageFilter.MaxFilter(25)))
    return Image.alpha_composite(background, icon)


def process_image(variant: Path, description: dict) -> Image.Image:
    """
    Convert a generated image to the format expected by the game.

    Parameters
    ----------
    variant : Path
        Path of the generated image.
    description : dict
        Description of the image.

    Returns
    -------
    Image.Image
        Image ready to be saved in the resources.
    """
    kind = description["kind"]
    size = GAME_SIZE[kind]
    original = variant
    if kind in TRANSPARENT_KINDS or kind == "neutral":
        variant = get_cutout_path(variant)
    image = Image.open(variant)

    if kind == "icon":
        return process_icon(image, description)
    if kind in ("expression", "neutral"):
        # All the expressions keep the same framing, so that the character does not move
        cutout = clean_cutout(image)
        if "hair_bottom" in description:
            from cutouts import find_background, remove_gaps  # pylint: disable=import-outside-toplevel

            with Image.open(original) as portrait:
                cutout = remove_gaps(
                    cutout, find_background(portrait), description["hair_bottom"])
        return cutout.resize(size, Image.Resampling.LANCZOS)
    if kind == "full_body":
        body = ImageOps.contain(crop_empty_borders(clean_cutout(image)), size)
        result = Image.new("RGBA", size, (0, 0, 0, 0))
        result.paste(body, ((size[0] - body.width) // 2, size[1] - body.height))
        return result
    if kind == "frame":
        inner_size = size[0] - 2 * FRAME_BORDER
        portrait = ImageOps.fit(image.convert("RGB"), (inner_size, inner_size))
        return ImageOps.expand(portrait, FRAME_BORDER, description["color"])
    return ImageOps.fit(image.convert("RGB"), size, Image.Resampling.LANCZOS)


def compose_image(name: str, folder: Path) -> Image.Image:
    """
    Create an image from others already installed.

    Parameters
    ----------
    name : str
        Path of the image to create.
    folder : Path
        Folder of the images of the game.

    Returns
    -------
    Image.Image
        Image ready to be saved.
    """
    if name == "opening.jpg":
        poster_path = folder / "title" / "illustration.jpg"
        if poster_path.exists():
            # The same image as the title screen, which has a dark sky at the top
            image = ImageOps.fit(
                Image.open(poster_path).convert("RGB"), GAME_SIZE["background"])
            center = (image.width // 2, round(0.14 * image.height))
        else:
            image = Image.open(folder / "backgrounds" / "stadium.jpg").convert("RGB")
            image = ImageOps.fit(image, GAME_SIZE["background"])
            olympe = Image.open(folder / "characters" / "full_olympe.png").convert("RGBA")
            olympe = ImageOps.contain(olympe, (image.width, round(0.55 * image.height)))
            image.paste(
                olympe, (-round(0.12 * olympe.width), image.height - olympe.height), olympe)
            center = (image.width // 2, round(0.32 * image.height))
        draw = ImageDraw.Draw(image, "RGBA")
        draw.rectangle(
            (center[0] - 420, center[1] - 110, center[0] + 420, center[1] + 110),
            fill=(10, 20, 40, 215))
        draw.text(
            center, "Loading...", font=ImageFont.truetype(str(FONT_PATH), 120),
            fill="white", anchor="mm")
        return image

    raise ValueError(f"Unknown composed image: {name}")


def install_images(
        images: dict[str, dict], folder: Path = IMAGES_FOLDER,
        report: Callable[[int, int], None] | None = None,
        problems: list[str] | None = None) -> list[str]:
    """
    Convert the chosen variants and put them in the game, after a copy of the old images.

    Parameters
    ----------
    images : dict[str, dict]
        Images to install. Those which are not generated yet are ignored.
    folder : Path, optional (default is the folder of the images of the game)
        Folder in which to save the images.
    report : Callable[[int, int], None] | None, optional (default is None)
        Function called before each image, with the number of images done and the total.
    problems : list[str] | None, optional (default is None)
        List completed with the images which cannot be installed. Without it, the first problem
        stops the installation.

    Returns
    -------
    list[str]
        Names of the images installed.
    """
    backup_folder = OUTPUT_FOLDER / "backup"
    list_installed: list[str] = []
    needs = {
        "opening.jpg": [
            "backgrounds/stadium.jpg", "characters/full_olympe.png", "title/illustration.jpg"]
    }
    for index, (name, description) in enumerate(images.items()):
        if report is not None:
            report(index, len(images))
        if description["kind"] in ("reference", "retouch", *PASS_KINDS):
            continue
        if description["kind"] == "compose":
            if not any(need in list_installed for need in needs[name]):
                continue
            image = compose_image(name, folder)
        else:
            try:
                variant = get_final_variant(
                    get_character_name(description["references"][0])
                    if description["kind"] == "neutral" else name)
                if variant is None:
                    continue
                image = process_image(variant, description)
                # The file is completely read here, to find if it is damaged
                image.load()
            except (OSError, ValueError) as error:
                if problems is None:
                    raise
                problems.append(f"{name} : {error}")
                continue

        path = folder / name
        # Only the images of before the first installation are kept
        if path.exists() and not (backup_folder / name).exists():
            (backup_folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup_folder / name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".jpg":
            image.convert("RGB").save(path, quality=JPG_QUALITY, optimize=True)
        else:
            image.save(path, optimize=True)
        list_installed.append(name)
    return list_installed


def create_sheet(images: dict[str, dict], path: Path) -> None:
    """
    Create images showing all the variants, one line for each image.

    The lines are put in two columns if possible, and in several files, to keep them readable.
    """
    cell, legend, max_rows = 260, 24, 7
    rows = [(name, get_variants(name)) for name in images]
    rows = [(name, variants) for name, variants in rows if variants != []]
    if rows == []:
        raise SystemExit("These images are not generated yet.")
    font = ImageFont.truetype(str(FONT_PATH), 16)
    number_cells = max(2, max(len(variants) for _, variants in rows))
    number_columns = 2 if number_cells <= 4 and len(rows) > max_rows else 1
    page_size = max_rows * number_columns

    path.parent.mkdir(parents=True, exist_ok=True)
    for old_path in path.parent.glob(f"{path.stem}_[0-9]*.png"):
        old_path.unlink()
    for page, start in enumerate(range(0, len(rows), page_size)):
        page_rows = rows[start:start + page_size]
        sheet = Image.new("RGB", (
            cell * number_cells * number_columns,
            (cell + legend) * min(max_rows, len(page_rows))), "#2B3245")
        draw = ImageDraw.Draw(sheet)
        for row, (name, variants) in enumerate(page_rows):
            left = row // max_rows * number_cells * cell
            y = row % max_rows * (cell + legend)
            chosen = get_chosen_variant(name)
            draw.text((left + 6, y + 3), name, font=font, fill="white")
            for column, variant in enumerate(variants):
                x = left + column * cell
                source = get_cutout_path(variant)
                image = Image.open(source if source.exists() else variant).convert("RGBA")
                image.thumbnail((cell - 8, cell - 8))
                sheet.paste(image, (x + 4, y + legend), image)
                draw.text(
                    (x + 10, y + legend + 4), variant.stem, font=font,
                    fill="#F8C24E" if variant == chosen else "white",
                    stroke_width=2, stroke_fill="black")
        page_path = path if page == 0 else path.with_name(f"{path.stem}_{page + 1}.png")
        sheet.save(page_path)
        print(f"Sheet saved in {page_path}")


def print_models(path: Path = FOLDER / "models.json") -> None:
    """
    Print the models to download and their folder in ComfyUI.
    """
    models = load_json(path)
    for model in models:
        print(f"models/{model['file']}  ({model['size_gb']} GB, {model['license']})")
        print(f"    {model['url']}")
    print(f"Total: {sum(model['size_gb'] for model in models):.0f} GB")


def download_models(comfy_folder: Path, models_path: Path = FOLDER / "models.json") -> None:
    """
    Download the missing models in the folder of ComfyUI.
    """
    if not (comfy_folder / "models").is_dir():
        raise SystemExit(f"There is no folder models in {comfy_folder}.")
    for model in load_json(models_path):
        path = comfy_folder / "models" / model["file"]
        if path.exists():
            print(f"Already there: {model['file']}")
            continue
        print(f"Download of {model['file']} ({model['size_gb']} GB)...", flush=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_name(path.name + ".part")
        with urllib.request.urlopen(model["url"]) as response, open(temporary_path, "wb") as file:
            shutil.copyfileobj(response, file, length=2**22)
            expected_size = int(response.headers.get("Content-Length") or 0)
        if expected_size and temporary_path.stat().st_size != expected_size:
            raise SystemExit("The download was interrupted, launch the command again.")
        temporary_path.rename(path)

#################
### Execution ###
#################


def get_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    parser.add_argument("--server", default=DEFAULT_SERVER, help="address of ComfyUI")
    commands = parser.add_subparsers(dest="command", required=True)

    models = commands.add_parser("models", help="show or download the models")
    models.add_argument("--download", type=Path, metavar="COMFYUI_FOLDER")
    commands.add_parser("check", help="check the models and the nodes installed in ComfyUI")

    for command, help_text in (
            ("list", "show the images and their prompts"),
            ("generate", "generate the images"),
            ("sheet", "show all the variants in one image"),
            ("install", "put the chosen variants in the game")):
        command_parser = commands.add_parser(command, help=help_text)
        command_parser.add_argument(
            "patterns", nargs="*", help='for example "characters/olympe/*", all by default')
        command_parser.add_argument(
            "--all", action="store_true", help="also use the optional images")
        if command == "generate":
            command_parser.add_argument("--variants", type=int, default=4)
            command_parser.add_argument(
                "--batch", type=int, default=4, help="variants generated at the same time")
            command_parser.add_argument(
                "--strength", type=float, nargs="+", default=[],
                help="intensity of the expressions, from 0 (neutral) to 1 (without limit). "
                "With several values, the variant 1 uses the first one, etc.")
            command_parser.add_argument(
                "--redo", action="store_true", help="remove the existing variants before")
            command_parser.add_argument(
                "--keep-chosen", action="store_true",
                help="do not touch the images for which a variant was chosen")

    choose = commands.add_parser("choose", help="choose the variants of one or several images")
    choose.add_argument(
        "choices", nargs="+", metavar="NAME NUMBER",
        help="for example references/olympe 3 references/phil 1")
    return parser.parse_args()


def main() -> None:
    arguments = get_arguments()
    comfy = ComfyUI(server=arguments.server)

    if arguments.command == "models":
        if arguments.download is None:
            print_models()
        else:
            download_models(comfy_folder=arguments.download)
        return
    if arguments.command == "check":
        missing = comfy.get_missing_elements()
        print("Missing:\n- " + "\n- ".join(missing) if missing else "Everything is ready.")
        return
    if arguments.command == "choose":
        names, numbers = arguments.choices[::2], arguments.choices[1::2]
        if len(names) != len(numbers) or not all(number.isdigit() for number in numbers):
            raise SystemExit("Give a number after each name.")
        for name, number in zip(names, numbers):
            choose_variant(name=name, number=int(number))
        return

    images = select_images(patterns=arguments.patterns, use_optional=arguments.all)
    if arguments.command == "list":
        for name, image in images.items():
            print(f"{name} [{image['kind']}]\n    {image['prompt']}")
        print(f"{len(images)} images")
    elif arguments.command == "generate":
        if arguments.strength != []:
            images = {
                name: {**image, "strengths": arguments.strength}
                for name, image in images.items() if image["kind"] == "expression"}
            if images == {}:
                raise SystemExit("The option strength is only for the expressions.")
        if arguments.keep_chosen:
            choices = get_choices()
            images = {name: image for name, image in images.items() if name not in choices}
        if arguments.redo:
            if arguments.patterns == []:
                raise SystemExit("Give the names of the images to generate again.")
            remove_variants(images)
        generate_images(
            comfy=comfy, images=images, number_variants=arguments.variants,
            batch_size=arguments.batch)
    elif arguments.command == "sheet":
        create_sheet(images=images, path=OUTPUT_FOLDER / "sheet.png")
    elif arguments.command == "install":
        list_installed = install_images(images=images)
        print(f"{len(list_installed)} images installed: " + ", ".join(list_installed))


if __name__ == "__main__":
    main()
