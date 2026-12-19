"""Clustered, descriptive summary of the fixed SIDD RAW block diagnostic."""
import argparse
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject", action="store_true")
    args = parser.parse_args()
    stem = "real_raw_injected" if args.inject else "real_raw"
    data = json.loads((ROOT / (stem + "_validation.json")).read_text())
    rows = data["rows"]
    methods = ("input", "hqs", "observed_target", "swad")
    expected = {(entry, block, method)
                for entry in range(29) for block in (0, 15, 31) for method in methods}
    by_key = {(row["entry"], row["block"], row["method"]): row for row in rows}
    assert len(rows) == len(expected) == len(by_key) and set(by_key) == expected
    summary = dict(dataset=data["dataset"], n_entries=29, n_blocks=87,
                   blocks_per_entry=data["blocks"],
                   noisy_sha256=data["noisy_sha256"],
                   truth_sha256=data["truth_sha256"],
                   cfa_processing=data["cfa_processing"],
                   injected_replacements=data.get("injected_replacements", False))
    summary["mean_block_psnr"] = {
        method: float(np.mean([row["psnr"] for row in rows if row["method"] == method]))
        for method in methods
    }
    summary["mean_block_mse"] = {
        method: float(np.mean([row["mse"] for row in rows if row["method"] == method]))
        for method in methods
    }
    rng = np.random.default_rng(20261215)
    picks = rng.integers(0, 29, size=(20000, 29))
    contrasts = {}
    for control in ("input", "hqs", "observed_target"):
        per_block = np.array([
            by_key[e, b, "swad"]["psnr"] - by_key[e, b, control]["psnr"]
            for e in range(29) for b in (0, 15, 31)
        ]).reshape(29, 3)
        per_entry = per_block.mean(axis=1)
        ci = np.quantile(per_entry[picks].mean(axis=1), [0.025, 0.975])
        contrasts["swad_minus_" + control] = dict(
            mean_db=float(per_entry.mean()), entry_bootstrap_ci95=ci.tolist(),
            positive_entries=int(np.sum(per_entry > 0)),
            positive_blocks=int(np.sum(per_block > 0)),
            negative_blocks=int(np.sum(per_block < 0)),
            equal_blocks=int(np.sum(per_block == 0)),
            min_block_db=float(per_block.min()), max_block_db=float(per_block.max()))
    summary["contrasts"] = contrasts
    samples = [by_key[e, b, "input"] for e in range(29) for b in (0, 15, 31)]
    fraction_keys = ("noisy_zero_fraction", "noisy_one_fraction",
                     "noisy_below_zero_fraction", "noisy_above_one_fraction",
                     "truth_zero_fraction", "truth_one_fraction")
    if args.inject:
        fraction_keys += ("truth_below_zero_fraction", "post_corruption_zero_fraction",
                          "post_corruption_one_fraction", "injected_endpoint_fraction",
                          "injected_uniform_fraction")
    summary["endpoint_diagnostics"] = {
        key: dict(mean=float(np.mean([r[key] for r in samples])),
                  max=float(np.max([r[key] for r in samples])),
                  positive_blocks=int(np.sum([r[key] > 0 for r in samples])))
        for key in fraction_keys
    }
    summary["endpoint_diagnostics"]["clamped_zero_fraction"] = dict(
        mean=float(np.mean([r["noisy_zero_fraction"] + r["noisy_below_zero_fraction"]
                            for r in samples])),
        positive_blocks=int(np.sum([r["noisy_zero_fraction"] +
                                    r["noisy_below_zero_fraction"] > 0
                                    for r in samples])))
    target_deltas = np.array([
        by_key[e, b, "swad"]["psnr"] - by_key[e, b, "observed_target"]["psnr"]
        for e in range(29) for b in (0, 15, 31)
    ])
    for label, mask in (
        ("any_exact_saturation", np.array([r["noisy_one_fraction"] > 0 for r in samples])),
        ("at_least_one_percent_negative", np.array([r["noisy_below_zero_fraction"] >= .01
                                                  for r in samples])),
        ("no_clamped_endpoints", np.array([r["noisy_below_zero_fraction"] == 0 and
                                           r["noisy_zero_fraction"] == 0 and
                                           r["noisy_one_fraction"] == 0 for r in samples])),
    ):
        summary["endpoint_diagnostics"][label] = dict(
            blocks=int(mask.sum()),
            mean_swad_minus_observed_target_db=float(target_deltas[mask].mean())
            if mask.any() else None)
    (ROOT / (stem + "_summary.json")).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
