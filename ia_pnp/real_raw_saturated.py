"""SIDD blocks selected from observed upper saturation alone, before restoration."""
import json

import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks, planes, METHODS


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
    payload = dict(dataset="SIDD RAW upper-saturated block diagnostic",
                   selection="noisy RAW fraction >= 1 at least 0.01; all qualifying blocks",
                   n_blocks=len(selected), selected=selected,
                   noisy_sha256=noisy_sha, truth_sha256=truth_sha,
                   methods=list(METHODS), rows=[])
    for i, (entry, block) in enumerate(selected):
        y = noisy[entry, block].clip(0, 1)
        x = truth[entry, block]
        scene = f"{entry:02d}:{block:02d}"
        rows = evaluate(prior, IdentityOperator(), planes(y, device),
                        planes(x, device), METHODS, scene, raw=True,
                        report_endpoint=True)
        payload["rows"].extend(dict(row, entry=entry, block=block) for row in rows)
        (ROOT / "ia_pnp/real_raw_saturated_results.json").write_text(
            json.dumps(payload, indent=2, allow_nan=False) + "\n")
        print(f"saturated block {i + 1}/{len(selected)}", flush=True)


if __name__ == "__main__":
    main()
