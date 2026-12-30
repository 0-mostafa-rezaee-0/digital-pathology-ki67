// Runs the slow steps off the main thread so the page stays responsive.
import { findNuclei } from "./ihc.mjs";
import { findNucleiNet, halfToFloat } from "./net.mjs";

const json = async (url) => (await get(url)).json();
async function get(url) {
  const reply = await fetch(url);
  if (!reply.ok) throw new Error(`${url}: ${reply.status}`);
  return reply;
}

let model;
function loadModel() {
  model ??= Promise.all([json("model/ki67_net.json"), get("model/ki67_net.bin"), json("model/net_params.json")])
    .then(async ([layout, weights, params]) =>
      ({ net: { ...layout, weights: halfToFloat(await weights.arrayBuffer()) }, params }));
  model.catch(() => { model = undefined; }); // a failed download may be tried again
  return model;
}

self.onmessage = async ({ data: { job, rgba, width, height, params } }) => {
  // Version 1 is ready first; send it without waiting for the network.
  for (const [method, run] of [
    ["v1", async () => findNuclei(rgba, width, height, params)],
    ["v2", async () => {
      const { net, params: settings } = await loadModel();
      return findNucleiNet(rgba, width, height, net, settings, params);
    }],
  ]) {
    try {
      self.postMessage({ job, method, ...await run() });
    } catch (error) {
      self.postMessage({ job, method, error: String(error) });
    }
  }
};
