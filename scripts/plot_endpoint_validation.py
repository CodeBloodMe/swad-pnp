"""Plot pooled endpoint scores and the selected failure example."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np


def curve(n, positive):
    hits = np.r_[0, positive[::-1].cumsum()]
    called = np.r_[0, n[::-1].cumsum()]
    tpr = hits / positive.sum()
    fpr = (called - hits) / (n.sum() - positive.sum())
    precision = np.divide(hits, called, out=np.ones_like(hits), where=called > 0)
    return fpr, tpr, precision


def plot_curves(root):
    with np.load(root / "curve_bins.npz") as bins:
        tasks = ("salt", "motion_salt")
        posterior = sum(bins[f"{task}_endpoint_posterior"] for task in tasks)
        calibrated = sum(bins[f"{task}_endpoint_residual"] for task in tasks)
        residual = sum(bins[f"{task}_endpoint_residual_ranking"] for task in tasks)
    fig, axes = plt.subplots(1, 3, figsize=(9.1, 3.05), layout="constrained")
    for counts, name, color in ((posterior, "Mixture posterior", "#1a5276"),
                                (residual, "Standardized residual", "#b54724")):
        fpr, tpr, precision = curve(*counts[:2])
        axes[0].plot(fpr, tpr, label=name, color=color)
        axes[1].plot(tpr, precision, color=color)
    axes[0].plot([0, 1], [0, 1], ":", color="#777777")
    axes[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC")
    axes[0].legend(loc="lower right", fontsize=7, frameon=False)
    axes[1].axhline(posterior[1].sum() / posterior[0].sum(), linestyle=":", color="#777777")
    axes[1].set(xlabel="Recall", ylabel="Precision", title="Precision–recall")
    for counts, name, color in ((posterior, "Mixture posterior", "#1a5276"),
                                (calibrated, "Calibrated residual", "#b54724")):
        n, successes, probability = counts.reshape(3, 10, 10).sum(2)
        ok = n > 0
        axes[2].plot(probability[ok] / n[ok], successes[ok] / n[ok], "o-", label=name,
                     color=color, markersize=3)
    axes[2].plot([0, 1], [0, 1], ":", color="#777777")
    axes[2].set(xlabel="Mean estimated probability", ylabel="Observed replacement fraction",
                title="Reliability")
    axes[2].legend(loc="upper left", fontsize=7, frameon=False)
    for axis in axes:
        axis.set(xlim=(0, 1), ylim=(0, 1))
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(root / "endpoint_curves.png", dpi=240)
    plt.close(fig)


def plot_example(root, filename, output):
    with np.load(root / filename) as data:
        fig, axes = plt.subplots(2, 4, figsize=(8.9, 4.8), layout="constrained")
        plots = (("observation", "Observation"), ("raw", "Raw target output"),
                 ("corrected", "Latent target output"), ("clean", "Reference"))
        for axis, (key, title) in zip(axes[0], plots):
            axis.imshow(data[key][0].transpose(1, 2, 0))
            axis.set_title(title, fontsize=9)
        colors = ["#000000", "#eeeeee", "#3881aa", "#d56434", "#a6539f"]
        labels = data["component"][0, 0]
        axes[1, 0].imshow(labels, cmap=ListedColormap(colors), vmin=0, vmax=4)
        axes[1, 0].set_title("Final event, red channel", fontsize=9)
        axes[1, 0].legend(handles=[Patch(color=colors[i], label=name) for i, name in
                                   ((0, "Missing"), (1, "Inlier"), (2, "Clipped"),
                                    (3, "Replacement")) if (labels == i).any()],
                          loc="upper center", bbox_to_anchor=(.5, -.02), fontsize=7, ncol=3, frameon=False)
        prob = data["probability"][0, 0]
        correction = data["correction"][0, 0]
        panels = ((prob, "Replacement probability", "magma", 0, 1),
                  (1 - prob, "Inlier reliability", "viridis", 0, 1),
                  (correction, "Signed target correction", "coolwarm",
                   -float(np.abs(correction).max()), float(np.abs(correction).max())))
        for axis, (pixels, title, color, low, high) in zip(axes[1, 1:], panels):
            palette = matplotlib.colormaps[color].with_extremes(bad="#cccccc")
            handle = axis.imshow(np.ma.masked_where(labels == 0, pixels),
                                 cmap=palette, vmin=low, vmax=high)
            axis.set_title(title, fontsize=9)
            fig.colorbar(handle, ax=axis, shrink=.78, fraction=.04)
        for axis in axes.ravel():
            axis.set_axis_off()
        fig.savefig(root / output, dpi=240)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    plot_curves(args.directory)
    plot_example(args.directory, "worst_salt_example.npz", "least_improved_salt.png")
    if (args.directory / "regression_example.npz").exists():
        plot_example(args.directory, "regression_example.npz", "failure_example.png")
