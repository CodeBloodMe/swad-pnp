"""Render the seven photo-paired contrasts against gated ROAD."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from summarize_censored_benchmark import LABELS


if __name__ == "__main__":
    plt.rcParams["pdf.fonttype"] = 42
    root = Path("submission")
    with (root / "summary.csv").open() as f:
        rows = [row for row in csv.DictReader(f) if row["method"] == "censored"]
    fig, ax = plt.subplots(figsize=(3.45, 2.15), layout="constrained")
    colors = ("#175675", "#175675", "#993913", "#993913", "#175675", "#993913", "#993913")
    for i, (row, color) in enumerate(zip(rows, colors)):
        mean, lo, hi = (float(row[name]) for name in ("gain_vs_road", "lo", "hi"))
        ax.hlines(i, lo, hi, color=color, linewidth=1.2)
        ax.scatter(mean, i, color=color, s=12, zorder=3)
    ax.axvline(0, color="#565656", linewidth=.7)
    ax.set_yticks(range(len(rows)), [LABELS[row["task"]] for row in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Paired PSNR difference (dB)", fontsize=8)
    ax.tick_params(labelsize=7, length=2)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#dedede", linewidth=.5)
    fig.savefig(root / "paired_psnr.pdf")
