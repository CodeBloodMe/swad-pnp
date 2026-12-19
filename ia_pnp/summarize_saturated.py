"""Summarize real upper-saturated SIDD RAW blocks by benchmark entry."""
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    data = json.loads((ROOT / "real_raw_saturated_results.json").read_text())
    by_scene = {}
    for row in data["rows"]:
        by_scene.setdefault(row["scene"], {})[row["method"]] = row
    assert len(by_scene) == data["n_blocks"] == 29
    entries = sorted({row["entry"] for row in data["rows"]})
    assert all(set(v) == {"input", "hqs", "observed_target", "swad"}
               for v in by_scene.values())
    mean_psnr = {method: float(np.mean([v[method]["psnr"] for v in by_scene.values()]))
                 for method in ("input", "hqs", "observed_target", "swad")}
    summary = dict(n_blocks=29, n_entries=len(entries), entries=entries,
                   mean_block_psnr=mean_psnr, contrasts={})
    rng = np.random.default_rng(20261215)
    for control in ("input", "hqs", "observed_target"):
        block_delta = np.array([v["swad"]["psnr"] - v[control]["psnr"]
                                for v in by_scene.values()])
        by_entry = np.array([
            np.mean([v["swad"]["psnr"] - v[control]["psnr"]
                     for v in by_scene.values() if v["swad"]["entry"] == entry])
            for entry in entries])
        ci = np.quantile(by_entry[rng.integers(0, len(entries),
                                             size=(20000, len(entries)))].mean(axis=1),
                         [.025, .975])
        upper_swad = np.array([v["swad"]["upper_mse"] for v in by_scene.values()])
        upper_control = np.array([v[control]["upper_mse"] for v in by_scene.values()])
        summary["contrasts"]["swad_minus_" + control] = dict(
            mean_block_psnr_db=float(block_delta.mean()),
            positive_blocks=int(np.sum(block_delta > 0)),
            mean_entry_psnr_db=float(by_entry.mean()),
            entry_bootstrap_ci95=ci.tolist(),
            mean_upper_mse_swad=float(upper_swad.mean()),
            mean_upper_mse_control=float(upper_control.mean()),
            mean_block_upper_mse_change_db=float(np.mean(
                10 * np.log10(upper_control / upper_swad))))
    (ROOT / "real_raw_saturated_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
