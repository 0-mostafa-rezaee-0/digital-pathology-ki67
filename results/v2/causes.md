# Where the error comes from

Made by `python experiments/explain.py`.

## Which nuclei are found

| Test set | Method | Annotated brown nuclei found | Annotated blue nuclei found |
|---|---|---|---|
| Test A: bladder and lung | v1 | 74% | 74% |
| Test A: bladder and lung | v1-retuned | 73% | 75% |
| Test A: bladder and lung | instanseg | 71% | 66% |
| Test A: bladder and lung | net | 74% | 80% |
| Test B: breast | v1 | 82% | 46% |
| Test B: breast | v1-retuned | 87% | 50% |
| Test B: breast | instanseg | 84% | 55% |
| Test B: breast | net | 91% | 87% |
| Test C: lymphoma | v1 | 73% | 45% |
| Test C: lymphoma | v1-retuned | 79% | 52% |
| Test C: lymphoma | instanseg | 91% | 92% |
| Test C: lymphoma | net | 87% | 91% |

## Version 1's four tiles, error split into causes

Points of labeling index. The three causes add up to the error.

| Tile | Method | Truth | Index | Error | Nuclei missed | Wrong colour call | Extra objects |
|---|---|---|---|---|---|---|---|
| 22_2 | v1 | 7.4% | 10.3% | +2.9 | +3.8 | +0.0 | -0.8 |
| 22_2 | net | 7.4% | 6.8% | -0.5 | +0.3 | +0.0 | -0.9 |
| 22_2 | instanseg | 7.4% | 9.6% | +2.3 | +2.1 | +0.0 | +0.2 |
| 34_3 | v1 | 21.0% | 45.9% | +24.9 | +14.1 | +1.8 | +9.1 |
| 34_3 | net | 21.0% | 30.4% | +9.4 | +0.1 | +1.1 | +8.3 |
| 34_3 | instanseg | 21.0% | 44.7% | +23.7 | +11.3 | +1.5 | +10.9 |
| 6_2 | v1 | 47.8% | 39.5% | -8.3 | +14.2 | +10.3 | -32.9 |
| 6_2 | net | 47.8% | 27.0% | -20.8 | +3.5 | +7.7 | -32.0 |
| 6_2 | instanseg | 47.8% | 66.7% | +18.8 | +32.2 | +8.0 | -21.3 |
| 799_2 | v1 | 1.6% | 4.5% | +3.0 | +1.3 | +2.9 | -1.2 |
| 799_2 | net | 1.6% | 2.5% | +0.9 | +0.0 | +1.6 | -0.7 |
| 799_2 | instanseg | 1.6% | 10.7% | +9.1 | +3.7 | +5.3 | +0.2 |

Mean absolute error on these four tiles: `v1` 9.8, `net` 7.9, `instanseg` 13.5 points.
