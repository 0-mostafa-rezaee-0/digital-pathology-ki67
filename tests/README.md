# tests

Run `pytest` from the repository root.

| File | Checks |
|---|---|
| `test_scores.py` | Formulas, with examples worked out by hand |
| `test_pipeline.py` | The whole pipeline on drawn tiles where the answer is known |
| `test_net.py` | From network maps to nuclei, on maps where the answer is known |
| `test_net_parity.py` | The network gives the same nuclei in Python and JavaScript (needs Node.js) |
| `test_agreement.py`, `test_fields.py` | Error, intervals, hotspot, checked by hand |
| `test_web_parity.py` | The browser code finds the same nuclei as the Python code (needs Node.js) |
| `test_web_page.py` | The page is wired up, and the accuracy it quotes matches `results/` |
| `test_results.py` | The saved numbers are the ones the code produces |
| `synthetic.py`, `run_web.mjs`, `run_net.mjs`, `conftest.py` | Helpers |
