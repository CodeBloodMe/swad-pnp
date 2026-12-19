"""Matched continuation after the pilot with no further data attachment."""
import argparse
import json

import numpy as np
import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks as read_raw, planes
from real_srgb_validation import read_blocks as read_srgb, rgb, BLOCKS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=("raw_saturated", "srgb"))
    args = parser.parse_args()
    raw = args.domain == "raw_saturated"
    frozen = json.loads((ROOT / ("ia_pnp/real_raw_saturated_results.json" if raw else
                                 "ia_pnp/real_srgb_validation.json")).read_text())
    read = read_raw if raw else read_srgb
    noisy, noisy_sha = read("Noisy")
    truth, truth_sha = read("Gt")
    assert noisy_sha == frozen["noisy_sha256"]
    assert truth_sha == frozen["truth_sha256"]
    selected = [tuple(pair) for pair in frozen["selected"]] if raw else [
        (entry, block) for entry in range(29) for block in BLOCKS]
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    rows = []
    output = ROOT / f"ia_pnp/prior_only_{args.domain}.json"
    for index, (entry, block) in enumerate(selected):
        if raw:
            y = planes(noisy[entry, block].clip(0, 1), device)
            x = planes(truth[entry, block], device)
        else:
            y = rgb(noisy[entry, block], device)
            x = rgb(truth[entry, block], device)
        result = evaluate(prior, IdentityOperator(), y, x, ("prior_only",),
                          f"{entry:02d}:{block:02d}", raw=raw)
        rows.append(dict(result[1], entry=entry, block=block))
        output.write_text(json.dumps(dict(domain=args.domain, selected=selected,
                                          noisy_sha256=noisy_sha,
                                          truth_sha256=truth_sha, rows=rows),
                                     indent=2, allow_nan=False) + "\n")
        print(f"block {index + 1}/{len(selected)} completed", flush=True)
    original = {(r["entry"], r["block"], r["method"]): r for r in frozen["rows"]}
    summary = dict(domain=args.domain, n_blocks=len(selected),
                   n_entries=len({e for e, _ in selected}),
                   mean_psnr_db=float(np.mean([r["psnr"] for r in rows])))
    summary["original_minus_prior_only"] = {
        method: dict(mean_db=float(np.mean(delta)),
                     positive_blocks=int(np.sum(np.array(delta) > 0)))
        for method in ("hqs", "observed_target", "swad")
        for delta in [[original[r["entry"], r["block"], method]["psnr"] - r["psnr"]
                       for r in rows]]}
    (ROOT / f"ia_pnp/prior_only_{args.domain}_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
