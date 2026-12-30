# experiments

Everything behind the version 2 comparison. The plan is in [docs/protocol-v2.md](../docs/protocol-v2.md), the
results are in [results/v2](../results/v2). You do not need this folder to use the tool or the web page.

| File | Job |
|---|---|
| `data.py` | Read the datasets, split them by region |
| `prepare_training.py`, `train.py`, `unet.py` | Train the small network |
| `export.py` | Save it for Python (ONNX) and for the web page |
| `tune_net.py`, `retune_v1.py` | Choose settings on development tiles |
| `v1_retuned.json`, `cutoffs.json` | The settings that were chosen |
| `predict.py` | Run one method on one dataset and store the nuclei |
| `compare.py` | Score the stored nuclei, write the tables |
| `explain.py` | Split the error into causes, draw the worst tile |
| `fields_study.py` | Whole area against hotspot |
| `figures.py` | Draw the charts |
| `pick_tiles.py` | Copy five test tiles for the web page, chosen by rule |

## Run it again

Needs about 3 GB of disk and `pip install -e ".[dev,experiments]"`. Download the parquet files of
[MedOtter/DeepLIIF](https://huggingface.co/datasets/MedOtter/DeepLIIF) and
[MedOtter/LyNSeC](https://huggingface.co/datasets/MedOtter/LyNSeC) into `data/full/deepliif` and
`data/full/lynsec`. These are copies of the Zenodo records. We compared the DeepLIIF test and validation tiles
with the original zip files on a sample of 70 tiles, and every pixel was the same.

```bash
cd experiments
python prepare_training.py ../data/full/deepliif /tmp/train.npz
python train.py /tmp/train.npz /tmp/net.pt --steps 7000        # about 45 minutes on 4 CPU cores
python export.py /tmp/net.pt
python tune_net.py ../data/full/deepliif --write
mkdir -p /tmp/pred
for s in testA testB; do for m in truth v1; do python predict.py $m $s ../data/full/deepliif /tmp/pred/${m}_$s.npz; done
  python predict.py v1-retuned $s ../data/full/deepliif /tmp/pred/v1-retuned_$s.npz --model v1_retuned.json
  python predict.py net $s ../data/full/deepliif /tmp/pred/net_$s.npz --model ../models/ki67_net.onnx; done
# the same for testC with ../data/full/lynsec
python compare.py test /tmp/pred
python explain.py && python fields_study.py && python figures.py
```

InstanSeg needs `torch==2.8.0`, because newer versions can no longer open TorchScript files, and
`brightfield_nuclei.zip` from the
[InstanSeg release](https://github.com/instanseg/instanseg/releases/tag/instanseg_models_v0.1.1). Pass the
unpacked `instanseg.pt` with `--model`.
