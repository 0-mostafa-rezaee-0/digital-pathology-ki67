# Results

Made by `python scripts/evaluate.py`. Do not edit by hand.

## Held-out test tiles

| Tile | Nuclei found / annotated | Detection F1 | Positive F1 | Same +/- call | Index: tool | Index: ground truth | Error (points) |
|---|---|---|---|---|---|---|---|
| 22_2 | 107 / 136 | 0.74 | 0.95 | 100% | 10.3% | 7.4% | +2.9 |
| 34_3 | 98 / 100 | 0.58 | 0.61 | 98% | 45.9% | 21.0% | +24.9 |
| 6_2 | 81 / 46 | 0.46 | 0.67 | 90% | 39.5% | 47.8% | -8.3 |
| 799_2 | 88 / 63 | 0.46 | 0.40 | 97% | 4.5% | 1.6% | +3.0 |
| **All cells** | 374 / 345 | 0.59 | 0.67 | 98% | 24.6% | 15.7% | +8.9 |

Mean absolute error of the index: **9.8 points** (naive brown-area baseline: 15.9).

## Dev tiles (used to choose parameters, so optimistic)

| Tile | Nuclei found / annotated | Detection F1 | Positive F1 | Same +/- call | Index: tool | Index: ground truth | Error (points) |
|---|---|---|---|---|---|---|---|
| Bladder1 | 134 / 183 | 0.74 | 0.58 | 95% | 11.9% | 8.2% | +3.7 |
| Lung1 | 76 / 61 | 0.74 | 0.56 | 96% | 18.4% | 18.0% | +0.4 |
| **All cells** | 210 / 244 | 0.74 | 0.57 | 95% | 14.3% | 10.7% | +3.6 |

## If the scan looked different (test tiles)

| Change to the image | Mean change of the index | Largest change |
|---|---|---|
| darker scan (x0.9) | 0.1 points | 0.5 points |
| warm cast | 0.1 points | 0.5 points |
| cool cast | 0.0 points | 0.1 points |
| paler stain (-20% OD) | 1.1 points | 2.0 points |
| stronger stain (+20% OD) | 0.2 points | 0.5 points |
