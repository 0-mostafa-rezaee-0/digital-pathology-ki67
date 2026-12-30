# Status

Last updated: 30 December 2026

## Done

- Version 1: research summary, Python package, command line tool, web demo (pull request 1).
- Version 2: a small network trained here, compared with version 1, a retuned version 1 and the pretrained model InstanSeg on
  1,018 test tiles, with a plan written beforehand.
- Error analysis, uncertainty by region, whole area against hotspot.
- Web demo with both versions side by side and a map of fields.
- Lesson in [docs/lesson.md](docs/lesson.md).
- Automatic tests: formulas, both pipelines, the same nuclei in Python and JavaScript, the page's numbers against `results/`.

## Main finding

Version 1 was **not** beaten on the main test (6.2 against 8.8 points). Version 2 was much better on breast (9.8 against 21.3).

## Not tested

- **The look of the page has not been checked in a real browser.** Its logic was run in a simulated page
  (`scripts/page_check.mjs`): all tiles, sliders, outlines, CSV, field map, a broken file and an own image. Layout, dark mode,
  small screens and the Vercel security policy still need a look by eye.
- Deployed at https://digital-pathology-ki67.vercel.app.
- No whole slides and no tumor-cell filter.
- No comparison with a pathologist.

## Good next steps

1. Repeat the local cut-off idea with a plan written first, on data from another laboratory.
2. Ask a pathologist to review the regions where the reference label and the stain disagree.
3. Add a tumor-cell filter.
