// Version 2 in the browser: a small U-Net written out in plain JavaScript, no library.
// Twin of src/dpscore/net.py. tests/test_net_parity.py runs both and compares them.
import { flood, gaussian, label, maxFilter, separate } from "./ihc.mjs";

const MULTIPLE = 16;

/** Half-precision bytes -> Float32Array. */
export function halfToFloat(buffer) {
  const half = new Uint16Array(buffer), out = new Float32Array(half.length);
  for (let i = 0; i < half.length; i++) {
    const v = half[i], sign = v & 0x8000 ? -1 : 1, e = (v >> 10) & 31, m = v & 1023;
    out[i] = sign * (e === 0 ? m * 2 ** -24 : (1 + m / 1024) * 2 ** (e - 15));
  }
  return out;
}

/** An image with several channels: {c, h, w, data}, stored one channel after the other. */
const blank = (c, h, w) => ({ c, h, w, data: new Float32Array(c * h * w) });

/** 3 x 3 convolution with zero padding, then ReLU. */
function conv3(x, weight, bias) {
  const { c, h, w } = x, size = h * w, outC = bias.length, out = blank(outC, h, w);
  // Add a border of zeros so that the inner loop needs no special cases.
  const W = w + 2, P = new Float32Array(c * (h + 2) * W);
  for (let i = 0; i < c; i++) for (let y = 0; y < h; y++) {
    P.set(x.data.subarray(i * size + y * w, i * size + (y + 1) * w), i * (h + 2) * W + (y + 1) * W + 1);
  }
  for (let o = 0; o < outC; o++) {
    const target = out.data.subarray(o * size, (o + 1) * size).fill(bias[o]);
    for (let i = 0; i < c; i++) {
      const k = 9 * (o * c + i), base = i * (h + 2) * W;
      const a = weight[k], b = weight[k + 1], d = weight[k + 2], e = weight[k + 3], f = weight[k + 4],
        g = weight[k + 5], m = weight[k + 6], n = weight[k + 7], q = weight[k + 8];
      for (let y = 0; y < h; y++) {
        let r0 = base + y * W, r1 = r0 + W, r2 = r1 + W, t = y * w;
        for (const end = t + w; t < end; t++, r0++, r1++, r2++) {
          target[t] += a * P[r0] + b * P[r0 + 1] + d * P[r0 + 2] + e * P[r1] + f * P[r1 + 1] +
            g * P[r1 + 2] + m * P[r2] + n * P[r2 + 1] + q * P[r2 + 2];
        }
      }
    }
    for (let t = 0; t < size; t++) if (target[t] < 0) target[t] = 0;
  }
  return out;
}

function pool2(x) {
  const out = blank(x.c, x.h / 2, x.w / 2), { h, w } = out;
  for (let i = 0; i < x.c; i++) for (let y = 0; y < h; y++) for (let k = 0; k < w; k++) {
    const p = i * x.h * x.w + 2 * y * x.w + 2 * k, d = x.data;
    out.data[(i * h + y) * w + k] = Math.max(d[p], d[p + 1], d[p + x.w], d[p + x.w + 1]);
  }
  return out;
}

/** Double the size of x and stack the skip connection behind it. */
function upJoin(x, skip) {
  const out = blank(x.c + skip.c, skip.h, skip.w), { h, w } = skip;
  for (let i = 0; i < x.c; i++) for (let y = 0; y < h; y++) for (let k = 0; k < w; k++) {
    out.data[(i * h + y) * w + k] = x.data[(i * x.h + (y >> 1)) * x.w + (k >> 1)];
  }
  out.data.set(skip.data, x.c * h * w);
  return out;
}

/** 1 x 1 convolution, then the sigmoid: the three output maps. */
function head(x, weight, bias) {
  const size = x.h * x.w, out = blank(bias.length, x.h, x.w);
  for (let o = 0; o < bias.length; o++) for (let t = 0; t < size; t++) {
    let s = bias[o];
    for (let i = 0; i < x.c; i++) s += weight[o * x.c + i] * x.data[i * size + t];
    out.data[o * size + t] = 1 / (1 + Math.exp(-s));
  }
  return out;
}

/** Run the network. `model` = {layers: [[kind, in, out], ...], weights: Float32Array}. */
export function forward(model, input) {
  let at = 0, x = input;
  const skips = [];
  const take = (n) => model.weights.subarray(at, (at += n));
  for (const [kind, a, b] of model.layers) {
    if (kind === "conv") { const k = take(a * b * 9); x = conv3(x, k, take(b)); }
    else if (kind === "skip") skips.push(x);
    else if (kind === "pool") x = pool2(x);
    else if (kind === "up") x = upJoin(x, skips.pop());
    else if (kind === "head") { const k = take(a * b); x = head(x, k, take(b)); }
    else throw new Error(`unknown layer ${kind}`);
  }
  return x;
}

/** Halve, white balance and pad the image, as dpscore.net.prepare does. */
export function prepare(rgba, width, height) {
  const h = height >> 1, w = width >> 1, n = width * height, rank = Math.floor((n - 1) * 0.95);
  const H = Math.ceil(h / MULTIPLE) * MULTIPLE, W = Math.ceil(w / MULTIPLE) * MULTIPLE, x = blank(3, H, W);
  for (let c = 0; c < 3; c++) {
    const hist = new Uint32Array(256);
    for (let p = 0; p < n; p++) hist[rgba[4 * p + c]]++;
    let white = 0;
    for (let seen = 0; white < 256; white++) { seen += hist[white]; if (seen > rank) break; }
    white = Math.max(white, 1);
    for (let y = 0; y < H; y++) for (let k = 0; k < W; k++) {
      const p = 4 * (2 * Math.min(y, h - 1) * width + 2 * Math.min(k, w - 1)) + c, row = 4 * width;
      const mean = (rgba[p] + rgba[p + 4] + rgba[p + row] + rgba[p + row + 4]) / 4;
      x.data[(c * H + y) * W + k] = Math.min(mean / white, 1);
    }
  }
  return x;
}

/** Same answer format as findNuclei in ihc.mjs, plus `positive` for every nucleus. */
export function findNucleiNet(rgba, width, height, model, p, stain) {
  const maps = forward(model, prepare(rgba, width, height));
  const h = height >> 1, w = width >> 1, n = h * w;
  const cut = (m) => {
    const out = new Float64Array(n);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[y * w + x] = maps.data[(m * maps.h + y) * maps.w + x];
    return out;
  };
  const inside = cut(0), positive = cut(2);
  const mask = Uint8Array.from(inside, (v) => (v > p.inside ? 1 : 0));
  const d = gaussian(cut(1), w, h, p.seed_smooth).map((v) => Math.round(v * 1e6) / 1e6);
  const top = maxFilter(d, w, h, p.seed_radius);
  const seeds = label(mask.map((v, i) => (v && d[i] === top[i] && d[i] >= p.seed_height ? 1 : 0)), w, h, true).lab;
  const raw = flood(d, seeds, mask, w, h);
  const { dab } = separate(rgba, width * height, stain.white_percentile);
  const area = [], sr = [], sc = [], sd = [], sp = [];
  for (let i = 0; i < n; i++) {
    const id = raw[i];
    if (!id) continue;
    const y = Math.floor(i / w), x = i - y * w, q = 2 * y * width + 2 * x;
    if (!area[id]) area[id] = sr[id] = sc[id] = sd[id] = sp[id] = 0;
    area[id]++; sr[id] += y; sc[id] += x; sp[id] += positive[i];
    sd[id] += (dab[q] + dab[q + 1] + dab[q + width] + dab[q + width + 1]) / 4;
  }
  const renumber = [0], nuclei = [];
  for (let id = 1; id < area.length; id++) {
    if (!(area[id] >= p.min_area)) continue;
    const a = area[id], probability = sp[id] / a;
    renumber[id] = nuclei.push({ row: 2 * sr[id] / a + 0.5, col: 2 * sc[id] / a + 0.5, area: 4 * a,
      dab: sd[id] / a, probability, positive: probability >= p.positive });
  }
  const labels = new Int32Array(width * height);
  for (let y = 0; y < 2 * h; y++) for (let x = 0; x < 2 * w; x++) {
    labels[y * width + x] = renumber[raw[(y >> 1) * w + (x >> 1)]] || 0;
  }
  return { labels, nuclei };
}
