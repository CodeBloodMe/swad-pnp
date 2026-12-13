"""Regenerate the supplement's clipping, solver and calibration summaries."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def clipping_data(rows):
    draws = defaultdict(dict)
    for r in rows:
        if r["stage"] == "after_prior" and r["space"] == "measurement" and r["region"] in ("clipped", "observed"):
            draws[r["task"], r["image"], r["seed"]][r["method"], r["region"]] = r
    matched = defaultdict(list)
    for (task, _, _), pair in draws.items():
        measured = pair["raw_target", "clipped"]
        repaired = pair["latent_target", "clipped"]
        if measured["mse"] and repaired["mse"] and float(repaired["mse"]) > 0:
            rate = int(measured["n"]) / int(pair["raw_target", "observed"]["n"])
            matched[task].append((100 * rate, 10 * math.log10(float(measured["mse"]) / float(repaired["mse"]))))
    return matched


def evidence_figure(out, clipping, solver):
    labels = {"shot_read": "Shot / read", "salt": "Salt and pepper", "uniform": "Uniform replacement",
              "motion_salt": "Masked motion / salt and pepper", "motion_uniform": "Masked motion / uniform"}
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), layout="constrained")
    symbols = ("o", "s", "^", "D", "v")
    for symbol, (task, points) in zip(symbols, sorted(clipping.items()), strict=True):
        x, y = zip(*points)
        a.scatter(x, y, s=10, alpha=.5, marker=symbol, label=labels[task], linewidths=0)
    a.axhline(0, color=".4", lw=.7)
    a.set(xlabel="Observed genuinely clipped channels (%)", ylabel="Matched clipped-region gain (dB)")
    a.legend(fontsize=6.5, loc="best", frameon=False)
    for symbol, task in zip(symbols, ("motion_salt", "motion_uniform")):
        rows = [r for r in solver if r["task"] == task and r["solver"] in {f"pcg_{i}" for i in (1, 3, 5, 10, 20, 100)}]
        xs = [int(r["solver"].split("_")[1]) for r in rows]
        b.loglog(xs, [float(r["median_relative_residual"]) for r in rows], "-", marker=symbol, markersize=3,
                 label=labels[task])
    b.set(xlabel="PCG iteration cap", ylabel="Median relative linear residual")
    b.set_xticks([1, 3, 5, 10, 20, 100], labels=[1, 3, 5, 10, 20, 100])
    b.legend(fontsize=6.5, loc="upper right", frameon=False)
    for ax in (a, b):
        ax.tick_params(labelsize=8)
        ax.grid(color=".9", linewidth=.6)
        ax.set_axisbelow(True)
    plt.rcParams["pdf.fonttype"] = 42
    fig.savefig(out / "clipping_and_solver.pdf")
    plt.close(fig)


def calibration_table(out, rows):
    variants = defaultdict(list)
    for r in rows:
        variants[r["variant"]].append(r)
    labels = {"reference": "Frozen settings", "em_2": "Two EM steps", "em_16": "Sixteen EM steps",
              "low_prior_count": "Smaller pseudocount", "high_prior_count": "Larger pseudocount",
              "low_initial_rate": "Lower initial rates", "high_initial_rate": "Higher initial rates",
              "narrow_scale": "Narrower scale bounds", "wide_scale": "Wider scale bounds",
              "raw_pilot_for_calibration": "Raw prediction for calibration"}
    fields = ("one_update_psnr", "estimated_replacement_rate", "variance_mae", "texture_variance_mae", "smooth_variance_mae")
    lines = []
    for name, group in variants.items():
        psnr, rate, mae, textured, smooth = [mean(float(r[k]) for r in group) for k in fields]
        lines.append(f"{labels[name]} & {psnr:.3f} & {100*rate:.2f} & {mae:.5f} & {textured:.5f} & {smooth:.5f} " + r"\\")
    (out / "calibration_rows.tex").write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    clipping = clipping_data(read_csv(Path("phase3_activation/endpoint_kodak/restoration.csv")))
    evidence_figure(args.output, clipping, read_csv(Path("phase3_activation/solver_fairness_summary.csv")))
    calibration_table(args.output, read_csv(Path("phase4_final/calibration_sensitivity.csv")))
