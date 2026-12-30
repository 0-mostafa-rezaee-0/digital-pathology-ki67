// Use the page like a visitor would, in a simulated page (jsdom). No real browser is opened, so
// this checks the logic and the numbers on screen, not the layout or the colours.
//
//   npm install --no-save jsdom
//   node scripts/page_check.mjs
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { JSDOM } from "jsdom";

const WEB = fileURLToPath(new URL("../web/", import.meta.url));
const read = (name) => readFileSync(join(WEB, name));
const problems = [];
const check = (ok, text) => { console.log(ok ? "ok  " : "FAIL", text); if (!ok) problems.push(text); };

const { window } = new JSDOM(read("index.html").toString(), { url: "http://localhost/" });
const { document } = window;
const $ = (id) => document.getElementById(id);

/** PNG -> RGBA with the Python that is already needed for the project. */
function decode(path) {
  const python = process.env.PYTHON ?? "python3";
  const out = execFileSync(python, ["-c", "import sys;from PIL import Image;i=Image.open(sys.argv[1]).convert('RGBA');sys.stdout.buffer.write(i.width.to_bytes(4,'little')+i.height.to_bytes(4,'little')+i.tobytes())", path], { maxBuffer: 1 << 28 });
  return { width: out.readUInt32LE(0), height: out.readUInt32LE(4), data: new Uint8ClampedArray(out.subarray(8)) };
}

// The few browser features that jsdom does not have.
let painted = null, drawn = null, saved = null;
globalThis.document = document;
globalThis.ImageData = class { constructor(data, width, height) { Object.assign(this, { data, width, height }); } };
globalThis.createImageBitmap = async (blob) => { if (!blob.pixels) throw new Error("not an image"); return blob.pixels; };
window.HTMLCanvasElement.prototype.getContext = () => ({
  drawImage: (bitmap) => { drawn = bitmap; }, getImageData: () => drawn, putImageData: (image) => { painted = image; },
});
window.HTMLAnchorElement.prototype.click = function () { saved.name = this.download; };
URL.createObjectURL = (blob) => { saved = { blob }; return "blob:x"; };
URL.revokeObjectURL = () => {};
globalThis.fetch = async (url) => {
  try {
    const body = read(url);
    return { ok: true, json: async () => JSON.parse(body), blob: async () => ({ pixels: decode(join(WEB, url)) }),
      arrayBuffer: async () => body.buffer.slice(body.byteOffset, body.byteOffset + body.length) };
  } catch { return { ok: false, status: 404 }; }
};
globalThis.self = { postMessage: (data) => setTimeout(() => page.onmessage?.({ data })) };
let page = {};
globalThis.Worker = class { constructor() { page = this; } postMessage(data) { self.onmessage({ data }); } };

await import(new URL("worker.mjs", `file://${WEB}`));
await import(new URL("app.mjs", `file://${WEB}`));

async function until(test, what) {
  for (let i = 0; i < 600; i++) { if (test()) return; await new Promise((r) => setTimeout(r, 50)); }
  throw new Error(`waited too long for: ${what}`);
}
const row = (id) => [...$(id).querySelectorAll("td")].map((c) => c.textContent);
const status = (text) => until(() => $("status").textContent === text, text);
const set = (selector, value) => {
  const el = document.querySelector(selector);
  if (el.type === "radio") el.checked = true; else el.value = value;
  el.dispatchEvent(new window.Event(el.type === "radio" ? "change" : "input"));
};
const sendFile = (file) => {
  Object.defineProperty($("file"), "files", { value: [file], configurable: true });
  $("file").dispatchEvent(new window.Event("change"));
};

const samples = JSON.parse(read("samples/index.json"));
await status(`Tile ${samples[0].label}`);
for (const [i, sample] of samples.entries()) {
  $("samples").children[i].click();
  await status(`Tile ${sample.label}`);
  const truth = row("row-truth")[0];
  console.log("    ", sample.label.padEnd(26), "version 1", row("row-v1")[0].padEnd(6), "version 2", row("row-v2")[0].padEnd(6), "annotated", truth);
  if (truth !== `${sample.true_index.toFixed(1)}%`) check(false, `truth of ${sample.label}`);
}
check($("accuracy").querySelectorAll("tbody tr").length === 3, "accuracy table has three test sets");

const brown = Number(row("row-v1")[2]);
set("#cutoff1", "0.5");
check(Number(row("row-v1")[2]) < brown, "a higher brown cut-off gives fewer brown nuclei in version 1");
$("csv").click();
const lines = (await saved.blob.text()).trim().split("\n");
check(saved.name === "nuclei_v2.csv" && lines.length === Number(row("row-v2")[1]) + 1, `CSV has one line per nucleus (${lines.length - 1})`);

const reds = () => { let n = 0; for (let p = 0; p < painted.data.length; p += 4) n += painted.data[p] === 220 && painted.data[p + 1] === 30 && painted.data[p + 2] === 30; return n; };
check(reds() > 0, "outlines are drawn");
set('input[name="show"][value="none"]');
check(reds() === 0, "outlines can be switched off");
set('input[name="show"][value="v1"]');

for (const tissue of ["Lung", "Bladder"]) for (const source of ["truth", "v1", "net"]) {
  set(`input[name="tissue"][value="${tissue}"]`); set(`input[name="source"][value="${source}"]`);
  console.log("    ", tissue, source, "whole area", $("global").textContent, "hotspot", $("hotspot").textContent, "luck", $("luck").textContent);
  if (document.querySelectorAll("#map .hot").length !== 1) check(false, "one hotspot");
}
$("map").children[0].click();
check($("fieldNote").textContent.startsWith("Field at"), "a field shows its counts");

sendFile({ name: "notes.png" });
await until(() => $("status").textContent.includes("could not be read"), "message about a broken file");
check(true, "a broken file gives a clear message");
const { width, height, data } = decode(join(WEB, "samples", `${samples[0].name}.png`));
sendFile({ name: "mine.png", pixels: { width, height, data } });
await status("Tile mine.png");
check(row("row-truth")[0] === "–", "an own image shows no annotation");
console.log(problems.length ? `${problems.length} problems` : "all good");
process.exit(problems.length ? 1 : 0);
