"""Summarize paired rendered-sRGB transfer with benchmark-entry resampling."""
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
METHODS = ("input", "hqs", "observed_target", "swad")
BLOCKS = (0, 15, 31)


def main():
    data = json.loads((ROOT / "real_srgb_validation.json").read_text())
    rows = data["rows"]
    by_key = {(r["entry"], r["block"], r["method"]): r for r in rows}
    expected = {(e, b, m) for e in range(29) for b in BLOCKS for m in METHODS}
    assert len(rows) == len(by_key) == len(expected) and set(by_key) == expected
    summary = dict(dataset=data["dataset"], n_entries=29, n_blocks=87,
                   blocks_per_entry=list(BLOCKS), noisy_sha256=data["noisy_sha256"],
                   truth_sha256=data["truth_sha256"],
                   mean_block_psnr={m: float(np.mean([by_key[e, b, m]["psnr"]
                                                     for e in range(29) for b in BLOCKS]))
                                    for m in METHODS})
    rng = np.random.default_rng(20261215)
    draws = rng.integers(0, 29, size=(20000, 29))
    contrasts = {}
    for control in ("input", "hqs", "observed_target"):
        delta = np.array([[by_key[e, b, "swad"]["psnr"] - by_key[e, b, control]["psnr"]
                           for b in BLOCKS] for e in range(29)])
        entry_delta = delta.mean(axis=1)
        contrasts["swad_minus_" + control] = dict(
            mean_db=float(entry_delta.mean()),
            entry_bootstrap_ci95=np.quantile(entry_delta[draws].mean(axis=1),
                                             [.025, .975]).tolist(),
            positive_entries=int(np.sum(entry_delta > 0)),
            positive_blocks=int(np.sum(delta > 0)),
            negative_blocks=int(np.sum(delta < 0)),
            equal_blocks=int(np.sum(delta == 0)))
    summary["contrasts"] = contrasts
    inputs = [by_key[e, b, "input"] for e in range(29) for b in BLOCKS]
    summary["endpoint_diagnostics"] = {
        key: dict(mean=float(np.mean([r[key] for r in inputs])),
                  positive_blocks=int(np.sum([r[key] > 0 for r in inputs])))
        for key in ("noisy_zero_fraction", "noisy_one_fraction",
                    "truth_zero_fraction", "truth_one_fraction")}
    for stratum in ("upper", "lower"):
        candidates = [(e, b) for e in range(29) for b in BLOCKS
                      if by_key[e, b, "input"][f"{stratum}_count"] > 0]
        changes = [10 * np.log10(by_key[e, b, "observed_target"][f"{stratum}_mse"] /
                                 by_key[e, b, "swad"][f"{stratum}_mse"])
                   for e, b in candidates]
        summary["endpoint_diagnostics"][stratum + "_mse_contrast"] = dict(
            blocks=len(candidates), entries=len({e for e, _ in candidates}),
            mean_block_change_db=float(np.mean(changes)) if changes else None,
            positive_blocks=int(np.sum(np.array(changes) > 0)))
    output = ROOT / "real_srgb_summary.json"
    output.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
