"""
Animate the backgrounds of the dialogs with ComfyUI, in videos which can be looped.

Usage, from the root folder of the project, with ComfyUI opened:
    python design/video_generation/generate_videos.py models --download "PATH/TO/ComfyUI"
    python design/video_generation/generate_videos.py check
    python design/video_generation/generate_videos.py generate office president_speech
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


def get_source(name: str) -> Path:
    """
    Get the image to animate: the variant chosen with the image kit, or the image of the game.

    Parameters
    ----------
    name : str
        Name of the background, without its extension.

    Returns
    -------
    Path
        Path of the image.
    """
    variant = kit.get_chosen_variant(f"backgrounds/{name}.jpg")
    if variant is not None:
        return variant
    path = kit.IMAGES_FOLDER / "backgrounds" / f"{name}.jpg"
    if not path.exists():
        raise SystemExit(
            f"There is no image for {name} yet. Create it first with:\n"
            f'    python design/image_generation/generate_images.py generate "backgrounds/{name}.jpg"')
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


def write_preview(folder: Path) -> Path:
    """
    Write a page playing all the videos in a loop, behind a false dialog panel.
    """
    path = folder / "preview.html"
    videos = [PREVIEW_VIDEO.format(name=video.name) for video in sorted(folder.glob("*.mp4"))]
    path.write_text(PREVIEW_PAGE.format(videos="\n".join(videos)), encoding="utf-8")
    return path


def generate_videos(
        comfy: "VideoComfyUI",
        names: list[str],
        size: tuple[int, int],
        number_variants: int,
        folder: Path = OUTPUT_FOLDER) -> None:
    """
    Create the missing variants of the videos.
    """
    prompts = kit.load_json(PROMPTS_PATH)
    unknown = [name for name in names if name not in prompts["backgrounds"]]
    if unknown:
        raise SystemExit(
            f"No description for {', '.join(unknown)} in prompts.json. "
            f"Available: {', '.join(prompts['backgrounds'])}")
    for name in names:
        image_name = comfy.upload(prepare_image(get_source(name), size, folder / "sources"))
        prompt = f"{prompts['backgrounds'][name]} {prompts['style']}"
        for number in range(1, number_variants + 1):
            path = folder / f"{name}_{size[0]}_{number}.mp4"
            if path.exists():
                continue
            print(f"{path.name}...", flush=True)
            workflow = prepare_workflow(image_name, prompt, size, kit.get_seed(name, number))
            path.write_bytes(comfy.run(workflow))
            write_preview(folder)
    print(f"Open {write_preview(folder)} to see them in a loop.")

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
    generate.add_argument("names", nargs="+", help="backgrounds described in prompts.json")
    generate.add_argument("--variants", type=int, default=2)
    generate.add_argument("--size", choices=list(SIZES), default="fast")
    return parser.parse_args()


def main() -> None:
    arguments = get_arguments()
    if arguments.command == "models":
        if arguments.download is None:
            kit.print_models(MODELS_PATH)
        else:
            kit.download_models(arguments.download, MODELS_PATH)
        return
    comfy = VideoComfyUI(arguments.server)
    if arguments.command == "check":
        missing = comfy.get_missing_elements(WORKFLOW_PATH.parent)
        print("\n".join(f"Missing: {element}" for element in missing) or "Everything is ready.")
        return
    generate_videos(comfy, arguments.names, SIZES[arguments.size], arguments.variants)


if __name__ == "__main__":
    main()
