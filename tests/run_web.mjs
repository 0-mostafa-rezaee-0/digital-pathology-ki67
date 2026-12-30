// Reads {w, h, rgba (base64), params} on stdin, prints the browser code's result.
import { readFileSync } from "node:fs";
import { findNuclei, summarize } from "../web/ihc.mjs";

const { w, h, rgba, params } = JSON.parse(readFileSync(0, "utf8"));
const { nuclei } = findNuclei(new Uint8ClampedArray(Buffer.from(rgba, "base64")), w, h, params);
console.log(JSON.stringify({ nuclei, summary: summarize(nuclei, params) }));
