"""Train the small network on the development pool. Never reads a test set.

python experiments/train.py TRAIN.npz OUTPUT.pt [--steps 4500] [--seed 0] [--threads 4]
"""

import argparse
import copy
import json
import math
import time

import numpy as np
import torch
from torch.nn import functional as F
from unet import SmallUNet

from data import HOLDOUT, ROOT, parse  # noqa: F401  (ROOT puts src/ on the path)
from dpscore.net import NetParams, mean_per_label, nuclei_from_maps
from dpscore.stain import stain_matrix

STAIN = torch.tensor(stain_matrix(), dtype=torch.float32)
UNMIX = torch.linalg.inv(STAIN)


def u(n, lo, hi):
    return torch.empty(n, 1, 1, 1).uniform_(lo, hi)


def recolour(x):
    """Pretend another lab stained and scanned the tile. x is (n, 3, h, w) in 0..1."""
    n = len(x)
    od = -torch.log10(x.clamp(1 / 255, 1)).permute(0, 2, 3, 1)
    dyes = (od @ UNMIX).permute(0, 3, 1, 2)
    gain = torch.stack([u(n, 0.6, 1.5), u(n, 0.7, 1.5), u(n, 0.5, 1.5)], 1)[:, :, 0]
    dyes = dyes * gain
    # Brown haze between the cells, as in badly blocked stains, for a third of the tiles.
    haze = (
        F.interpolate(
            torch.rand(n, 1, 5, 5), size=x.shape[-2:], mode="bicubic", align_corners=False
        ).clamp(0, 1)
        * u(n, 0, 0.18)
        * (torch.rand(n, 1, 1, 1) < 0.35)
    )
    dyes = dyes + torch.cat([torch.zeros_like(haze), haze, torch.zeros_like(haze)], 1)
    x = 10 ** -(dyes.permute(0, 2, 3, 1) @ STAIN).permute(0, 3, 1, 2)
    x = x * torch.empty(n, 3, 1, 1).uniform_(0.88, 1.05)
    blur = torch.rand(n) < 0.35
    if blur.any():
        s = float(torch.empty(1).uniform_(0.4, 1.3))
        g = torch.exp(-(torch.arange(-3, 4.0) ** 2) / (2 * s * s))
        k = (g[:, None] * g[None] / g.sum() ** 2).expand(3, 1, 7, 7)
        x[blur] = F.conv2d(F.pad(x[blur], (3,) * 4, mode="replicate"), k, groups=3)
    return (x + torch.randn_like(x) * u(n, 0, 0.02)).clamp(0, 1)


def white_balance(x):
    """Same rule as dpscore.stain.background_white: divide by the 95th percentile."""
    flat = x.flatten(2)
    white = flat.kthvalue(int((flat.shape[2] - 1) * 0.95) + 1, dim=2).values
    return (x / white[..., None, None].clamp(min=1 / 255)).clamp(max=1)


def batch(x, y, size):
    """Random flips, turns, zooms and colours."""
    n = len(x)
    angle, zoom = (
        torch.rand(n) * 2 * math.pi,
        torch.empty(n).uniform_(math.log(0.65), math.log(1.35)).exp(),
    )
    flip = torch.where(torch.rand(n) < 0.5, -1.0, 1.0)
    f = size / x.shape[-1] * zoom
    room = (1 - f * 1.0).clamp(min=0)
    shift = (torch.rand(n, 2) * 2 - 1) * room[:, None]
    m = torch.stack(
        [
            torch.stack([f * flip * angle.cos(), -f * angle.sin(), shift[:, 0]], 1),
            torch.stack([f * flip * angle.sin(), f * angle.cos(), shift[:, 1]], 1),
        ],
        1,
    )
    grid = F.affine_grid(m, (n, 3, size, size), align_corners=False)
    both = F.grid_sample(torch.cat([x, y], 1), grid, padding_mode="reflection", align_corners=False)
    return white_balance(recolour(both[:, :3])), both[:, 3:].clamp(0, 1)


def loss_of(out, y):
    inside, centre, positive = y[:, 0], y[:, 1], y[:, 2]
    p = out.sigmoid()
    dice = 1 - 2 * (p[:, 0] * inside).sum((1, 2)) / ((p[:, 0] + inside).sum((1, 2)) + 1)
    seg = F.binary_cross_entropy_with_logits(out[:, 0], inside) + 0.5 * dice.mean()
    mid = ((p[:, 1] - centre) ** 2 * (1 + 3 * inside)).mean() * 6
    call = F.binary_cross_entropy_with_logits(out[:, 2], (positive > 0.5).float(), reduction="none")
    return seg + mid + (call * inside).sum() / inside.sum().clamp(min=1)


def check(net, x, y, params):
    """Labeling-index error on the held-out development tiles, truth counted the same way."""
    net.eval()
    errors, count = [], []
    with torch.no_grad():
        for xi, yi in zip(x, y, strict=True):
            maps = net(white_balance(xi[None])).sigmoid()[0].numpy()
            lab = nuclei_from_maps(maps[0], maps[1], params)
            truth = nuclei_from_maps(yi[0].numpy(), yi[1].numpy(), params)
            if truth.max() < 10 or lab.max() == 0:
                continue
            li = 100 * (mean_per_label(lab, maps[2]) >= 0.5).mean()
            errors.append(li - 100 * (mean_per_label(truth, yi[2].numpy()) >= 0.5).mean())
            count.append(lab.max() / truth.max())
    net.train()
    return float(np.mean(np.abs(errors))), float(np.mean(errors)), float(np.mean(count))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("data")
    a.add_argument("output")
    a.add_argument("--steps", type=int, default=4500)
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--threads", type=int, default=4)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--size", type=int, default=192)
    a = a.parse_args()
    torch.manual_seed(a.seed)
    torch.set_num_threads(a.threads)
    d = np.load(a.data)
    x = torch.from_numpy(d["x"]).permute(0, 3, 1, 2).float() / 255
    y = torch.from_numpy(d["y"]).permute(0, 3, 1, 2).float() / 255
    held = np.isin(d["region"], HOLDOUT)
    real = np.array([parse(str(i))["variant"] is None for i in d["ids"]])
    train = torch.from_numpy(np.flatnonzero(~held))
    # Unaltered tiles are drawn three times as often as the altered copies.
    weight = torch.from_numpy(np.where(real, 3.0, 1.0))[train]
    vx, vy = x[held & real], y[held & real]
    print(len(train), "training tiles,", len(vx), "held-out tiles", flush=True)
    net = SmallUNet().to(memory_format=torch.channels_last)
    print(sum(p.numel() for p in net.parameters()), "weights", flush=True)
    average = copy.deepcopy(net)
    opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=a.steps, pct_start=0.1)
    params, log, start, running = NetParams(), [], time.time(), 0.0
    for step in range(1, a.steps + 1):
        pick = train[torch.multinomial(weight, a.batch)]
        bx, by = batch(x[pick], y[pick], a.size)
        loss = loss_of(net(bx.to(memory_format=torch.channels_last)), by)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        sched.step()
        running += loss.item()
        keep = min(0.998, step / (step + 10))
        with torch.no_grad():
            for p, q in zip(average.state_dict().values(), net.state_dict().values(), strict=True):
                p.lerp_(q, 1 - keep) if p.dtype.is_floating_point else p.copy_(q)
        if step == 50:
            print(f"{(time.time() - start) / 50:.2f} s per step", flush=True)
        if step % 500 == 0 or step == a.steps:
            mae, bias, ratio = check(average, vx, vy, params)
            log.append(
                {
                    "step": step,
                    "loss": running / 500,
                    "li_mae": mae,
                    "bias": bias,
                    "count_ratio": ratio,
                    "minutes": (time.time() - start) / 60,
                }
            )
            running = 0.0
            print(json.dumps(log[-1]), flush=True)
            torch.save({"weights": average.state_dict(), "log": log, "args": vars(a)}, a.output)


if __name__ == "__main__":
    main()
