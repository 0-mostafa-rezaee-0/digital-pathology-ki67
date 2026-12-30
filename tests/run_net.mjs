// Reads {w, h, rgba (base64), net, stain} on stdin, prints what web/net.mjs finds.
import { readFileSync } from "node:fs";
import { findNucleiNet, forward, halfToFloat, prepare } from "../web/net.mjs";
import { summarize } from "../web/ihc.mjs";

const { w, h, rgba, net, stain } = JSON.parse(readFileSync(0, "utf8"));
const file = (name) => readFileSync(new URL(`../web/model/${name}`, import.meta.url));
const bytes = file("ki67_net.bin");
const model = {
  ...JSON.parse(file("ki67_net.json")),
  weights: halfToFloat(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length)),
};
const pixels = new Uint8ClampedArray(Buffer.from(rgba, "base64"));
const start = performance.now();
const maps = forward(model, prepare(pixels, w, h));
const ms = performance.now() - start;
const { nuclei } = findNucleiNet(pixels, w, h, model, net, stain);
console.log(JSON.stringify({
  ms, shape: [maps.c, maps.h, maps.w], nuclei, summary: summarize(nuclei, stain),
  maps: Buffer.from(maps.data.buffer).toString("base64"),
}));
