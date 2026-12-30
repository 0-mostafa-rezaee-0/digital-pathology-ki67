# Version 2 protocol

Written on 29 December 2026 (US Eastern), **before** any method was run on the test sets below. The commit
history shows the order. Anything decided later is listed under "Changes" at the end.

## Question

Can the version 1 classical pipeline be beaten at estimating the Ki-67 labeling index, on images nobody tuned on?

## Methods

| Name | What it is | What it learned from |
|---|---|---|
| `v1` | The pipeline of pull request 1, settings frozen | 2 tiles |
| `v1-retuned` | Same code, settings searched again on more tiles | Development pool |
| `instanseg` | InstanSeg `brightfield_nuclei` v0.1.1 finds nuclei. The brown cut-off is ours | Its authors' data for nuclei, development pool for the cut-off |
| `net` | A small U-Net written for this project, light enough for a browser | Development pool |

## Data

| Set | Content | Use |
|---|---|---|
| Development pool | DeepLIIF training and validation tiles, 21 regions of bladder and lung | Training, tuning, model selection |
| Test A | DeepLIIF testing set, 598 tiles in 47 regions of bladder and lung | One final run |
| Test B | BC-DeepLIIF, breast. Only the 41 source images, not their augmented copies | One final run, new organ |
| Test C | LyNSeC 1, 379 lymphoma tiles stained for CD3, Ki-67 or ERG | One final run, new lab and disease. InstanSeg was trained on it, so its score there does not count |

Four regions of the development pool are kept out of training and used to pick settings of `net`:
`Bladder_22000_46000`, `Bladder_22000_56000`, `Lung_22000_44000`, `Lung_24000_22000`.
We split by region because the official training and validation sets share most of their tiles
(one as the original, the other as an altered copy).

## Measures

- **Primary:** mean absolute error of the labeling index per tile, in percentage points, on Test A.
  Tiles with fewer than 10 annotated nuclei are left out, because one nucleus moves their index too much.
- **Secondary:** the same on Tests B and C; error per region (all tiles of a region added up);
  detection F1 with v1's matching rule (centres within 10 pixels); mean signed error (bias).
- **Uncertainty:** 95% interval by bootstrap over regions on Test A, images on B, tiles on C. Differences between
  methods use the same resamples (paired).
- **"Beaten" means** the whole 95% interval of (method error minus v1 error) lies below zero on Test A.

## Rules

- Settings are frozen before the test run and are not changed after it.
- If v1 is not beaten, that is the result.
- The same ground-truth reader is used for every method.

## Changes

Before the test run:

- The settings search of `net` was widened once, because the best values lay at the edge of the first grid.

After the test run:

- `net` was run a second time to store its probabilities instead of yes or no. The scores were identical.
- Three things were added that were not planned: the local cut-off study, the check of annotation against stain, and
  one more training of `net` with another random seed. They are marked as exploratory wherever they appear.
