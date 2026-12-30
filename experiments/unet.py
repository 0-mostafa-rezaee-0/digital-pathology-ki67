"""A small U-Net: about half a million weights, so it can run inside a web page."""

import torch
from torch import nn


def block(a, b, n=2):
    layers = []
    for i in range(n):
        layers += [nn.Conv2d(a if i == 0 else b, b, 3, padding=1, bias=False),
                   nn.BatchNorm2d(b), nn.ReLU(inplace=True)]
    return nn.Sequential(*layers)


class SmallUNet(nn.Module):
    """Three input channels, three output maps (inside, centre, positive) before the sigmoid."""

    def __init__(self, widths=(16, 24, 48, 80, 112)):
        super().__init__()
        self.down = nn.ModuleList()
        previous = 3
        for w in widths:
            self.down.append(block(previous, w))
            previous = w
        self.up = nn.ModuleList()
        for w in reversed(widths[:-1]):
            self.up.append(block(previous + w, w, 1 if w == widths[0] else 2))
            previous = w
        self.head = nn.Conv2d(previous, 3, 1)

    def forward(self, x):
        skips = []
        for i, layer in enumerate(self.down):
            x = layer(x if i == 0 else nn.functional.max_pool2d(x, 2))
            skips.append(x)
        for layer, skip in zip(self.up, reversed(skips[:-1]), strict=True):
            x = nn.functional.interpolate(x, scale_factor=2.0, mode="nearest")
            x = layer(torch.cat([x, skip], 1))
        return self.head(x)


class WithSigmoid(nn.Module):
    """What gets exported: maps between 0 and 1."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, image):
        return torch.sigmoid(self.net(image))
