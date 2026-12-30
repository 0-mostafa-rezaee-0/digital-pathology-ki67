"""The web demo re-implements the pipeline in JavaScript. Both must agree."""

import base64
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from _common import ROOT, load_rgb

from dpscore.pipeline import PARAMS_FILE, Params, score_image

TILES = [p for p in sorted((ROOT / "data" / "samples").glob("*/*.png"))
         if not p.stem.endswith("_mask")]


def run_js(img, params: Params) -> dict:
    h, w = img.shape[:2]
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)]).tobytes()
    payload = json.dumps({"w": w, "h": h, "params": params.to_dict(),
                          "rgba": base64.b64encode(rgba).decode()})
    done = subprocess.run(["node", str(Path(__file__).with_name("run_web.mjs"))],
                          input=payload, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
@pytest.mark.parametrize("tile", TILES, ids=lambda p: p.stem)
def test_same_nuclei_and_scores(tile):
    img, params = load_rgb(tile), Params.load()
    py, js = score_image(img, params), run_js(img, params)
    assert js["summary"] == pytest.approx(py.summary)
    a = np.column_stack([py.centroids, py.dab])
    b = np.array([[n["row"], n["col"], n["dab"]] for n in js["nuclei"]])
    np.testing.assert_allclose(a[np.lexsort(a.T)], b[np.lexsort(b.T)], atol=1e-6)


def test_web_uses_the_same_parameters():
    assert json.loads((ROOT / "web" / "params.json").read_text()) == \
        json.loads(PARAMS_FILE.read_text())
