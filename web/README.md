# web

A static page. No build step and no server. Images that a visitor opens are never uploaded.

| File | Job |
|---|---|
| `index.html`, `style.css` | The page |
| `app.mjs` | Buttons, slider, drawing, CSV |
| `fields.mjs` | The map of fields: whole area and hotspot |
| `worker.mjs` | Runs the counting in the background |
| `ihc.mjs` | The same pipeline as `src/dpscore`, in JavaScript |
| `net.mjs` | The version 2 network and its watershed, in plain JavaScript |
| `model/` | The network's weights |
| `params.json`, `study.json`, `samples/` | Copied here by `scripts/build_web.py` |
| `vercel.json` | Security headers |

Try it: `python -m http.server 8000 --directory web`, then open http://localhost:8000.
To put it online, see [DEPLOY.md](../DEPLOY.md).
