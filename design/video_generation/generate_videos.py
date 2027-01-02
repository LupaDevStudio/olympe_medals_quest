"""
Animate the backgrounds of the dialogs with ComfyUI, in videos which can be looped.

Usage, from the root folder of the project, with ComfyUI opened:
    python design/video_generation/generate_videos.py models --download "PATH/TO/ComfyUI"
    python design/video_generation/generate_videos.py check
    python design/video_generation/generate_videos.py generate office president_speech
    python design/video_generation/generate_videos.py choose office 2
"""

###############
### Imports ###
###############

### Python imports ###

import argparse
import sys
import urllib.parse
from pathlib import Path

### Dependencies ###

from PIL import (
    Image,
    ImageOps
)

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "image_generation"))
import generate_images as kit

#################
### Constants ###
#################

FOLDER = Path(__file__).resolve().parent
OUTPUT_FOLDER = FOLDER / "output"
WORKFLOW_PATH = FOLDER / "workflows" / "animate_background.json"
MODELS_PATH = FOLDER / "models.json"
PROMPTS_PATH = FOLDER / "prompts.json"

# Sizes supported by the model, for a vertical screen
SIZES = {"fast": (480, 832), "sharp": (720, 1280)}

PREVIEW_PAGE = """<!DOCTYPE html>
<meta charset="utf-8">
<title>Décors animés</title>
<style>
body {{ background: #0c1c2c; color: white; font-family: sans-serif; display: flex; flex-wrap: wrap; gap: 24px }}
figure {{ margin: 0; position: relative }}
video {{ width: 300px; border-radius: 16px; display: block }}
div {{ position: absolute; left: 9px; top: 360px; width: 282px; height: 130px; border-radius: 12px; background: #0c1c2ce6 }}
</style>
{videos}
"""
PREVIEW_VIDEO = (
    '<figure><video src="{name}" autoplay loop muted playsinline></video><div></div>'
    "<figcaption>{name}</figcaption></figure>")

#################
### Functions ###
#################


def get_image_name(name: str) -> str:
    """
    Get the name in the image kit of the image to animate, a background by default.
    """
    return kit.load_json(PROMPTS_PATH)["images"].get(name, f"backgrounds/{name}.jpg")


def get_variants(name: str) -> dict[int, Path]:
    """
    Get the videos of an image, with their number. The name of the files also gives the width.
    """
    videos = {
        int(path.stem.split("_")[0]): path for path in (OUTPUT_FOLDER / name).glob("*_*.mp4")
        if path.stem.replace("_", "").isdigit()}
    return dict(sorted(videos.items()))


def get_size_name(path: Path) -> str:
    """
    Get the name of the size of a video: fast or sharp.
    """
    width = int(path.stem.split("_")[1])
    return next((name for name, size in SIZES.items() if size[0] == width), str(width))


def get_choices() -> dict[str, int]:
    path = OUTPUT_FOLDER / "choices.json"
    return kit.load_json(path) if path.exists() else {}


def choose_variant(name: str, number: int | None) -> None:
    """
    Save the best video of an image, or cancel the choice without any number.
    """
    choices = {key: value for key, value in get_choices().items() if key != name}
    if number is not None:
        if number not in get_variants(name):
            raise SystemExit(f"The variant {number} of {name} does not exist.")
        choices[name] = number
    kit.save_json(OUTPUT_FOLDER / "choices.json", choices)


def get_source(name: str) -> Path:
    """
    Get the image to animate: the variant chosen with the image kit, or the image of the game.

    Parameters
    ----------
    name : str
        Name of the video.

    Returns
    -------
    Path
        Path of the image.
    """
    image_name = get_image_name(name)
    variant = kit.get_chosen_variant(image_name)
    if variant is not None:
        return variant
    path = kit.IMAGES_FOLDER / image_name
    if not path.exists():
        raise SystemExit(
            f"There is no image for {name} yet. Create it first with:\n"
            f'    python design/image_generation/generate_images.py generate "{image_name}"')
    return path


def prepare_image(path: Path, size: tuple[int, int], folder: Path) -> Path:
    """
    Crop an image like on the screen of a phone, and save it for ComfyUI.
    """
    folder.mkdir(parents=True, exist_ok=True)
    new_path = folder / f"{path.stem}_{size[0]}.png"
    with Image.open(path) as image:
        ImageOps.fit(image.convert("RGB"), size, Image.Resampling.LANCZOS).save(new_path)
    return new_path


def prepare_workflow(
        image_name: str,
        prompt: str,
        size: tuple[int, int],
        seed: int) -> dict:
    """
    Prepare the workflow animating an image.

    Parameters
    ----------
    image_name : str
        Name of the image in ComfyUI. It is the first and the last image of the video.
    prompt : str
        Description of the movements.
    size : tuple[int, int]
        Width and height of the video.
    seed : int
        Seed of the variant.

    Returns
    -------
    dict
        Workflow to send to ComfyUI.
    """
    workflow = kit.load_json(WORKFLOW_PATH)
    kit.set_input(workflow, "Background", image=image_name)
    kit.set_input(workflow, "Movements", text=prompt)
    kit.set_input(workflow, "First and last images", width=size[0], height=size[1])
    kit.set_input(workflow, "Sampler (movements)", noise_seed=seed)
    return workflow


def write_preview() -> Path:
    """
    Write a page playing all the videos in a loop, behind a false dialog panel.
    """
    path = OUTPUT_FOLDER / "preview.html"
    videos = [
        PREVIEW_VIDEO.format(name=video.relative_to(OUTPUT_FOLDER).as_posix())
        for name in kit.load_json(PROMPTS_PATH)["movements"] for video in get_variants(name).values()]
    path.write_text(PREVIEW_PAGE.format(videos="\n".join(videos)), encoding="utf-8")
    return path


def generate_videos(
        comfy: "VideoComfyUI",
        names: list[str],
        size: tuple[int, int],
        number_variants: int) -> None:
    """
    Create the missing variants of the videos with this size.

    Two videos of an image never have the same number, whatever their size.
    """
    prompts = kit.load_json(PROMPTS_PATH)
    unknown = [name for name in names if name not in prompts["movements"]]
    if unknown:
        raise SystemExit(
            f"No description for {', '.join(unknown)} in prompts.json. "
            f"Available: {', '.join(prompts['movements'])}")
    for name in names:
        variants = get_variants(name)
        number_existing = sum(path.stem.endswith(f"_{size[0]}") for path in variants.values())
        last_number = max(variants, default=0)
        if number_existing >= number_variants:
            continue
        source = prepare_image(get_source(name), size, OUTPUT_FOLDER / "sources" / name)
        image_name = comfy.upload(source)
        prompt = f"{prompts['movements'][name]} {prompts['style']}"
        for index in range(1, number_variants - number_existing + 1):
            number = last_number + index
            path = OUTPUT_FOLDER / name / f"{number}_{size[0]}.mp4"
            print(f"{name} {path.stem}...", flush=True)
            workflow = prepare_workflow(image_name, prompt, size, kit.get_seed(name, number))
            kit.save_bytes(path, comfy.run(workflow))
            write_preview()
    print(f"Open {write_preview()} to see them in a loop.")

###############
### Classes ###
###############


class VideoComfyUI(kit.ComfyUI):
    """
    Client of ComfyUI which reads a video instead of images.
    """

    def read_result(self, result: dict) -> bytes:
        """
        Download the video saved by a workflow.
        """
        for output in result.get("outputs", {}).values():
            for file in output.get("images", []) + output.get("video", []):
                if file["filename"].endswith(".mp4"):
                    return self.request("/view?" + urllib.parse.urlencode(file))
        # Display the error of ComfyUI
        super().read_result({**result, "outputs": {}})
        raise SystemExit("ComfyUI did not return any video.")

#################
### Execution ###
#################


def get_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.strip().split("\n", maxsplit=1)[0])
    parser.add_argument("--server", default=kit.DEFAULT_SERVER, help="address of ComfyUI")
    commands = parser.add_subparsers(dest="command", required=True)
    models = commands.add_parser("models", help="show or download the models")
    models.add_argument("--download", type=Path, metavar="COMFYUI_FOLDER")
    commands.add_parser("check", help="check the models and the nodes installed in ComfyUI")
    generate = commands.add_parser("generate", help="animate some backgrounds")
    generate.add_argument("names", nargs="+", help="images described in prompts.json")
    generate.add_argument("--variants", type=int, default=2)
    generate.add_argument("--size", choices=list(SIZES), default="fast")
    choose = commands.add_parser("choose", help="choose the best video of an image")
    choose.add_argument("name")
    choose.add_argument("number", type=int)
    return parser.parse_args()


def main() -> None:
    arguments = get_arguments()
    if arguments.command == "models":
        if arguments.download is None:
            kit.print_models(MODELS_PATH)
        else:
            kit.download_models(arguments.download, MODELS_PATH)
        return
    if arguments.command == "choose":
        choose_variant(arguments.name, arguments.number)
        return
    comfy = VideoComfyUI(arguments.server)
    if arguments.command == "check":
        missing = comfy.get_missing_elements(WORKFLOW_PATH.parent)
        print("\n".join(f"Missing: {element}" for element in missing) or "Everything is ready.")
        return
    generate_videos(comfy, arguments.names, SIZES[arguments.size], arguments.variants)


if __name__ == "__main__":
    main()
