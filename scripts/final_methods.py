"""Shared-pilot continuations used by the frozen evaluation and deployment."""
import math
from time import perf_counter

import torch

from run_activation_benchmark import gate_features, synchronize
from run_censored_benchmark import configuration
from swad_pnp.censored import fit_contamination, responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.cho_baseline import cho_periodic
from swad_pnp.degradations import IdentityOperator
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise


def median_target(y, observed):
    # Replicate boundary samples and exclude unknown measurements from the median.
    known = torch.where(observed, y, torch.nan)
    padded = torch.nn.functional.pad(known, (1, 1, 1, 1), mode="replicate")
    samples = padded.unfold(-2, 3, 1).unfold(-2, 3, 1).flatten(-2)
    return samples.nanmedian(dim=-1).values.nan_to_num(.5)


def restore_grid(prior, op, y, observed, methods, cho_config, *, oracle=None):
    if oracle is None and any(m.startswith("oracle_") for m in methods):
        raise ValueError("Oracle data are required for explicitly labeled oracle methods")
    device = y.device
    gpu = device.type == "cuda"
    missing = not bool(observed.all())
    identity = isinstance(op, IdentityOperator)
    synchronize(device)
    start = perf_counter()
    obs, weights, sigma, levels, _, pilot, mu, shot, read = configuration(y, observed, op, prior, missing)
    synchronize(device)
    pilot_seconds = perf_counter() - start
    start = perf_counter()
    std = (shot * mu + read).clamp((.55 * sigma)**2, (1.8 * sigma)**2).sqrt()
    rates = fit_contamination(y, mu, std, obs)
    synchronize(device)
    calibration_seconds = perf_counter() - start
    if "road" in methods:
        start = perf_counter()
        support, repaired, fraction = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=.14, observed=obs)
        _, _, _, road_std = estimate_poisson_gaussian_noise(y, support)
        features = gate_features(y, mu, obs, support > .5, fraction, road_std)
        road_active = (features["standardized_kurtosis"] or 0.) > 5.
        synchronize(device)
        road_seconds = perf_counter() - start
    if "median" in methods:
        start = perf_counter()
        filtered = median_target(y, obs)
        synchronize(device)
        median_seconds = perf_counter() - start

    for method in methods:
        synchronize(device)
        if gpu:
            torch.cuda.reset_peak_memory_stats(device)
        start = perf_counter()
        if method == "cho":
            choice = cho_config[str(int(missing))]
            z = cho_periodic(y, obs, op, sigma * choice["sigma_factor"], choice["regularization"])
            extra = 0.
        else:
            z = pilot
            local_std = oracle.variance.clamp_min(1e-8).sqrt() if method == "oracle_variance" else std
            precision = weights * (sigma / local_std).square()
            local_rates = y.new_tensor(oracle.nominal_replacement_rates) if method == "oracle_rates" else rates
            for level in levels[1:]:
                rho = .23 * (sigma / level)**2
                target, w = y, weights
                if method == "road" and road_active:
                    if identity:
                        target = repaired
                    else:
                        w = support
                elif method == "median":
                    target = filtered
                elif method == "weighted":
                    w = precision
                elif method in ("irls", "cho_pnp"):
                    predicted = op.forward(z)
                    if method == "cho_pnp":
                        choice = cho_config[str(int(missing))]
                        scale = sigma * choice["sigma_factor"]
                        logits = math.log(9 / (math.sqrt(2 * math.pi) * scale)) - .5 * ((y - predicted) / scale).square()
                        w = weights * logits.sigmoid() * ((predicted >= 0) & (predicted <= 1))
                    else:
                        w = precision / (1 + ((y - predicted.clamp(0, 1)) / (2 * std)).square()).sqrt()
                elif method not in ("hqs", "road"):
                    predicted = op.forward(z).clamp(0, 1)
                    evidence, latent, _ = stable_components(y, predicted, local_std)
                    if method == "updated_rates":
                        local_rates = fit_contamination(y, predicted, local_std, obs)
                    keep = 1.
                    if method == "oracle_labels":
                        keep = oracle.component < 3
                    elif method != "no_replacement":
                        keep = responsibilities(y, evidence, local_rates)[0]
                    target, w = (y if method == "no_latent" else latent), precision * keep
                if identity:
                    x = (w * target + rho * z) / (w + rho)
                elif not missing and (method in ("hqs", "median") or (method == "road" and not road_active)):
                    x = op.solve_quadratic(target, z, rho)
                else:
                    x = op.solve_weighted_prox(target, w, z, rho, z, cg_iters=3, rtol=1e-7, clip=False)
                z = prior.denoise(x.clamp(0, 1), float(level)).clamp(0, 1)
            extra = pilot_seconds
            if method == "road":
                extra += road_seconds
            elif method == "median":
                extra += median_seconds
            elif method in ("swad", "no_latent", "oracle_variance", "updated_rates"):
                extra += calibration_seconds
        synchronize(device)
        elapsed = perf_counter() - start + extra
        if not torch.isfinite(z).all():
            raise ValueError(f"Nonfinite output for {method}")
        peak = torch.cuda.max_memory_allocated() if gpu else None
        yield method, z, elapsed, peak, (0 if method == "cho" else 4), tuple(float(r) for r in rates)
