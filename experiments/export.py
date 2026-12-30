"""Save a trained network for Python (ONNX) and for the web page (plain weights).

    python experiments/export.py NET.pt

Weights are rounded to 16 bits first, so both files hold exactly the same numbers.
"""

import json
import sys

import numpy as np
import torch
from torch import nn
from torch.nn.utils.fusion import fuse_conv_bn_eval
from unet import SmallUNet, WithSigmoid

from data import ROOT


def merge(layer):
    """Fold every batch normalisation into the convolution before it."""
    parts = []
    for part in layer:
        if isinstance(part, nn.BatchNorm2d):
            parts[-1] = fuse_conv_bn_eval(parts[-1], part)
        else:
            parts.append(part)
    return nn.Sequential(*parts)


def load(path):
    net = SmallUNet()
    net.load_state_dict(torch.load(path, weights_only=True)["weights"])
    net.eval()
    net.down = nn.ModuleList(merge(x) for x in net.down)
    net.up = nn.ModuleList(merge(x) for x in net.up)
    for p in net.parameters():
        p.data = p.data.half().float()
    return net


def flatten(net):
    """Layer list and weights in the order web/net.mjs reads them."""
    layers, weights = [], []

    def add(kind, conv):
        layers.append([kind, conv.in_channels, conv.out_channels])
        weights.extend([conv.weight.detach().numpy().ravel(), conv.bias.detach().numpy()])

    for i, block in enumerate(net.down):
        if i:
            layers.extend([["skip"], ["pool"]])
        for part in block:
            if isinstance(part, nn.Conv2d):
                add("conv", part)
    for block in net.up:
        layers.append(["up"])
        for part in block:
            if isinstance(part, nn.Conv2d):
                add("conv", part)
    add("head", net.head)
    return layers, np.concatenate(weights).astype("<f2")


def main(path):
    net = load(path)
    (ROOT / "models").mkdir(exist_ok=True)
    side = torch.export.Dim("side", min=1, max=256)
    other = torch.export.Dim("other", min=1, max=256)
    torch.onnx.export(
        WithSigmoid(net),
        (torch.zeros(1, 3, 64, 96),),
        str(ROOT / "models" / "ki67_net.onnx"),
        input_names=["image"],
        output_names=["maps"],
        external_data=False,
        dynamo=True,
        dynamic_shapes={"image": {2: 16 * side, 3: 16 * other}},
    )
    layers, weights = flatten(net)
    (ROOT / "web" / "model").mkdir(exist_ok=True)
    weights.tofile(ROOT / "web" / "model" / "ki67_net.bin")
    (ROOT / "web" / "model" / "ki67_net.json").write_text(
        json.dumps({"layers": layers, "weights": len(weights)}) + "\n"
    )
    print(len(weights), "weights")


if __name__ == "__main__":
    main(sys.argv[1])
