# Model card: `ki67_net.onnx`

**Research demo, not a diagnostic tool.**

| | |
|---|---|
| Job | Find nuclei in a Ki-67 IHC tile and call each one brown (positive) or blue (negative) |
| Type | Small U-Net, 0.63 million weights, 2.5 MB |
| Input | `image`: 1 x 3 x H x W, 0 to 1, white balanced, about 0.5 micrometres per pixel, sides multiples of 16. [`dpscore.net.prepare`](../src/dpscore/net.py) makes it from a 40x tile |
| Output | `maps`: inside a nucleus, closeness to the centre, positive. Each 0 to 1 |
| Trained on | DeepLIIF training and validation tiles (bladder and lung), without four regions kept out for tuning |
| Never saw | The DeepLIIF testing set, any breast tile, any LyNSeC tile |
| Trained with | [`experiments/train.py`](../experiments/train.py), seed 0, on 4 CPU cores |
| License of the training data | CC BY 4.0. Credit: Ghahremani et al. 2022, [Zenodo 4751737](https://zenodo.org/records/4751737) |

The web page uses the same weights as 16-bit numbers in [`web/model`](../web/model). Tests check that both
versions give the same nuclei. Accuracy and limits are in [docs/v2-report.md](../docs/v2-report.md).

InstanSeg, the pretrained model in the comparison, is not stored here. It is Apache 2.0 and can be
downloaded from [its authors](https://github.com/instanseg/instanseg/releases/tag/instanseg_models_v0.1.1).
