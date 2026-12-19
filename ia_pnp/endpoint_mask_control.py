"""Simple endpoint-deletion control on previously fixed saturated RAW blocks."""
import json

import numpy as np
import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks, planes


def main():
    frozen = json.loads((ROOT / "ia_pnp/real_raw_saturated_results.json").read_text())
    selected = [tuple(pair) for pair in frozen["selected"]]
    assert len(selected) == 29
    noisy, noisy_sha = read_blocks("Noisy")
    truth, truth_sha = read_blocks("Gt")
    assert noisy_sha == frozen["noisy_sha256"]
    assert truth_sha == frozen["truth_sha256"]
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    rows = []
    output = ROOT / "ia_pnp/endpoint_mask_control.json"
    for index, (entry, block) in enumerate(selected):
        y = planes(noisy[entry, block].clip(0, 1), device)
        x = planes(truth[entry, block], device)
        result = evaluate(prior, IdentityOperator(), y, x, ("endpoint_mask",),
                          f"{entry:02d}:{block:02d}", raw=True,
                          report_endpoint=True)
        rows.append(dict(result[1], entry=entry, block=block))
        output.write_text(json.dumps(dict(selected=selected, noisy_sha256=noisy_sha,
                                          truth_sha256=truth_sha, rows=rows),
                                     indent=2, allow_nan=False) + "\n")
        print(f"block {index + 1}/29 completed", flush=True)
    original = {(r["entry"], r["block"], r["method"]): r for r in frozen["rows"]}
    changes = {method: np.array([original[row["entry"], row["block"], method]["psnr"]
                                 - row["psnr"] for row in rows])
               for method in ("hqs", "observed_target", "swad")}
    summary = dict(n_blocks=len(rows), n_entries=len({e for e, _ in selected}),
                   mean_psnr_db=float(np.mean([r["psnr"] for r in rows])),
                   original_minus_endpoint_mask={method: dict(
                       mean_db=float(delta.mean()), positive_blocks=int(np.sum(delta > 0)))
                       for method, delta in changes.items()})
    (ROOT / "ia_pnp/endpoint_mask_control_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
