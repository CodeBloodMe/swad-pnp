"""Render the paired PSNR effects and the measured routing decisions."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


LABELS = {
    "gaussian15": "Gaussian 15",
    "gaussian25": "Gaussian 25",
    "shot_read": "Shot + read",
    "sp01": "Shot + read + SP 1%",
    "sp10": "Shot + read + SP 10%",
    "rand10": "Shot + read + random 10%",
    "motion_gaussian": "Motion + Gaussian",
    "motion_sp05": "Motion + mixed SP 5%",
    "masked_motion_sp05": "Masked motion + mixed SP 5%",
}
PANELS = ("gaussian15", "gaussian25", "shot_read", "sp01", "sp10", "rand10",
          "motion_gaussian", "motion_sp05", "masked_motion_sp05")
STYLES = {
    "always_road": ("Always repair", "#C15426", "s"),
    "legacy_gate": ("Legacy gate", "#8264AD", "D"),
    "blind": ("Frozen blind gate", "#06738C", "o"),
    "type_oracle": ("Corruption-type oracle", "#3C5B30", "^"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path.")
    with args.summary.open(newline="", encoding="utf-8") as f:
        rows = {(r["task"], r["policy"]): r for r in csv.DictReader(f)}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
    fig, (delta, activation) = plt.subplots(1, 2, figsize=(9.0, 4.5), sharey=True,
                                            gridspec_kw={"width_ratios": (1.85, 1)})
    y = np.arange(len(PANELS))
    for shift, (policy, (label, color, mark)) in zip((-0.22, -0.07, 0.08, 0.23), STYLES.items()):
        selected = [rows[t, policy] for t in PANELS]
        scores = np.array([float(r["delta_vs_hqs"]) for r in selected])
        activated = [100*float(r["parent_weighted_activation_rate"]) for r in selected]
        delta.scatter(scores, y+shift, color=color, marker=mark, s=22, label=label, zorder=3)
        activation.scatter(activated, y+shift, color=color, marker=mark, s=22, zorder=3)
    delta.set_yticks(y, [LABELS[k] for k in PANELS])
    delta.invert_yaxis()
    delta.set_xlabel("Paired PSNR difference from HQS (dB)")
    activation.set_xlabel("Activation rate (%)")
    activation.set_xlim(-5, 105)
    activation.set_xticks([0, 25, 50, 75, 100])
    delta.axvline(0, color="#333333", lw=0.8)
    for ax in (delta, activation):
        ax.axhline(5.5, color="#A1A1A1", lw=0.8)
        ax.grid(axis="x", color="#dedede", linewidth=0.55)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.legend(*delta.get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.subplots_adjust(left=0.27, right=0.98, top=0.96, bottom=0.19, wspace=0.14)
    fig.savefig(args.output)
    plt.close(fig)


if __name__ == "__main__":
    main()
