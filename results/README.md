# results

- [v2](v2): the version 2 study.
- `metrics.md`, `metrics.json`: made by `python scripts/evaluate.py`.
- `overlay_22_2.png` (small error) and `overlay_34_3.png` (largest error): made by
  `python -m dpscore <tile> --overlay <file>`. Red outline is positive, blue is negative.

**Detection F1** counts a nucleus as found when its center is within 10 pixels of an annotated center,
one to one. **Positive F1** also needs the right color call.
