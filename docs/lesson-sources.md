# Sources of the Ki-67 lesson

These support [lesson.md](lesson.md) and [v2-report.md](v2-report.md). Opened on 29 and 30 December 2026, some as stored copies.

| # | Source | What it supports |
|---|---|---|
| 1 | International Ki-67 in Breast Cancer Working Group, updated recommendations | 5% and 30%, the global method, hotspot scores varying more, the narrow use in early breast cancer |
| 2 | Hot spot definitions against global Ki-67 score, 2020 | 139 ER-positive, HER2-negative tumors. Hotspot separated relapse better, only global was independent for relapse and survival |
| 3 | InstanSeg paper, 2024 | The pretrained nucleus finder |
| 4 | InstanSeg model release (we downloaded the model from it, the page itself was not read) | The `brightfield_nuclei` model, version 0.1.1 |
| 5 | InstanSeg model card (copy) | Apache 2.0 license, and the training data list that includes LyNSeC |
| 6 | LyNSeC dataset on Zenodo | 379 IHC tiles from four lymphoma cases, CD3, Ki-67 and ERG, label meaning, CC BY 4.0 |
| 7 | DeepLIIF tiles on Hugging Face (copy) | The files we read, with the split into sets |
| 8 | Bussola et al. 2019, AI slipping on tiles | Scores inflated by up to 41% when tiles of one person are on both sides |
| 9 | Ronneberger et al. 2015, U-Net | The network design |
| 10 | Tellez et al. 2019, stain color augmentation | Changing colors during training to imitate other laboratories |
| 11 | Giavarina 2015, Understanding Bland Altman analysis | Bias and limits of agreement, and why correlation is not agreement |
| 12 | DeepLIIF paper, 2022 | How the reference labels were made: fluorescent Ki-67 on the same tissue |
| 13 | DeepLIIF dataset on Zenodo | The original files and the CC BY 4.0 license |

## Links for NotebookLM

One per line, in the same order as the table.

```text
https://pmc.ncbi.nlm.nih.gov/articles/PMC8487652
https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7376512/
https://arxiv.org/abs/2408.15954
https://github.com/instanseg/instanseg/releases/tag/instanseg_models_v0.1.1
https://huggingface.co/technoplasm/instanseg-brightfield-nuclei
https://zenodo.org/records/8065174
https://huggingface.co/datasets/MedOtter/DeepLIIF
https://arxiv.org/abs/1909.06539v2
https://arxiv.org/abs/1505.04597
https://arxiv.org/abs/1902.06543
https://pmc.ncbi.nlm.nih.gov/articles/PMC4470095
https://pmc.ncbi.nlm.nih.gov/articles/PMC9477216
https://zenodo.org/records/4751737
```
