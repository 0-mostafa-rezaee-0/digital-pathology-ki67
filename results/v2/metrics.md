# Version 2 results

Made by `python experiments/compare.py test`. The plan was fixed beforehand in [docs/protocol-v2.md](../../docs/protocol-v2.md).

## Test A: bladder and lung

41,069 annotated nuclei. Tiles with fewer than 10 are left out.

| Method | Tiles | Mean index error (95% interval) | Bias | Worst tile | Error per region | Detection F1 | Same +/- call |
|---|---|---|---|---|---|---|---|
| v1 | 598 | 6.2 (5.3 to 7.4) | +2.3 | 37.9 | 4.9 | 0.67 | 93% |
| v1-retuned | 598 | 7.9 (6.9 to 9.1) | +5.7 | 36.7 | 7.0 | 0.63 | 91% |
| instanseg | 598 | 7.4 (6.5 to 8.5) | +5.1 | 37.5 | 6.5 | 0.72 | 93% |
| net | 598 | 8.8 (7.6 to 10.0) | +7.1 | 39.6 | 8.4 | 0.71 | 91% |

Change of the mean error against `v1` (below zero is better):

- `v1-retuned`: +1.7 points (+1.2 to +2.3)
- `instanseg`: +1.2 points (+0.6 to +1.7)
- `net`: +2.6 points (+1.8 to +3.4)

## Test B: breast

6,149 annotated nuclei. Tiles with fewer than 10 are left out.

| Method | Tiles | Mean index error (95% interval) | Bias | Worst tile | Error per region | Detection F1 | Same +/- call |
|---|---|---|---|---|---|---|---|
| v1 | 41 | 21.3 (16.6 to 26.2) | +21.3 | 58.2 | 21.3 | 0.64 | 95% |
| v1-retuned | 41 | 21.4 (16.8 to 26.0) | +21.4 | 55.5 | 21.4 | 0.67 | 94% |
| instanseg | 41 | 19.4 (14.6 to 24.2) | +19.3 | 59.6 | 19.4 | 0.73 | 96% |
| net | 41 | 9.8 (6.9 to 12.8) | +8.6 | 37.4 | 9.8 | 0.81 | 93% |

Change of the mean error against `v1` (below zero is better):

- `v1-retuned`: +0.2 points (-0.7 to +1.0)
- `instanseg`: -1.9 points (-4.0 to +0.4)
- `net`: -11.5 points (-15.3 to -7.7)

## Test C: lymphoma

86,997 annotated nuclei. Tiles with fewer than 10 are left out.

| Method | Tiles | Mean index error (95% interval) | Bias | Worst tile | Error per region | Detection F1 | Same +/- call |
|---|---|---|---|---|---|---|---|
| v1 | 379 | 26.0 (24.9 to 27.1) | +24.4 | 60.0 | 26.0 | 0.67 | 91% |
| v1-retuned | 379 | 25.8 (24.6 to 27.1) | +25.6 | 69.3 | 25.8 | 0.71 | 90% |
| instanseg | 379 | 6.7 (5.8 to 7.6) | +3.5 | 53.9 | 6.7 | 0.94 | 93% |
| net | 379 | 21.6 (20.3 to 22.9) | +21.5 | 69.3 | 21.6 | 0.84 | 80% |

Change of the mean error against `v1` (below zero is better):

- `v1-retuned`: -0.1 points (-0.7 to +0.5)
- `instanseg`: -19.3 points (-20.5 to -18.1)
- `net`: -4.4 points (-5.4 to -3.3)
