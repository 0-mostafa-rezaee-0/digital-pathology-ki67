import { summarize } from "./ihc.mjs";
import { startFields } from "./fields.mjs";

const MAX_SIDE = 1024; // larger images are cut to their centre
const RED = [220, 30, 30], BLUE = [30, 80, 220];
const $ = (id) => document.getElementById(id);
const canvas = $("view");
const ctx = canvas.getContext("2d", { willReadFrequently: true });
const worker = new Worker("worker.mjs", { type: "module" });

let params, current = null, job = 0;

async function getJson(url) {
  const reply = await fetch(url);
  if (!reply.ok) throw new Error(`${url}: ${reply.status}`);
  return reply.json();
}

const shown = () => document.querySelector('input[name="show"]:checked').value;

function fillRow(row, texts) {
  [...$(row).querySelectorAll("td")].forEach((cell, i) => { cell.textContent = texts[i] ?? "–"; });
}

/** Draw the image, then ask the worker to find the nuclei with both methods. */
async function open(blob, name, sample = null) {
  const mine = ++job;
  current = null;
  $("csv").disabled = true;
  for (const row of ["row-v1", "row-v2"]) fillRow(row, []);
  fillRow("row-truth", ["–", "–", "–", ""]);
  $("note").textContent = "";
  let bitmap;
  try {
    bitmap = await createImageBitmap(blob);
  } catch {
    if (mine === job) $("status").textContent = "This file could not be read as an image.";
    return;
  }
  if (mine !== job) return;
  const width = Math.min(bitmap.width, MAX_SIDE), height = Math.min(bitmap.height, MAX_SIDE);
  const cut = width < bitmap.width || height < bitmap.height;
  canvas.width = width; canvas.height = height;
  ctx.drawImage(bitmap, Math.floor((width - bitmap.width) / 2), Math.floor((height - bitmap.height) / 2));
  const pixels = ctx.getImageData(0, 0, width, height);
  const title = `Tile ${name}` + (cut ? `, centre ${width} × ${height} pixels only` : "");
  current = { name, pixels };
  $("status").textContent = "Counting nuclei with version 1…";
  if (sample) {
    fillRow("row-truth", [`${sample.true_index.toFixed(1)}%`, sample.annotated, sample.true_positive, ""]);
    $("note").textContent = sample.note;
  }
  worker.onmessage = ({ data }) => {
    if (data.job !== job) return;
    current[data.method] = data;
    if (data.method === "v1") $("status").textContent = "Counting nuclei with version 2…";
    else {
      const failed = ["v1", "v2"].filter((m) => current[m].error);
      $("status").textContent = failed.length ? "Something went wrong while counting." : title;
    }
    render();
  };
  worker.postMessage({ job: mine, rgba: pixels.data, width, height, params });
}

/** Nuclei of one method with the positive call at the current slider position. */
function called(method) {
  const cut1 = Number($("cutoff1").value), cut2 = Number($("cutoff2").value);
  return current[method].nuclei.map((n) =>
    ({ ...n, positive: method === "v1" ? n.dab >= cut1 : n.probability >= cut2 }));
}

function render() {
  $("cutoff1Value").textContent = Number($("cutoff1").value).toFixed(3);
  $("cutoff2Value").textContent = `${Math.round(100 * $("cutoff2").value)}%`;
  if (!current) return;
  for (const method of ["v1", "v2"]) {
    if (!current[method]) continue;
    if (current[method].error) { fillRow(`row-${method}`, ["failed"]); continue; }
    const s = summarize(called(method), params);
    fillRow(`row-${method}`, s.nuclei
      ? [`${s.labeling_index.toFixed(1)}%`, s.nuclei, s.positive, s.h_score.toFixed(0)] : ["none", 0, 0, "none"]);
  }
  const method = shown(), found = current[method];
  $("csv").disabled = !found?.nuclei?.length;
  drawOutlines(found?.nuclei ? { labels: found.labels, nuclei: called(method) } : null);
}

function drawOutlines(found) {
  const { width: w, height: h, data } = current.pixels;
  const out = new ImageData(new Uint8ClampedArray(data), w, h);
  if (found) {
    const { labels, nuclei } = found;
    for (let p = 0; p < labels.length; p++) {
      const id = labels[p];
      if (!id) continue;
      const x = p % w;
      const edge = (x > 0 && labels[p - 1] !== id) || (x < w - 1 && labels[p + 1] !== id) ||
        (p >= w && labels[p - w] !== id) || (p < w * (h - 1) && labels[p + w] !== id);
      if (edge) out.data.set(nuclei[id - 1].positive ? RED : BLUE, 4 * p);
    }
  }
  ctx.putImageData(out, 0, 0);
}

function downloadCsv() {
  const method = shown();
  const rows = called(method).map((n, i) =>
    [method, i + 1, n.col.toFixed(1), n.row.toFixed(1), n.area, n.dab.toFixed(4), n.positive ? 1 : 0].join(","));
  const url = URL.createObjectURL(new Blob([["method,id,x,y,area_px,mean_dab,positive", ...rows].join("\n") + "\n"],
    { type: "text/csv" }));
  Object.assign(document.createElement("a"), { href: url, download: `nuclei_${method}.csv` }).click();
  URL.revokeObjectURL(url);
}

function press(button) {
  for (const b of $("samples").children) b.setAttribute("aria-pressed", String(b === button));
}

function cell(tag, text, small) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (small) el.append(Object.assign(document.createElement("small"), { textContent: small }));
  return el;
}

/** The accuracy table comes from results/v2/metrics.json, copied by scripts/build_web.py. */
function showAccuracy({ rows, caveats }) {
  const head = document.createElement("tr");
  head.append(...["Test set", "Version 1", "Version 2"].map((t) => cell("th", t)));
  $("accuracy").tHead.append(head);
  for (const r of rows) {
    const row = document.createElement("tr");
    const range = ([a, b]) => `95% interval ${a.toFixed(1)} to ${b.toFixed(1)}`;
    row.append(cell("th", r.title, r.size), cell("td", r.v1.mae.toFixed(1), range(r.v1.interval)),
      cell("td", r.net.mae.toFixed(1), range(r.net.interval)));
    $("accuracy").tBodies[0].append(row);
  }
  $("caveats").append(...caveats.map((t) => cell("li", t)));
}

async function start() {
  const [p, net, samples, study] = await Promise.all(
    ["params.json", "model/net_params.json", "samples/index.json", "study.json"].map(getJson));
  params = p;
  $("cutoff1").value = params.dab_positive;
  $("cutoff2").value = net.positive;
  showAccuracy(study.accuracy);
  startFields(study.fields);
  for (const sample of samples) {
    const src = `samples/${sample.name}.png`;
    const button = document.createElement("button");
    button.type = "button";
    button.append(Object.assign(document.createElement("img"), { src, alt: "" }), sample.label,
      Object.assign(document.createElement("small"), { textContent: sample.kind }));
    button.addEventListener("click", async () => {
      press(button);
      open(await (await fetch(src)).blob(), sample.label, sample);
    });
    $("samples").append(button);
  }
  $("file").addEventListener("change", ({ target }) => {
    if (target.files[0]) { press(null); open(target.files[0], target.files[0].name); }
    target.value = "";
  });
  for (const id of ["cutoff1", "cutoff2"]) $(id).addEventListener("input", render);
  for (const radio of document.querySelectorAll('input[name="show"]')) radio.addEventListener("change", render);
  $("csv").addEventListener("click", downloadCsv);
  $("samples").children[0].click();
}

start().catch(() => { $("status").textContent = "The page could not load its files. Please reload."; });
