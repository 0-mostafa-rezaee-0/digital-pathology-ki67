// Browser twin of src/dpscore (Python). Same steps, same numbers.
// tests/test_web_parity.py runs both on the same tiles and compares them.

const HEMATOXYLIN = [0.65, 0.70, 0.29];
const DAB = [0.27, 0.57, 0.78];
const N4 = [[-1, 0], [0, -1], [0, 1], [1, 0]];

const unit = (v) => {
  const n = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
  return v.map((x) => x / n);
};
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0],
];

function invert3(m) {
  const [[a, b, c], [d, e, f], [g, h, i]] = m;
  const A = e * i - f * h, B = f * g - d * i, C = d * h - e * g;
  const det = a * A + b * B + c * C;
  return [
    [A / det, (c * h - b * i) / det, (b * f - c * e) / det],
    [B / det, (a * i - c * g) / det, (c * d - a * f) / det],
    [C / det, (b * g - a * h) / det, (a * e - b * d) / det],
  ];
}

/** rgba: Uint8 array from a canvas. Returns {hema, dab} as Float64Array. */
export function separate(rgba, n, whitePercentile) {
  const rank = Math.floor((n - 1) * whitePercentile / 100);
  const white = [0, 1, 2].map((ch) => {
    const hist = new Uint32Array(256);
    for (let p = 0; p < n; p++) hist[rgba[4 * p + ch]]++;
    let seen = 0, v = 0;
    for (; v < 256; v++) { seen += hist[v]; if (seen > rank) break; }
    return Math.max(v, 1);
  });
  // One table per channel: pixel value -> optical density.
  const od = white.map((w) => Float64Array.from({ length: 256 }, (_, v) =>
    Math.max(-Math.log10(Math.max(v, 1) / w), 0)));
  const h = unit(HEMATOXYLIN), d = unit(DAB);
  const inv = invert3([h, d, unit(cross(h, d))]);
  const hema = new Float64Array(n), dab = new Float64Array(n);
  for (let p = 0; p < n; p++) {
    const r = od[0][rgba[4 * p]], g = od[1][rgba[4 * p + 1]], b = od[2][rgba[4 * p + 2]];
    hema[p] = Math.max(r * inv[0][0] + g * inv[1][0] + b * inv[2][0], 0);
    dab[p] = Math.max(r * inv[0][1] + g * inv[1][1] + b * inv[2][1], 0);
  }
  return { hema, dab };
}

export function gaussian(img, w, h, sigma) {
  const r = Math.ceil(3 * sigma);
  const k = Float64Array.from({ length: 2 * r + 1 }, (_, i) =>
    Math.exp(-((i - r) ** 2) / (2 * sigma * sigma)));
  const sum = k.reduce((a, b) => a + b, 0);
  for (let i = 0; i < k.length; i++) k[i] /= sum;
  const clamp = (v, hi) => (v < 0 ? 0 : v > hi ? hi : v);
  const tmp = new Float64Array(w * h), out = new Float64Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let s = 0;
    for (let i = -r; i <= r; i++) s += k[i + r] * img[y * w + clamp(x + i, w - 1)];
    tmp[y * w + x] = s;
  }
  for (let y = 0; y < h; y++) for (let i = -r; i <= r; i++) {
    const row = clamp(y + i, h - 1) * w, weight = k[i + r];
    for (let x = 0; x < w; x++) out[y * w + x] += weight * tmp[row + x];
  }
  return out;
}

/** Connected components of a 0/1 mask. */
export function label(mask, w, h, eight = false) {
  const lab = new Int32Array(w * h), areas = [0], stack = [];
  const steps = eight ? [...N4, [-1, -1], [-1, 1], [1, -1], [1, 1]] : N4;
  for (let s = 0; s < w * h; s++) {
    if (!mask[s] || lab[s]) continue;
    const id = areas.length;
    areas.push(0); lab[s] = id; stack.push(s);
    while (stack.length) {
      const p = stack.pop(), y = Math.floor(p / w), x = p - y * w;
      areas[id]++;
      for (const [dy, dx] of steps) {
        const yy = y + dy, xx = x + dx, q = yy * w + xx;
        if (yy >= 0 && yy < h && xx >= 0 && xx < w && mask[q] && !lab[q]) { lab[q] = id; stack.push(q); }
      }
    }
  }
  return { lab, areas };
}

function fillHoles(mask, w, h) {
  const { lab, areas } = label(mask.map((v) => 1 - v), w, h);
  const open = new Uint8Array(areas.length);
  for (let x = 0; x < w; x++) { open[lab[x]] = 1; open[lab[(h - 1) * w + x]] = 1; }
  for (let y = 0; y < h; y++) { open[lab[y * w]] = 1; open[lab[y * w + w - 1]] = 1; }
  return mask.map((v, p) => (v || !open[lab[p]] ? 1 : 0));
}

function open3x3(mask, w, h) {
  const er = new Uint8Array(w * h), out = new Uint8Array(w * h);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    let all = 1;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) all &= mask[(y + dy) * w + x + dx];
    er[y * w + x] = all;
  }
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    if (!er[y * w + x]) continue;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) out[(y + dy) * w + x + dx] = 1;
  }
  return out;
}

function nuclearMask(nuclear, w, h, p) {
  const s = gaussian(nuclear, w, h, p.smooth), bg = gaussian(nuclear, w, h, p.local);
  let mask = new Uint8Array(w * h);
  for (let i = 0; i < mask.length; i++) mask[i] = Math.round((s[i] - bg[i]) * 1e9) / 1e9 > p.offset ? 1 : 0;
  mask = open3x3(fillHoles(mask, w, h), w, h);
  const { lab, areas } = label(mask, w, h);
  return mask.map((v, i) => (v && areas[lab[i]] >= p.min_area ? 1 : 0));
}

/** Squared distance transform of one line (Felzenszwalb & Huttenlocher). */
function edt1d(f, n, out) {
  const v = new Int32Array(n), z = new Float64Array(n + 1);
  let k = 0;
  z[0] = -Infinity; z[1] = Infinity;
  for (let q = 1; q < n; q++) {
    let s;
    do {
      const r = v[k];
      s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r);
    } while (s <= z[k] && --k > -1);
    k++; v[k] = q; z[k] = s; z[k + 1] = Infinity;
  }
  k = 0;
  for (let q = 0; q < n; q++) {
    while (z[k + 1] < q) k++;
    out[q] = (q - v[k]) ** 2 + f[v[k]];
  }
}

/** Distance to background; the tile border itself does not count as background. */
function distance(mask, w, h) {
  const W = w + 2, H = h + 2, BIG = 1e12;
  const g = new Float64Array(W * H);
  const clamp = (v, hi) => Math.min(Math.max(v, 0), hi);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    g[y * W + x] = mask[clamp(y - 1, h - 1) * w + clamp(x - 1, w - 1)] ? BIG : 0;
  }
  const col = new Float64Array(H), colOut = new Float64Array(H), rowOut = new Float64Array(W);
  for (let x = 0; x < W; x++) {
    for (let y = 0; y < H; y++) col[y] = g[y * W + x];
    edt1d(col, H, colOut);
    for (let y = 0; y < H; y++) g[y * W + x] = colOut[y];
  }
  const out = new Float64Array(w * h);
  for (let y = 1; y <= h; y++) {
    edt1d(g.subarray(y * W, y * W + W), W, rowOut);
    for (let x = 1; x <= w; x++) out[(y - 1) * w + x - 1] = rowOut[x] >= BIG / 2 ? 1 : Math.sqrt(rowOut[x]);
  }
  return out;
}

export function maxFilter(img, w, h, r) {
  const tmp = new Float64Array(w * h), out = new Float64Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let m = -1;
    for (let i = Math.max(0, x - r); i <= Math.min(w - 1, x + r); i++) m = Math.max(m, img[y * w + i]);
    tmp[y * w + x] = m;
  }
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let m = -1;
    for (let i = Math.max(0, y - r); i <= Math.min(h - 1, y + r); i++) m = Math.max(m, tmp[i * w + x]);
    out[y * w + x] = m;
  }
  return out;
}

/** Smallest height first; equal heights leave in the order they came. */
class Heap {
  constructor() { this.a = []; this.count = 0; }
  static less(p, q) { return p[0] < q[0] || (p[0] === q[0] && p[1] < q[1]); }
  push(height, pixel) {
    const a = this.a;
    let i = a.push([height, this.count++, pixel]) - 1;
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (!Heap.less(a[i], a[up])) break;
      [a[i], a[up]] = [a[up], a[i]]; i = up;
    }
  }
  pop() {
    const a = this.a, top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last;
      for (let i = 0; ;) {
        let c = 2 * i + 1;
        if (c >= a.length) break;
        if (c + 1 < a.length && Heap.less(a[c + 1], a[c])) c++;
        if (!Heap.less(a[c], a[i])) break;
        [a[i], a[c]] = [a[c], a[i]]; i = c;
      }
    }
    return top[2];
  }
}

/** Watershed: grow the seeds downhill from the peaks of d, inside the mask. */
export function flood(d, labels, mask, w, h) {
  const heap = new Heap();
  for (let i = 0; i < labels.length; i++) if (labels[i]) heap.push(-d[i], i);
  while (heap.a.length) {
    const i = heap.pop(), y = Math.floor(i / w), x = i - y * w;
    for (const [dy, dx] of N4) {
      const yy = y + dy, xx = x + dx, q = yy * w + xx;
      if (yy >= 0 && yy < h && xx >= 0 && xx < w && mask[q] && !labels[q]) {
        labels[q] = labels[i];
        heap.push(-d[q], q);
      }
    }
  }
  return labels;
}

function splitTouching(mask, w, h, p) {
  const d = gaussian(distance(mask, w, h), w, h, p.seed_smooth).map((v) => Math.round(v * 1e6) / 1e6);
  const top = maxFilter(d, w, h, p.seed_radius);
  const labels = label(mask.map((v, i) => (v && d[i] === top[i] ? 1 : 0)), w, h, true).lab;
  return flood(d, labels, mask, w, h);
}

/** Find nuclei and measure them. The slow part; run once per image. */
export function findNuclei(rgba, w, h, p) {
  const { hema, dab } = separate(rgba, w * h, p.white_percentile);
  const mask = nuclearMask(hema.map((v, i) => v + dab[i]), w, h, p);
  const raw = splitTouching(mask, w, h, p);
  const area = [], sr = [], sc = [], sd = [];
  for (let i = 0; i < raw.length; i++) {
    const id = raw[i];
    if (!id) continue;
    const y = Math.floor(i / w);
    area[id] = (area[id] || 0) + 1;
    sr[id] = (sr[id] || 0) + y;
    sc[id] = (sc[id] || 0) + i - y * w;
    sd[id] = (sd[id] || 0) + dab[i];
  }
  const renumber = [0], nuclei = [];
  for (let id = 1; id < area.length; id++) {
    if (!(area[id] >= p.min_area)) continue;
    renumber[id] = nuclei.push({ row: sr[id] / area[id], col: sc[id] / area[id], area: area[id], dab: sd[id] / area[id] });
  }
  return { labels: raw.map((id) => renumber[id] || 0), nuclei };
}

/** Turn measurements into scores. Fast; run again whenever a cut-off moves.
 *  Version 2 nuclei bring their own call in `positive`; version 1 compares `dab` with the cut-off. */
export const isPositive = (nucleus, p) => nucleus.positive ?? nucleus.dab >= p.dab_positive;

export function summarize(nuclei, p) {
  let weak = 0, moderate = 0, strong = 0;
  for (const nucleus of nuclei) {
    if (!isPositive(nucleus, p)) continue;
    const { dab } = nucleus;
    if (dab >= p.dab_strong) strong++;
    else if (dab >= p.dab_moderate) moderate++;
    else weak++;
  }
  const n = nuclei.length, positive = weak + moderate + strong;
  return {
    nuclei: n, positive, negative: n - positive, weak, moderate, strong,
    labeling_index: n ? (100 * positive) / n : null,
    h_score: n ? (100 * (weak + 2 * moderate + 3 * strong)) / n : null,
  };
}
