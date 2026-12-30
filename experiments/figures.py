"""Draw the three charts of the report from results/v2.

python experiments/figures.py
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from compare import METHODS, MIN_CELLS, OUT, SETS, STORED

BLUE, INK, SOFT, LINE = "#257de0", "#191919", "#666666", "#e4e4e4"
NAMES = {
    "v1": "Version 1, rules",
    "v1-retuned": "Version 1, retuned",
    "instanseg": "InstanSeg + our cut-off",
    "net": "Version 2, small network",
}
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": SOFT,
        "xtick.color": SOFT,
        "ytick.color": INK,
        "axes.edgecolor": LINE,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def read(name):
    return json.loads((OUT / f"{name}.json").read_text())


def errors():
    """Mean error and interval of every method on every test set."""
    metrics = read("metrics")
    fig, axes = plt.subplots(1, 3, figsize=(11, 2.8), sharey=True)
    for ax, (name, block) in zip(axes, metrics.items(), strict=True):
        for y, method in enumerate(reversed(METHODS)):
            t = block[method]["tile"]
            known = name == "testC" and method == "instanseg"
            colour = "#b5b5b5" if known else BLUE
            ax.plot(t["mae_interval"], [y, y], color=colour, lw=2, solid_capstyle="round")
            ax.plot(t["mae"], y, "o", ms=9, color=colour, mec="white", mew=2)
            label = f"{t['mae']:.1f}" + (" (trained on this set)" if known else "")
            ax.text(t["mae"], y + 0.2, label, ha="center", va="bottom", fontsize=9)
        ax.set_title(f"{SETS[name].split(': ')[1].capitalize()} ({block['v1']['tile']['n']} tiles)")
        ax.set_yticks(range(len(METHODS)), [NAMES[m] for m in reversed(METHODS)])
        ax.set_ylim(-0.5, len(METHODS) - 0.3)
        ax.set_xlim(left=0)
        ax.grid(axis="x", color=LINE, lw=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    axes[1].set_xlabel("Mean error of the labeling index, percentage points (line: 95% interval)")
    fig.savefig(OUT / "errors.png")
    plt.close(fig)


def scatter():
    """Tool against annotation, one dot per tile of Test A."""
    tiles = read("tiles")["testA"]
    fig, axes = plt.subplots(1, 2, figsize=(8, 4), sharex=True, sharey=True)
    for ax, method in zip(axes, ("v1", "net"), strict=True):
        rows = [dict(zip(STORED, r, strict=True)) for r in tiles[method].values()]
        rows = [r for r in rows if r["true"] >= MIN_CELLS]
        x = np.array([100 * r["true_pos"] / r["true"] for r in rows])
        y = np.array([100 * r["pred_pos"] / max(r["pred"], 1) for r in rows])
        top = 5 * np.ceil(max(x.max(), y.max()) / 5) if method == "v1" else top  # noqa: F821
        ax.plot([0, 100], [0, 100], color=SOFT, lw=1.5, dashes=(6, 4))
        ax.scatter(x, y, s=22, color=BLUE, alpha=0.55, edgecolor="white", linewidth=0.5)
        ax.set_title(NAMES[method])
        ax.set_xlabel("Index from the annotation, %")
        ax.grid(color=LINE, lw=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.set_xlim(-1, top)
        ax.set_ylim(-1, top)
        ax.set_aspect("equal")
    axes[0].set_ylabel("Index from the tool, %")
    axes[0].annotate(
        "perfect agreement",
        (0.72 * top, 0.72 * top),
        xytext=(0.62 * top, 0.96 * top),
        color=SOFT,
        fontsize=9,
        va="top",
        ha="right",
        bbox={"fc": "white", "ec": "none", "pad": 1},
        arrowprops={"arrowstyle": "-", "color": SOFT, "lw": 0.8},
    )
    fig.savefig(OUT / "scatter.png")
    plt.close(fig)


def few_fields():
    """How much the score depends on which fields a reader happens to pick."""
    data = read("fields")
    fig, axes = plt.subplots(1, 2, figsize=(8, 2.8), sharey=True)
    for ax, (tissue, block) in zip(axes, data.items(), strict=True):
        truth = block["truth"]
        ranges = block["looking_at_k_fields"]
        for x, (low, high) in enumerate(ranges.values()):
            ax.plot([x, x], [low, high], color=BLUE, lw=6, solid_capstyle="round")
            ax.text(x + 0.12, high, f"{high:.0f}%", va="center", fontsize=9)
            ax.text(x + 0.12, low, f"{low:.0f}%", va="center", fontsize=9)
        ax.axhline(truth["global"], color=SOFT, lw=1.5, dashes=(6, 4))
        ax.text(
            0.98,
            0.95,
            f"dashed: all fields, {truth['global']:.0f}%",
            transform=ax.transAxes,
            color=SOFT,
            fontsize=9,
            ha="right",
            va="top",
        )
        ax.set_xticks(range(len(ranges)), list(ranges))
        ax.set_xlim(-0.5, len(ranges) - 0.3)
        ax.set_title(f"{tissue} ({truth['fields']} fields)")
        ax.set_xlabel("Fields looked at, picked at random")
        ax.set_ylim(0, 50)
        ax.grid(axis="y", color=LINE, lw=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    axes[0].set_ylabel("Labeling index, %")
    fig.savefig(OUT / "few_fields.png")
    plt.close(fig)


if __name__ == "__main__":
    errors()
    scatter()
    few_fields()
