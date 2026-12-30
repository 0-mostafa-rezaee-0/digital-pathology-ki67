"""Version 2 runs in Python (ONNX) and in the web page (plain JavaScript). Both must agree."""

import base64
import json
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest
from _common import ROOT, load_rgb

from dpscore.net import NET_PARAMS_FILE, Net, NetParams, score_maps
from dpscore.pipeline import Params

pytest.importorskip("onnxruntime")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
TILES = [p for p in sorted((ROOT / "data" / "samples").glob("*/*.png"))
         if not p.stem.endswith("_mask")]


def run_js(img):
    h, w = img.shape[:2]
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)]).tobytes()
    payload = json.dumps({"w": w, "h": h, "net": asdict(NetParams.load()),
                          "stain": Params.load().to_dict(),
                          "rgba": base64.b64encode(rgba).decode()})
    done = subprocess.run(["node", str(Path(__file__).with_name("run_net.mjs"))], input=payload,
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


@pytest.mark.parametrize("size", ["whole", "odd"])
@pytest.mark.parametrize("tile", TILES, ids=lambda p: p.stem)
def test_same_maps_nuclei_and_scores(tile, size):
    img = load_rgb(tile)
    if size == "odd":
        img = img[:215, :301]
    maps = Net(ROOT / "models" / "ki67_net.onnx").maps(img)
    py, js = score_maps(img, maps), run_js(img)
    js_maps = np.frombuffer(base64.b64decode(js["maps"]), np.float32).reshape(js["shape"])
    np.testing.assert_allclose(maps, js_maps, atol=1e-4)
    assert js["summary"] == pytest.approx(py.summary)
    a = np.column_stack([py.centroids, py.dab])
    b = np.array([[n["row"], n["col"], n["dab"]] for n in js["nuclei"]]).reshape(-1, 3)
    np.testing.assert_allclose(a[np.lexsort(a.T)], b[np.lexsort(b.T)], atol=1e-6)


def test_web_uses_the_same_settings():
    assert json.loads((ROOT / "web" / "model" / "net_params.json").read_text()) == \
        json.loads(NET_PARAMS_FILE.read_text())
