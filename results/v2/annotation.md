# Exploratory: annotation against the brown stain

Made by `python experiments/annotation_check.py`. **Added after the test results were known.** Uses the annotated outlines only.

| Set | Annotated nuclei | Labelled positive but looks blue | Labelled negative but plainly brown | Separation (AUC) |
|---|---|---|---|---|
| Development pool | 30,868 | 11% of positives | 0.0% of negatives | 0.988 |
| Test A | 41,069 | 15% of positives | 0.5% of negatives | 0.944 |
| Test B | 6,149 | 0% of positives | 2.0% of negatives | 0.997 |

"Looks blue" means a mean brown value below 0.1, "plainly brown" at least 0.4.

Test A regions with the most positives that look blue:

| Region | Nuclei | Annotated index | Positives that look blue |
|---|---|---|---|
| Lung_28000_20000 | 681 | 46.3% | 63% |
| Bladder_38000_46000 | 2072 | 10.8% | 46% |
| Bladder_48000_56000 | 1581 | 6.6% | 36% |
| Lung_26000_32000 | 784 | 17.9% | 33% |
| Lung_28000_42000 | 698 | 18.8% | 29% |
| Bladder_48000_78000 | 586 | 38.7% | 28% |

The middle region of the list has 9%.
