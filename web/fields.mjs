// Section 3 of the page: whole-area index against hotspot index. Twin of src/dpscore/fields.py.

// One blue ramp from light to dark. White or black text, whichever is easier to read on the step.
const RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
const MIN_CELLS = 50;
const $ = (id) => document.getElementById(id);
const picked = (name) => document.querySelector(`input[name="${name}"]:checked`).value;
const percent = (v) => `${v.toFixed(1)}%`;

/** Whole-area index and hotspot. `fields` = [{pos, n}]. */
export function scoreFields(fields, minCells = MIN_CELLS) {
  let pos = 0, n = 0, hot = -1;
  fields.forEach((f, i) => {
    pos += f.pos; n += f.n;
    if (f.n >= minCells && (hot < 0 || f.pos / f.n > fields[hot].pos / fields[hot].n)) hot = i;
  });
  return { global: n ? (100 * pos) / n : null, hot, hotspot: hot < 0 ? null : (100 * fields[hot].pos) / fields[hot].n };
}

function show(data) {
  const tissue = picked("tissue"), source = picked("source");
  const { fields, summary, note } = data[tissue];
  const values = fields.map((f) => ({ ...f, pos: f[source][0], n: f[source][1] }));
  const { global, hot, hotspot } = scoreFields(values);
  const xs = [...new Set(fields.map((f) => f.x))].sort((a, b) => a - b);
  const ys = [...new Set(fields.map((f) => f.y))].sort((a, b) => a - b);
  const top = Math.max(...data.scale);
  $("map").replaceChildren(...values.map((f, i) => {
    const index = f.n ? (100 * f.pos) / f.n : 0;
    const step = Math.min(RAMP.length - 1, Math.floor((RAMP.length * index) / top));
    const box = document.createElement("button");
    box.type = "button";
    box.textContent = index.toFixed(0);
    box.style.gridColumn = xs.indexOf(f.x) + 1;
    box.style.gridRow = ys.indexOf(f.y) + 1;
    box.style.background = RAMP[step];
    box.style.color = step >= 3 ? "#fff" : "#191919";
    box.classList.toggle("hot", i === hot);
    const words = `Field at ${f.x}, ${f.y}: ${percent(index)}, ${f.pos} brown of ${f.n} nuclei` + (i === hot ? ". This is the hotspot." : ".");
    box.setAttribute("aria-label", words);
    for (const event of ["click", "mouseenter", "focus"]) box.addEventListener(event, () => { $("fieldNote").textContent = words; });
    return box;
  }));
  $("fieldNote").textContent = "Point at a square to see its counts. The outlined square is the hotspot.";
  $("labelNote").textContent = source === "truth" ? note : "";
  const s = summary[source];
  $("global").textContent = percent(global);
  $("globalRange").textContent = `95% interval ${s.interval[0].toFixed(1)} to ${s.interval[1].toFixed(1)}, from resampling fields`;
  $("hotspot").textContent = percent(hotspot);
  $("hotspotCells").textContent = `from ${values[hot].n} nuclei in one field`;
  $("luck").textContent = percent(s.luck);
}

export function startFields(data) {
  for (const radio of document.querySelectorAll('input[name="tissue"], input[name="source"]')) {
    radio.addEventListener("change", () => show(data));
  }
  show(data);
}
