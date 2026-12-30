# Deploy the web demo on Vercel

The demo is static: no build, no server, no database, no keys. The free Hobby plan is enough for a
personal, non-commercial project. Deployed at https://digital-pathology-ki67.vercel.app.

## Steps

2. On Vercel, choose **Add New > Project** and import `digital-pathology-ki67`.
3. Set these before you press Deploy:

   | Setting | Value |
   |---|---|
   | Framework Preset | Other |
   | Root Directory | `web` |
   | Build Command | leave empty |
   | Output Directory | leave empty |
   | Environment Variables | none |

4. Press **Deploy**.

## Check it

- [ ] The first tile loads. After a second or two both methods show a score: 31.1% and 48.5%.
- [ ] Tile 34 3 shows 45.9% for version 1 and 30.4% for version 2.
- [ ] Moving a slider changes that version's score. The outlines follow when that version is shown.
- [ ] In section 3 the map has 37 squares for lung and 10 for bladder, and one is outlined.
- [ ] Opening your own PNG or JPEG works.
- [ ] The CSV button downloads a file.
- [ ] The page is readable on a phone and in dark mode.
- [ ] The browser console shows no errors.

`web/vercel.json` sets a strict security policy. It allows only this site's own files, so an analytics
script or a font from another site would be blocked until you change it.

## If you change the Python code or settings

```bash
python scripts/evaluate.py
python scripts/build_web.py
pytest
npm install --no-save jsdom && node scripts/page_check.mjs   # optional, uses the page without a browser
```

The tests fail if the web page and the Python code no longer give the same numbers.
