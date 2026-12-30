# dpscore

| File | Job |
|---|---|
| `stain.py` | Split an RGB image into blue (hematoxylin) and brown (DAB) |
| `segment.py` | Find nuclei and separate touching ones |
| `pipeline.py` | Run all steps and return the score |
| `scores.py` | Formulas: labeling index, TPS, CPS, H-score, NMR |
| `evaluate.py` | Compare the result with annotated nuclei |
| `net.py` | Version 2: run the network, turn its maps into nuclei |
| `agreement.py` | Error, bias, concordance, bootstrap by region, causes of an error |
| `fields.py` | Whole-area index, hotspot, and how sure they are |
| `net_params.json` | Version 2's frozen settings, written by `experiments/tune_net.py` |
| `params.json` | The frozen settings, written by `scripts/tune.py` |
| `__main__.py` | Command line: `python -m dpscore image.png` |

```python
from dpscore import score_image

result = score_image(rgb)   # rgb: uint8 array (height, width, 3)
result.summary["labeling_index"]

from dpscore.net import Net  # needs onnxruntime

Net("models/ki67_net.onnx").score(rgb).summary["labeling_index"]
```

Only Ki-67 is computed from images. The TPS, CPS and NMR functions take cell counts or intensities that
you already have, and exist to show the arithmetic.
