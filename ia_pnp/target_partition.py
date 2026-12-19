"""Disentangle upper and lower EM target changes on captured saturated RAW."""
import json

import numpy as np
import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks, planes


METHODS = ("hqs", "observed_target", "upper_target", "lower_target", "swad")


@torch.inference_mode()
def main():
    scan = json.loads((ROOT / "ia_pnp/real_raw_endpoint_scan.json").read_text())
    selected = [(r["entry"], r["block"]) for r in scan["rows"]
                if r["noisy_upper"] >= .01]
    assert len(selected) == 29
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    noisy, noisy_sha = read_blocks("Noisy")
    truth, truth_sha = read_blocks("Gt")
    prior = load_frozen_drunet(device)
    rows = []
    for entry, block in selected:
        y = planes(noisy[entry, block].clip(0, 1), device)
        x = planes(truth[entry, block], device)
        out = evaluate(prior, IdentityOperator(), y, x, METHODS,
                       f"{entry:02d}:{block:02d}", raw=True,
                       report_endpoint=True)
        rows.extend(dict(row, entry=entry, block=block) for row in out)
        print(f"entry {entry} block {block}", flush=True)
    payload = dict(n_blocks=len(selected), n_entries=len(set(e for e, _ in selected)),
                   selection="native noisy upper-saturation fraction >=1%",
                   methods=list(METHODS), noisy_sha256=noisy_sha,
                   truth_sha256=truth_sha, rows=rows)
    (ROOT / "ia_pnp/target_partition_results.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n")
    by_scene = {}
    for row in rows:
        by_scene.setdefault(row["scene"], {})[row["method"]] = row
    summary = {"mean_psnr": {m: float(np.mean([v[m]["psnr"] for v in by_scene.values()]))
                             for m in METHODS},
               "mean_upper_mse": {m: float(np.mean([v[m]["upper_mse"] for v in by_scene.values()]))
                                  for m in METHODS}}
    summary["vs_observed_target"] = {
        m: dict(mean_psnr_db=float(np.mean([v[m]["psnr"] - v["observed_target"]["psnr"]
                                         for v in by_scene.values()])),
                positive_blocks=int(np.sum([v[m]["psnr"] > v["observed_target"]["psnr"]
                                            for v in by_scene.values()])))
        for m in ("upper_target", "lower_target", "swad")}
    (ROOT / "ia_pnp/target_partition_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
