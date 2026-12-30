# Version 2: was version 1 beaten?

**Not on the main test. Yes, clearly, on a new organ.** Plan: [protocol-v2.md](protocol-v2.md), committed before the test
runs. All numbers: [results/v2](../results/v2). Plain-English version: [lesson.md](lesson.md).

> Research demo, not a diagnostic tool.

## Result

![Mean index error of four methods on three test sets](../results/v2/errors.png)

Mean absolute error of the labeling index per tile, in percentage points, with a 95% interval.

| Method | A. Bladder and lung, 598 tiles, 47 regions | B. Breast, 41 images | C. Lymphoma, 379 tiles |
|---|---|---|---|
| `v1`, frozen | **6.2** (5.3 to 7.4) | 21.3 (16.6 to 26.2) | 26.0 (24.9 to 27.1) |
| `v1-retuned` | 7.9 (6.9 to 9.1) | 21.4 (16.8 to 26.0) | 25.8 (24.6 to 27.1) |
| `instanseg` + our cut-off | 7.4 (6.5 to 8.5) | 19.4 (14.6 to 24.2) | 6.7, trained on this set |
| `net`, small U-Net | 8.8 (7.6 to 10.0) | **9.8** (6.9 to 12.8) | 21.6 (20.3 to 22.9) |
| `net` minus `v1` | +2.6 (+1.8 to +3.4) | -11.5 (-15.3 to -7.7) | -4.4 (-5.4 to -3.3) |

- Test A was the primary measure. No method beat version 1 there, and all three were clearly worse.
- On the four held-out **development** regions the network had looked better than version 1 (1.5 against 2.8 points). That
  did not carry over to the test regions. Picking a winner on development data would have misled us.
- Set C mixes CD3, Ki-67 and ERG from four lymphoma cases. No method that counts is usable there.

**Is it luck of the training run?** We trained the same network once more with another random seed and tuned it by the same
rule. This was added after the first result was known.

| | A, error (minus `v1`) | B, error (minus `v1`) | C, error (minus `v1`) |
|---|---|---|---|
| First run, the one in this repository | 8.8 (+2.6) | 9.8 (-11.5) | 21.6 (-4.4) |
| Second run | 7.7 (+1.5) | 8.9 (-12.4) | 17.5 (-8.5) |

The numbers move by one to four points, the conclusions stay: worse than version 1 on A (interval +0.9 to +2.3), much better on
B (-16.3 to -8.6). We keep the first run, because picking the better one after the test would be cheating.

## Why

The error of each tile splits into three parts that add up: nuclei missed, wrong color call, and objects without
annotation (`split_error` in [`agreement.py`](../src/dpscore/agreement.py)).

| Set | Method | Missed | Color call | Extra objects | Detection F1 | Blue nuclei found |
|---|---|---|---|---|---|---|
| A | `v1` | +0.2 | +3.1 | -1.1 | 0.67 | 74% |
| A | `net` | -0.7 | +5.8 | +2.0 | 0.71 | 80% |
| B | `v1` | +16.7 | +5.9 | -1.3 | 0.64 | 46% |
| B | `net` | +1.6 | +7.7 | -0.7 | 0.81 | 87% |

- **Version 1 misses pale blue nuclei.** On breast it finds 82% of the brown and 46% of the blue ones, which inflates the
  index.
- **The network repairs that,** but its brown cut-off, chosen on development tiles, is too generous on every test set.
- On set A version 1 also profits from errors that cancel.

### The worst tile of version 1

![Tile 34_3: image, annotation, version 1, version 2](../results/v2/worst_tile_34_3.png)

From left to right: the image, the annotation, version 1, version 2. Red is positive, blue is negative. Of the 24.9
points, 14.1 come from missed nuclei (37 of 79 blue ones found, 20 of 21 brown), 1.8 from the color call and 9.1 from
objects without annotation. Some of those are clearly brown nuclei at the lower left that have no outline. Version 2
finds 75 of the 79 blue nuclei and is off by 9.4 points, of which 8.3 are such objects.

On version 1's four old tiles together, the mean error is 9.8 points for `v1`, 7.9 for `net` and 13.5 for `instanseg`.
Four tiles prove nothing. On tile 6_2 the network is worse.

## After the fact

These two checks were not in the protocol. They explain, they do not prove.

**A local cut-off.** Five annotated fields of the new set choose the cut-off, the rest measure the error
([table](../results/v2/calibration.md)). `net` goes from 8.8 to 4.7 on A, from 9.8 to 7.9 on B and from 21.6 to 7.7 on
C. `v1` goes from 6.2 to 5.7, from 21.3 to 10.6 and from 26.0 to 17.4.

**The reference.** Ki-67 status in DeepLIIF comes from a fluorescent image, not from the brown stain. Inside the
annotated outlines of Test A, 15% of the nuclei labelled positive look blue ([table](../results/v2/annotation.md)). In
region `Lung_28000_20000` it is 63%, and that region is the annotated lung hotspot. We left it in the test.

## Whole area or hotspot

![Range of the index when looking at a few random fields](../results/v2/few_fields.png)

- Bladder: 18.3% over the whole area, 38.7% in the hotspot. Lung: 16.2% and 46.3%.
- Picking the highest field raises the number even without a real hotspot, to about 20% and 19%.
- Treating cells as independent gives bladder an interval of 17.6 to 19.0. Resampling fields gives 13.6 to 25.5.
- One random lung field can show anything from 7% to 46%. Ten narrow it to 13% to 20%.

## What we found in the data

- **The official DeepLIIF training and validation sets overlap.** 69 of the 76 different tiles in validation also occur in
  training, often as an altered copy. We split by region instead. The testing set shares no tile or region with them.
- **Version 1's four test tiles are enlarged, altered copies** of images in the breast training and validation sets, seen by
  file name and by eye. Version 1 never used those sets, so its old result stands, but they are not independent of Test B.
- **BC-DeepLIIF holds 451 files but only 41 different images.** Each has ten altered copies. We used the 41.

## Limits

- The number of patients is not published with the tiles. It may be very small.
- Test A comes from the same laboratory as the training data.
- Every nucleus is counted, not only invasive tumor cells. A clinical index is different.
- InstanSeg was used as released, at 0.5 micrometres per pixel assuming 40x tiles are 0.25. Fine-tuning it might help.
- The retuning of version 1 changed one setting at a time on 42 tiles. A full search could find a better point.
- No whole slides, no pathologist comparison, no patient outcome.

## Next steps

1. Repeat the local cut-off idea with a plan written first, on data from another laboratory.
2. Ask a pathologist to review the regions where label and stain disagree.
3. Add a tumor-cell filter, so that the index means what a clinical index means.
