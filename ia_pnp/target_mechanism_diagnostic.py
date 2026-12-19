"""Locate the target-control difference before and after one frozen prior call."""
import json

import numpy as np
import torch

from journal_checks import ROOT, configuration, fit_contamination, responsibilities
from journal_checks import stable_components, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks, planes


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
    op = IdentityOperator()
    rows = []
    for entry, block in selected:
        y = planes(noisy[entry, block].clip(0, 1), device)
        x = planes(truth[entry, block], device).mean(1)
        obs = torch.ones_like(y, dtype=torch.bool)
        support, _, sigma, levels, _, pilot, predicted, shot, read = configuration(
            y, obs, op, prior, False)
        std = (shot * predicted + read).clamp((.55 * sigma)**2,
                                              (1.8 * sigma)**2).sqrt()
        rates = fit_contamination(y, predicted, std, support)
        logp, target, _ = stable_components(y, predicted, std)
        weight = support.to(y.dtype) * (sigma / std).square() * \
            responsibilities(y, logp, rates)[0]
        rho = .23 * (sigma / levels[1])**2
        masks = {"all": torch.ones_like(x, dtype=torch.bool),
                 "upper": y.mean(1) >= 1, "lower": y.mean(1) <= 0}
        assert masks["upper"].any()
        fits = {"observed": (weight * y + rho * pilot) / (weight + rho),
                "conditional": (weight * target + rho * pilot) / (weight + rho)}
        for method, fit in fits.items():
            states = {"unbounded_step": fit.mean(1),
                      "bounded_step": fit.clamp(0, 1).mean(1),
                      "after_prior": prior.denoise(fit.clamp(0, 1),
                                                   float(levels[1])).clamp(0, 1).mean(1)}
            for stage, estimate in states.items():
                for stratum, mask in masks.items():
                    if not mask.any():
                        continue
                    error = float((estimate[mask] - x[mask]).square().mean())
                    rows.append(dict(entry=entry, block=block, method=method,
                                     stage=stage, stratum=stratum, mse=error,
                                     count=int(mask.sum())))
        rows.append(dict(entry=entry, block=block, method="diagnostic",
                         stage="posterior", stratum="upper",
                         mean_inlier_posterior=float(responsibilities(y, logp, rates)[0]
                                                     .mean(1)[masks["upper"]].mean()),
                         mean_target_excess=float((target - y).mean(1)
                                                  [masks["upper"]].mean())))
        print(f"entry {entry} block {block}", flush=True)
    payload = dict(selection="observed upper endpoint fraction at least 1%",
                   n_blocks=len(selected), noisy_sha256=noisy_sha,
                   truth_sha256=truth_sha, rows=rows)
    (ROOT / "ia_pnp/target_mechanism_results.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n")
    for stage in ("unbounded_step", "bounded_step", "after_prior"):
        for stratum in ("all", "upper", "lower"):
            by_pair = {}
            for row in rows:
                if row["stage"] == stage and row["stratum"] == stratum:
                    by_pair.setdefault((row["entry"], row["block"]), {})[row["method"]] = row["mse"]
            ratios = [10 * np.log10(v["observed"] / v["conditional"])
                      for v in by_pair.values() if set(v) == {"observed", "conditional"}]
            if ratios:
                print(stage, stratum, len(ratios), float(np.mean(ratios)))


if __name__ == "__main__":
    main()
