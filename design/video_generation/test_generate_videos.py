"""
Check the workflow animating the backgrounds, without ComfyUI.

Launch it from the root folder with `python -m unittest design/video_generation/test_generate_videos.py`.
"""

###############
### Imports ###
###############

### Python imports ###

import sys
import tempfile
import unittest
from pathlib import Path

### Dependencies ###

from PIL import Image

### Local imports ###

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_videos as videos

###############
### Classes ###
###############


class FakeComfyUI(videos.VideoComfyUI):
    """
    Server which answers with a false video, and keeps the workflows received.
    """

    def __init__(self) -> None:
        super().__init__("http://localhost")
        self.workflows: list[dict] = []

    def request(self, path: str, data: bytes | None = None, content_type: str = "") -> bytes:
        if path == "/upload/image":
            return b'{"name": "source.png"}'
        if path == "/prompt":
            self.workflows.append(videos.kit.json.loads(data)["prompt"])
            return b'{"prompt_id": "a"}'
        if path.startswith("/history"):
            return b'{"a": {"outputs": {"1": {"images": [{"filename": "a.mp4", "type": "output"}]}}}}'
        return b"video"


class VideosTest(unittest.TestCase):

    def test_links_and_models(self) -> None:
        workflow = videos.kit.load_json(videos.WORKFLOW_PATH)
        for node in workflow.values():
            for value in node["inputs"].values():
                if isinstance(value, list):
                    self.assertIn(value[0], workflow)
        used = {
            value for node in workflow.values() for value in node["inputs"].values()
            if str(value).endswith(".safetensors")}
        models = videos.kit.load_json(videos.MODELS_PATH)
        self.assertEqual(used, {Path(model["file"]).name for model in models})

    def test_video_is_a_loop(self) -> None:
        workflow = videos.kit.load_json(videos.WORKFLOW_PATH)
        node = workflow[videos.kit.get_node_id(workflow, "First and last images")]["inputs"]
        self.assertEqual(node["start_image"], node["end_image"])
        # The last image is the same as the first one, so it is removed
        end = workflow[videos.kit.get_node_id(workflow, "Remove the last image")]["inputs"]
        self.assertEqual(end["length"], node["length"] - 1)

    def test_generation(self) -> None:
        comfy = FakeComfyUI()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for _ in range(2):
                videos.generate_videos(comfy, ["office"], (480, 832), 2, path)
            self.assertEqual((path / "office_480_2.mp4").read_bytes(), b"video")
            self.assertIn("office_480_1.mp4", (path / "preview.html").read_text(encoding="utf-8"))
            with Image.open(next((path / "sources").glob("*.png"))) as image:
                self.assertEqual(image.size, (480, 832))
        # The existing videos are not created again
        self.assertEqual(len(comfy.workflows), 2)


if __name__ == "__main__":
    unittest.main()
