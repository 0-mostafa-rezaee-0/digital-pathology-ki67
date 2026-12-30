# Exploratory: a cut-off chosen at the new site

Made by `python experiments/calibration.py`. **Added after the test results were known**, so it explains, it does not prove.

5 annotated fields of the new set choose the cut-off, all other fields measure the error. Average over 300 random choices, with the range that holds 95% of them. A field is a region on Test A, an image on Test B and a tile on Test C.

| Test set | Method | Error, frozen cut-off | Error, local cut-off | Frozen cut-off | Usual local cut-off |
|---|---|---|---|---|---|
| Test A: bladder and lung | v1 | 6.2 | 5.7 (4.9 to 6.9) | 0.125 | 0.18 |
| Test A: bladder and lung | v1-retuned | 7.9 | 5.8 (5.0 to 7.1) | 0.100 | 0.20 |
| Test A: bladder and lung | instanseg | 7.4 | 6.0 (5.2 to 7.5) | 0.125 | 0.26 |
| Test A: bladder and lung | net | 8.8 | 4.7 (4.0 to 5.4) | 0.300 | 0.90 |
| Test B: breast | v1 | 21.3 | 10.6 (8.5 to 17.8) | 0.125 | 0.78 |
| Test B: breast | v1-retuned | 21.4 | 9.5 (7.8 to 15.1) | 0.100 | 0.79 |
| Test B: breast | instanseg | 19.4 | 12.0 (9.8 to 16.4) | 0.125 | 0.78 |
| Test B: breast | net | 9.8 | 7.9 (5.9 to 11.3) | 0.300 | 0.85 |
| Test C: lymphoma | v1 | 26.0 | 17.4 (13.9 to 28.7) | 0.125 | 0.46 |
| Test C: lymphoma | v1-retuned | 25.8 | 16.4 (13.3 to 27.0) | 0.100 | 0.46 |
| Test C: lymphoma | instanseg | 6.7 | 7.2 (5.6 to 12.2) | 0.125 | 0.17 |
| Test C: lymphoma | net | 21.6 | 7.7 (6.4 to 12.8) | 0.300 | 0.83 |
