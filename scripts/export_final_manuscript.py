"""Generate manuscript prose, tables and a vector chart from frozen measurements."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from final_protocol import PRIMARY
from summarize_final import LABELS, describe, photo_effect

ABLATION_LABELS = {
    "weighted": "Variance-only WLS", "no_latent": "Observed target",
    "no_replacement": "Clipped-inlier model", "median": "Median + HQS",
    "oracle_variance": "Oracle variance", "oracle_rates": "Oracle rates",
    "oracle_labels": "Oracle labels", "updated_rates": "Updated rates",
}


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def interval(r):
    return f"{r['mean']:+.2f}\\,dB (95\\% interval {r['lo']:+.2f} to {r['hi']:+.2f}\\,dB)"


def figure(output):
    rows = {r["task"]: r for r in read(output / "expanded_pairwise.csv")
            if r["comparison"] == "hqs" and r["metric"] == "psnr"}
    plt.rcParams["pdf.fonttype"] = 42
    fig, ax = plt.subplots(figsize=(3.42, 2.36), layout="constrained")
    for i, (task, row) in enumerate(rows.items()):
        value, lo, hi = [float(row[k]) for k in ("mean", "lo", "hi")]
        color = "#174b68" if task in PRIMARY else "#666f76"
        ax.hlines(i, lo, hi, color=color, linewidth=1.3)
        ax.plot(value, i, "o", color=color, markersize=3.1)
    ax.axvline(0, linewidth=.65, color="#555555")
    ax.set_yticks(range(len(rows)), [LABELS[t].replace(" replacements", "") for t in rows])
    ax.invert_yaxis()
    ax.set_xlabel("SWaD-PnP minus HQS (dB)", fontsize=8)
    ax.tick_params(labelsize=7, length=2)
    ax.grid(axis="x", color="#dddddd", linewidth=.5)
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(output / "effects.pdf")
    plt.close(fig)


def main(output, full):
    summary = json.loads((output / "expanded_inference.json").read_text(encoding="utf-8"))
    primary, cho = summary["primary"], summary["external"]
    raw = read(output / "expanded_raw.csv")
    cases = defaultdict(dict)
    for row in raw:
        key = (row["cohort"], int(row["image_index"]), row["task"], int(row["seed"]))
        cases[key][row["method"]] = {m: float(row[m]) for m in ("psnr", "ssim", "seconds")}
    road, irls = [describe(photo_effect(cases, m, "psnr", PRIMARY)) for m in ("road", "irls")]
    cho_pnp = describe(photo_effect(cases, "cho_pnp", "psnr", ("motion_salt", "motion_uniform")))
    cho_ssim = describe(photo_effect(cases, "cho", "ssim", ("motion_salt", "motion_uniform")))
    ssim = describe(photo_effect(cases, "hqs", "ssim", PRIMARY))
    replicate_differences = defaultdict(list)
    for (cohort, index, task, _), measures in cases.items():
        if task in PRIMARY:
            replicate_differences[cohort, index, task].append(measures["swad"]["psnr"] - measures["hqs"]["psnr"])
    draw_sd = median(stdev(values) for values in replicate_differences.values())
    runtime = {m: median(float(r["seconds"]) for r in raw if r["method"] == m and r["task"].startswith("motion_"))
               for m in ("hqs", "swad", "cho")}
    peak = max(int(r["gpu_peak_bytes"]) for r in raw if r["method"] == "swad") / (1024**2)
    cohort_means = ", ".join(f"{n} {r['mean']:+.2f}" for n, r in summary["by_cohort"].items())
    stress = describe(photo_effect(cases, "hqs", "psnr", ("motion_dual",)))
    ab = summary["ablations"]
    no_latent = ab["no_latent"]
    no_repl = ab["no_replacement"]
    gaussian_without_replacement = describe(photo_effect(cases, "no_replacement", "psnr", ("gaussian",)))
    shot_without_replacement = describe(photo_effect(cases, "no_replacement", "psnr", ("shot_read",)))
    full_rows = [r for f in sorted(full.glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))]
    if len(full_rows) != 12:
        raise ValueError("Expected 12 native-size audit paths")
    write_full = output / "native_size_rows.json"
    write_full.write_text(json.dumps(full_rows, indent=2), encoding="utf-8")
    native = defaultdict(dict)
    for row in full_rows:
        native[row["cohort"], row["method"]][row["size"]] = row
    deltas = [r["full"]["center_psnr"] - r["crop_from_full"]["psnr"] for (c, m), r in native.items()
              if m == "swad"]
    (output / "results_abstract.tex").write_text(
        f"Across four impulse conditions on 36 photographs with three draws per condition, "
        f"SWaD-PnP changed mean PSNR by {interval(primary)} versus matched HQS. "
        f"On a 12-photo masked blur panel the paired difference versus tuned Cho restoration "
        f"was {interval(cho)}.\n", encoding="ascii")
    body = rf"""
\subsection{{Measured effects}}
The primary photo-paired PSNR difference over the four standard impulse conditions was {interval(primary)}
relative to HQS, with gains on {primary['wins']} of 36 photos, a median of {primary['median']:+.2f}\,dB,
and a tenth percentile of {primary['p10']:+.2f}\,dB. The corresponding mean SSIM difference
was {ssim['mean']:+.4f}. Cohort means in dB were {cohort_means}.
Table~\ref{{tab:main}} and Fig.~\ref{{fig:effects}} report condition-level results.
Mean PSNR differences versus gated ROAD and smooth IRLS on the same four conditions were
{road['mean']:+.2f} and {irls['mean']:+.2f}\,dB.

On masked motion with either standard replacement type, the photo-paired difference against
tuned periodic-mask Cho was {interval(cho)}. Against Cho-PnP it was {interval(cho_pnp)}.
Table~\ref{{tab:cho}} includes the Gaussian blur control on this panel. Cho settings come from
McMaster and are selected by whether the sampling mask is supplied. The mean SSIM difference
versus tuned Cho across both masked conditions was {cho_ssim['mean']:+.4f}.

On the 12-photo attribution panel, the mean differences over the four impulse tasks were
{no_latent['mean']:+.2f}\,dB relative to the observed-target control and
{no_repl['mean']:+.2f}\,dB relative to the clipped-inlier-only model.
The latter control improved mean PSNR by {-gaussian_without_replacement['mean']:.2f}\,dB on
impulse-free Gaussian and {-shot_without_replacement['mean']:.2f}\,dB on impulse-free shot/read denoising.
The oracle variance and oracle labels improved mean PSNR by {-ab['oracle_variance']['mean']:.2f} and
{-ab['oracle_labels']['mean']:.2f}\,dB across the four impulse tasks.
The alternative masked blur stress condition had a mean difference of
{stress['mean']:+.2f}\,dB versus HQS. The full-size audit used three native-size salt-and-pepper
observations. When the full and crop restorations were scored on the same central pixels,
the full-image SWaD-PnP score changed by {min(deltas):+.2f} to {max(deltas):+.2f}\,dB.
The audit describes crop context on these images. Across the four standard impulse conditions,
the median within-photo and within-condition standard deviation of the paired PSNR gain across
seeds was {draw_sd:.2f}\,dB.

\paragraph{{Compute}}
Median synchronized motion-crop times on a Quadro T1000 were {runtime['hqs']:.2f}\,s for HQS,
{runtime['swad']:.2f}\,s for SWaD-PnP and {runtime['cho']:.2f}\,s for tuned Cho on its smaller panel.
Peak allocated memory for the proposed crop continuation was {peak:.0f}\,MiB with shared
case tensors resident. The native-size runs and per-condition time and memory are in the release.
"""
    (output / "results_body.tex").write_text(body, encoding="ascii")
    lines = []
    for m, label in ABLATION_LABELS.items():
        r = ab[m]
        lines.append(f"{label} & {r['mean']:+.3f} & [{r['lo']:+.3f}, {r['hi']:+.3f}] & {r['wins']} \\\\")
    (output / "ablation_rows.tex").write_text("\n".join(lines) + "\n", encoding="ascii")
    figure(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("full_size", type=Path)
    args = p.parse_args()
    main(args.output, args.full_size)
