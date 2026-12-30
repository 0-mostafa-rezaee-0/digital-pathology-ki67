# digital-pathology-ki67

**Live demo:** https://digital-pathology-ki67.vercel.app

Count Ki-67 positive nuclei in a stained cancer tissue image and turn them into a digital score.
A small research demo, with a study guide on digital scores in cancer pathology.

> **Research demo, not a diagnostic tool.** Not validated. Do not use it for patient care.

![Mean index error of four methods on three test sets](results/v2/errors.png)

## Start here

| You want to | Go to |
|---|---|
| Learn the topic, with numbers worked out by hand | [docs/lesson.md](docs/lesson.md) |
| Get the source links for NotebookLM | [docs/lesson-sources.md](docs/lesson-sources.md), [docs/sources.md](docs/sources.md) |
| Read the version 1 against version 2 study | [docs/v2-report.md](docs/v2-report.md) |
| Put the web demo online | [DEPLOY.md](DEPLOY.md) |
| See what is done and what is not | [STATUS.md](STATUS.md) |

## What it does

Ki-67 is a protein in dividing cells. In the stain, positive nuclei are brown and the others are blue.
The **labeling index** is the percentage of nuclei that are brown. The tool computes it in two ways.

| | Version 1, rules | Version 2, small network |
|---|---|---|
| Finds nuclei by | Comparing each pixel with its surroundings | A U-Net with 0.63 million weights |
| Calls a nucleus brown by | A cut-off on the measured brown | The network's probability |
| Learned from | 2 tiles | 527 training tiles of bladder and lung |
| Strength | Every step can be read | Finds pale nuclei, works better on a new organ |

Both report the labeling index and the H-score, and both run in the browser with no server.

## Results

Mean error of the index per tile in percentage points, on 1,018 test tiles that no method was trained or tuned on. The
plan was [written down before the test](docs/protocol-v2.md).

| Test set | Version 1 | Version 2 | Version 2 minus version 1 (95% interval) |
|---|---|---|---|
| Bladder and lung, 598 tiles (main test) | **6.2** | 8.8 | +2.6 (+1.8 to +3.4) |
| Breast, 41 images | 21.3 | **9.8** | -11.5 (-15.3 to -7.7) |
| Lymphoma, 379 tiles, three markers | 26.0 | 21.6 | -4.4 (-5.4 to -3.3) |

- **On the main test version 1 was not beaten.** On breast, version 2 cut the error by more than half.
- **Version 2 finds nuclei better on every set.** Its remaining error is the line between brown and blue, which moves from
  one tissue to the next.
- **A free pretrained model, InstanSeg, did not beat version 1 on the main test either:** 7.4 points.

Version 1's first test, on four tiles, gave 9.8 points. It is kept in [results/metrics.md](results/metrics.md).

## Limits

- It counts every nucleus. A clinical Ki-67 index counts only invasive cancer cells.
- The number of patients behind the tiles is not published. It may be very small.
- It expects small tiles at 40x with a brown and blue stain, not whole slides.
- Some reference labels contradict the stain. See the [report](docs/v2-report.md#after-the-fact).
- The weak, moderate and strong levels behind the H-score are thirds of the dev tiles, not a clinical scale.

## Run it

Needs Python 3.10 or newer. Node.js is used by some of the tests, which are skipped without it.

```bash
pip install -e ".[dev]"
python -m dpscore data/samples/test/22_2.png --overlay overlay.png
python -m dpscore data/samples/test/22_2.png --net models/ki67_net.onnx
pytest
```

Web demo on your computer:

```bash
python -m http.server 8000 --directory web
```

Then open http://localhost:8000.

## Folders

| Folder | Content |
|---|---|
| [docs](docs) | Lesson, study report and sources |
| [src](src) | The Python package `dpscore` |
| [models](models) | The trained network and its model card |
| [experiments](experiments) | Training and the version 2 study |
| [web](web) | The web demo. Static files, runs in the browser |
| [scripts](scripts) | Prepare data, choose settings, evaluate |
| [data](data) | Eleven public sample tiles with ground truth |
| [results](results) | Numbers and pictures made by the scripts |
| [tests](tests) | Automatic tests |

## Data and credit

Sample tiles and the network's training tiles come from the DeepLIIF dataset: Ghahremani et al., *Nature Machine Intelligence*, 2022,
[Zenodo record 4751737](https://zenodo.org/records/4751737), CC BY 4.0. Details are in
[data/README.md](data/README.md). The lymphoma test set is LyNSeC,
[Zenodo record 8065174](https://zenodo.org/records/8065174), CC BY 4.0. InstanSeg is Apache 2.0. No patient-identifying data is in this repository.

## Part of a series

One of eight research demos on digital scores in cancer pathology. All of them are on [one page](https://digital-pathology-score.vercel.app).
