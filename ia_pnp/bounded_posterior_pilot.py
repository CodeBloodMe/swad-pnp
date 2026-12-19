"""Exploratory one-step bounded posterior mean under the existing event likelihood.

This is a candidate measurement update, not the released SWaD-PnP algorithm.
The 29 saturated SIDD-CC blocks were already explored; no held-out claim follows.
"""
import json
import math

import numpy as np
import torch

from journal_checks import ROOT, configuration, fit_contamination, responsibilities
from journal_checks import stable_components, IdentityOperator, load_frozen_drunet
from real_raw_validation import read_blocks, planes


NODES = 96
WINDOW_SD = 8


def posterior_mean(y, center, std, rates, global_sigma, rho, nodes, quad_weights):
    """Compute E[mu | y] for mu in [0,1] and truncated Gaussian split prior.

    Prior variance equals global_sigma**2/rho, matching the scaling in the
    current quadratic split step. One-dimensional quadrature is per pixel.
    """
    y5, c5, s5 = y.unsqueeze(-1), center.unsqueeze(-1), std.unsqueeze(-1)
    tau = global_sigma / math.sqrt(float(rho))
    left = (c5 - WINDOW_SD * tau).clamp(0, 1)
    right = (c5 + WINDOW_SD * tau).clamp(0, 1)
    mu = left + (right - left) * nodes.view(1, 1, 1, 1, -1)
    log_density = -.5 * ((y5 - mu) / s5).square() - s5.log() - \
        .5 * math.log(2 * math.pi)
    log_low = torch.special.log_ndtr(-mu / s5)
    log_high = torch.special.log_ndtr((mu - 1) / s5)
    low, high = y5 == 0, y5 == 1
    log_inlier = torch.where(low, log_low, torch.where(high, log_high, log_density))
    pg = (1 - rates[0] - rates[1]).log()
    log_replacement = torch.where(low | high, (rates[1] / 2).log(),
                                  rates[0].log())
    log_likelihood = torch.logaddexp(pg + log_inlier, log_replacement)
    log_prior = -.5 * ((mu - c5) / tau).square()
    log_mass = log_likelihood + log_prior + quad_weights.log().view(1, 1, 1, 1, -1)
    weights = torch.softmax(log_mass, dim=-1)
    return (weights * mu).sum(-1)


@torch.inference_mode()
def main():
    scan = json.loads((ROOT / "ia_pnp/real_raw_endpoint_scan.json").read_text())
    selected = [(r["entry"], r["block"]) for r in scan["rows"]
                if r["noisy_upper"] >= .01]
    assert len(selected) == 29
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    abscissa, weights = np.polynomial.legendre.leggauss(NODES)
    nodes = torch.as_tensor((abscissa + 1) / 2, device=device, dtype=torch.float32)
    quad_weights = torch.as_tensor(weights / 2, device=device, dtype=torch.float32)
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
        fits = {"observed_target": (weight * y + rho * pilot) / (weight + rho),
                "swad_target": (weight * target + rho * pilot) / (weight + rho),
                "bounded_posterior_mean": posterior_mean(
                    y, pilot, std, rates, sigma, rho, nodes, quad_weights)}
        upper = y.mean(1) >= 1
        for method, fit in fits.items():
            for stage, estimate in (("bounded_step", fit.clamp(0, 1).mean(1)),
                                    ("after_prior", prior.denoise(
                                        fit.clamp(0, 1), float(levels[1])).clamp(0, 1).mean(1))):
                mse = float((estimate - x).square().mean())
                upper_mse = float((estimate[upper] - x[upper]).square().mean())
                rows.append(dict(entry=entry, block=block, method=method, stage=stage,
                                 mse=mse, upper_mse=upper_mse,
                                 psnr=-10 * math.log10(max(mse, 1e-15))))
        print(f"entry {entry} block {block}", flush=True)
    payload = dict(n_blocks=len(selected), n_entries=4, quadrature_nodes=NODES,
                   quadrature_window_sd=WINDOW_SD,
                   prior_variance="global_sigma^2/rho, truncated to [0,1]",
                   selection="native noisy upper-saturation fraction >=1%",
                   noisy_sha256=noisy_sha, truth_sha256=truth_sha, rows=rows)
    (ROOT / "ia_pnp/bounded_posterior_pilot.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n")
    for stage in ("bounded_step", "after_prior"):
        group = [r for r in rows if r["stage"] == stage]
        for method in fits:
            sub = [r for r in group if r["method"] == method]
            print(stage, method, "mean_psnr", float(np.mean([r["psnr"] for r in sub])),
                  "mean_upper_mse", float(np.mean([r["upper_mse"] for r in sub])))


if __name__ == "__main__":
    main()
