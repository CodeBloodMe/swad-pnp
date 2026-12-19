"""Simple endpoint-deletion control on the fixed paired sRGB panel."""
import json

import numpy as np
import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet
from real_srgb_validation import BLOCKS, read_blocks, rgb


def main():
    frozen = json.loads((ROOT / "ia_pnp/real_srgb_validation.json").read_text())
    noisy, noisy_sha = read_blocks("Noisy")
    truth, truth_sha = read_blocks("Gt")
    assert noisy_sha == frozen["noisy_sha256"]
    assert truth_sha == frozen["truth_sha256"]
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    rows = []
    output = ROOT / "ia_pnp/endpoint_mask_srgb.json"
    for entry in range(29):
        for block in BLOCKS:
            result = evaluate(prior, IdentityOperator(), rgb(noisy[entry, block], device),
                              rgb(truth[entry, block], device), ("endpoint_mask",),
                              f"{entry:02d}:{block:02d}")
            rows.append(dict(result[1], entry=entry, block=block))
        output.write_text(json.dumps(dict(blocks=list(BLOCKS), noisy_sha256=noisy_sha,
                                          truth_sha256=truth_sha, rows=rows),
                                     indent=2, allow_nan=False) + "\n")
        print(f"entry {entry + 1}/29 completed", flush=True)
    original = {(r["entry"], r["block"], r["method"]): r for r in frozen["rows"]}
    changes = {method: np.array([original[row["entry"], row["block"], method]["psnr"]
                                 - row["psnr"] for row in rows])
               for method in ("hqs", "observed_target", "swad")}
    rng = np.random.default_rng(20261215)
    draws = rng.integers(0, 29, size=(20000, 29))
    summary = dict(n_blocks=len(rows), n_entries=29,
                   mean_psnr_db=float(np.mean([r["psnr"] for r in rows])),
                   original_minus_endpoint_mask={method: dict(
                       mean_db=float(delta.mean()), positive_blocks=int(np.sum(delta > 0)),
                       entry_bootstrap_ci95=np.quantile(delta.reshape(29, 3).mean(axis=1)[draws]
                                                        .mean(axis=1), [.025, .975]).tolist())
                       for method, delta in changes.items()})
    (ROOT / "ia_pnp/endpoint_mask_srgb_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
