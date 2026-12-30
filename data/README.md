# data

`samples/` holds eleven Ki-67 tiles of 512 x 512 pixels at 40x, each with a ground-truth mask.

| Split | Tiles | Use |
|---|---|---|
| `dev` | Bladder1, Lung1 | Choosing the settings |
| `test` | 22_2, 34_3, 6_2, 799_2 | Version 1's evaluation. Enlarged copies of breast images |
| `extra` | Two bladder, one lung, two breast | Shown on the web page. From the version 2 test sets, picked by rule |

In a mask, red is Ki-67 positive, blue is negative and green is the cell outline.

## Where they come from

- **Dataset:** DeepLIIF, Nadeem Lab, Memorial Sloan Kettering.
  [Zenodo record 4751737](https://zenodo.org/records/4751737), license **CC BY 4.0**.
- **Files used:** the sample tiles in the authors' public repository,
  [nadeemlab/DeepLIIF](https://github.com/nadeemlab/DeepLIIF), commit `09d4b2f`, folder `Datasets/Sample_Dataset`.
- **Changes:** the IHC panel and the mask were cut out of the wider sheets. Pixels were not altered.
- **License note:** that repository's own license is Apache 2.0 with Commons Clause, for non-commercial
  academic use. We treat the tiles as part of the CC BY 4.0 dataset but could not compare them with the
  Zenodo files. Keep this project non-commercial and keep the credit, and both licenses are respected.
- **Paper:** Ghahremani et al., Deep learning-inferred multiplex immunofluorescence for
  immunohistochemical image quantification, *Nature Machine Intelligence*, 2022.

## About the ground truth

The authors stained the same tissue with fluorescent markers. Nuclei were outlined from the DAPI image
with an interactive tool, and Ki-67 status came from the fluorescent Ki-67 image. It is a strong
reference, but not perfect: some nuclei are missing or slightly shifted.

## The full sets behind version 2

Not stored here, because they take about 3 GB. [experiments/README.md](../experiments/README.md) says how to get them.

| Set | Content | License | Copy we read |
|---|---|---|---|
| DeepLIIF, [Zenodo 4751737](https://zenodo.org/records/4751737) | Bladder, lung and breast Ki-67 tiles | CC BY 4.0 | [MedOtter/DeepLIIF](https://huggingface.co/datasets/MedOtter/DeepLIIF) |
| LyNSeC 1, [Zenodo 8065174](https://zenodo.org/records/8065174) | 379 lymphoma tiles, CD3, Ki-67 or ERG, four cases | CC BY 4.0 | [MedOtter/LyNSeC](https://huggingface.co/datasets/MedOtter/LyNSeC) |

What we learned about them (overlapping sets, altered copies, doubtful labels) is in the
[report](../docs/v2-report.md#what-we-found-in-the-data).
