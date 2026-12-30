# scripts

Run from the repository root, after `pip install -e ".[dev]"`.

| Script | Job |
|---|---|
| `prepare_samples.py` | Cut the six tiles out of the DeepLIIF sample files |
| `tune.py` | Choose the settings on the two dev tiles. Add `--write` to save them |
| `evaluate.py` | Score the test tiles and write `results/` |
| `build_web.py` | Copy tiles, settings and the quoted numbers into `web/` |
| `page_check.mjs` | Use the page in a simulated browser (needs `npm install --no-save jsdom`) |
| `_common.py` | Shared helpers |
