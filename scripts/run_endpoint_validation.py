"""Measure clipping-versus-replacement discrimination and a matched data update."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.special import expit
import torch

from endpoint_analysis import (PROBABILITY_BINS, RESIDUAL_BINS, best_f1_threshold,
                               calibrate_residual, probability_counts, residual_counts, score_metrics)
from run_activation_benchmark import gate_features, step
from run_censored_benchmark import TASKS, configuration, development_images, kodak_images
from swad_pnp.censored import fit_contamination, responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.corruption_truth import Component, corruption_truth
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.simulation import simulate_corruption

CONDITIONS = tuple(task for task in TASKS if task[0] not in ("gaussian", "motion_gaussian"))
DEVELOPMENT_SEEDS = (816731, 831443)
VALIDATION_SEEDS = (910417, 923527, 981113)
GROUPS = ("all", "endpoint")


def as_numpy(tensor):
    return tensor.detach().cpu().numpy()


def diagnostics(prior, operator, y, observed, missing, restore):
    obs, weight, sigma, levels, _, pilot, mu, shot, read = configuration(
        y, observed, operator, prior, missing)
    std = (shot * mu + read).clamp((.55 * sigma)**2, (1.8 * sigma)**2).sqrt()
    rates = fit_contamination(y, mu, std, obs)
    evidence, latent, correction = stable_components(y, mu, std)
    posterior = responsibilities(y, evidence, rates)
    at_endpoint = (y == 0) | (y == 1)
    log_replacement = torch.where(at_endpoint, (rates[1] / 2).log(), rates[0].log())
    log_odds = log_replacement - ((1 - rates.sum()).log() + evidence)
    residual = (y - mu).abs() / std
    support, _, fraction = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=.14, observed=obs)
    _, _, _, shot_map = estimate_poisson_gaussian_noise(y, support)
    features = gate_features(y, mu, obs, support > .5, fraction, shot_map)
    gate_active = (features["standardized_kurtosis"] or 0) > 5
    road = support == 0
    scores = dict(log_odds=log_odds, prob=posterior[1:].sum(0), residual=residual,
                  irls=1 - (1 + (residual / 2).square()).rsqrt(), road=road,
                  gated_road=road & gate_active)
    outputs = {}
    if restore:
        # Identical references, precision, step size, solver and denoiser.
        weights = weight * (sigma / std).square() * posterior[0]
        rho = .23 * (sigma / levels[1])**2
        for name, target in (("raw_target", y), ("latent_target", latent)):
            x, _, _ = step(operator, target, weights, pilot, rho, "pcg")
            z = prior.denoise(x.clamp(-.2, 1.2), float(levels[1])).clamp(0, 1)
            outputs[name] = (x, z)
    return scores, outputs, latent, correction, rates


def cases(split, device):
    images = kodak_images(device) if split == "kodak" else development_images(device)
    seeds = VALIDATION_SEEDS if split == "kodak" else DEVELOPMENT_SEEDS
    kernel = motion_kernel_2d(19, 35)
    for image, clean in images:
        for task, blur, read, peak, rate, mode, missing in CONDITIONS:
            op = BlurOperator(kernel, *clean.shape[-2:], device) if blur else IdentityOperator()
            for base_seed in seeds:
                seed = base_seed + image
                c = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255,
                                        poisson_peak=peak, impulse_rate=rate, impulse_mode=mode,
                                        missing_rate=missing)
                key = dict(image=image, task=task, seed=seed, blur=blur)
                yield key, clean, op, c, mode, rate, missing
        print(f"{split} image {image} complete", flush=True)
        if split == "smoke":
            break


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sample_groups(y, truth, scores):
    observed = truth.component != Component.MISSING
    replacement = truth.component >= Component.ENDPOINT_REPLACEMENT
    endpoint = observed & ((y == 0) | (y == 1))
    for name, mask in (("all", observed), ("endpoint", endpoint)):
        yield name, as_numpy(replacement[mask]), {k: as_numpy(v[mask]) for k, v in scores.items()}


def fit(prior, device, split, out):
    traces = []
    res = {group: np.zeros((2, RESIDUAL_BINS)) for group in GROUPS}
    post = {group: np.zeros((3, PROBABILITY_BINS)) for group in GROUPS}
    for key, clean, op, c, mode, rate, missing in cases(split, device):
        truth = corruption_truth(c, mode, rate)
        scores, _, _, _, _ = diagnostics(prior, op, c.observation, c.observed, missing, False)
        for group, labels, values in sample_groups(c.observation, truth, scores):
            res[group] += residual_counts(values["residual"], labels)
            post[group] += probability_counts(values["prob"], labels)
            traces.append(dict(key, support=group, n=len(labels), positives=int(labels.sum())))
    fitting = {}
    for group in GROUPS:
        a, b = calibrate_residual(res[group])
        grid = expit(a + b * (np.arange(RESIDUAL_BINS) + .5) / 20)
        # Compute decision thresholds from the same development histograms.
        index = np.minimum((grid * PROBABILITY_BINS).astype(int), PROBABILITY_BINS - 1)
        nr, er = [np.bincount(index, weights=row, minlength=PROBABILITY_BINS) for row in res[group]]
        fitting[group] = dict(intercept=float(a), slope=float(b),
                              residual_threshold=best_f1_threshold(np.stack((nr, er))),
                              posterior_threshold=best_f1_threshold(post[group]))
    (out / "calibration.json").write_text(json.dumps(fitting, indent=2), encoding="utf-8")
    write_csv(out / "development_counts.csv", traces)
    np.savez_compressed(out / "calibration_fit_counts.npz", **{f"{g}_{k}": table[g] for k, table
                        in (("residual", res), ("posterior", post)) for g in GROUPS})


def restoration_rows(key, clean, op, c, truth, outputs, latent):
    groups = {comp.name.lower(): truth.component == comp for comp in Component}
    groups["observed"] = truth.component != Component.MISSING
    for method, (x, z) in outputs.items():
        for stage, estimate in (("before_prior", x), ("after_prior", z)):
            error = (op.forward(estimate) - c.signal).square()
            for name, mask in groups.items():
                n = int(mask.sum())
                yield dict(key, method=method, stage=stage, space="measurement", region=name,
                           n=n, mse=float(error[mask].mean()) if n else None)
            yield dict(key, method=method, stage=stage, space="image", region="all",
                       n=estimate.numel(), mse=float((estimate - clean).square().mean()))
    mask = groups["clipped"]
    for method, target in (("raw_target", c.observation), ("latent_target", latent)):
        n = int(mask.sum())
        yield dict(key, method=method, stage="target", space="pre_clipping", region="clipped",
                   n=n, mse=float((target[mask] - truth.pre_clipping[mask]).square().mean()) if n else None)


def validate(prior, device, out, fit_config):
    stats, reconstruction, provenance = [], [], []
    reliability = defaultdict(lambda: np.zeros((3, PROBABILITY_BINS)))
    curves = defaultdict(lambda: np.zeros((2, RESIDUAL_BINS)))
    worst_delta = -float("inf")
    for key, clean, op, c, mode, rate, missing in cases("kodak", device):
        truth = corruption_truth(c, mode, rate)
        y = c.observation
        scores, outputs, latent, correction, rates = diagnostics(prior, op, y, c.observed, missing, True)
        assert all(torch.isfinite(output).all() for pair in outputs.values() for output in pair)
        provenance.append(dict(key, input_sha256=hashlib.sha256(as_numpy(y).tobytes() +
                               as_numpy(c.observed).tobytes()).hexdigest(),
                               nominal_uniform=truth.nominal_replacement_rates[0],
                               nominal_endpoint=truth.nominal_replacement_rates[1],
                               fitted_uniform=float(rates[0]), fitted_endpoint=float(rates[1])))
        for group, labels, v in sample_groups(y, truth, scores):
            cfg = fit_config[group]
            p_residual = expit(cfg["intercept"] + cfg["slope"] * np.minimum(v["residual"], 12.))
            methods = {
                "posterior": (v["log_odds"], v["prob"], cfg["posterior_threshold"], None),
                "residual": (v["residual"], p_residual, cfg["residual_threshold"], None),
                "smooth_irls": (v["irls"], None, None, p_residual >= cfg["residual_threshold"]),
                "road": (v["road"], None, None, v["road"]),
                "gated_road": (v["gated_road"], None, None, v["gated_road"]),
                "inlier_only": (np.zeros(len(labels)), np.zeros(len(labels)), 1., None),
            }
            for method, (rank, prob, threshold, hard) in methods.items():
                stats.append(dict(key, support=group, method=method,
                                  **score_metrics(rank, prob, labels, threshold, hard)))
                if prob is not None:
                    reliability[key["task"], group, method] += probability_counts(prob, labels)
            curves[key["task"], group] += residual_counts(v["residual"], labels)
        rows = list(restoration_rows(key, clean, op, c, truth, outputs, latent))
        reconstruction.extend(rows)
        if key["task"] == "salt":
            mse = {r["method"]: r["mse"] for r in rows if r["stage"] == "after_prior"
                   and r["space"] == "measurement" and r["region"] == "clipped"}
            delta = mse["latent_target"] - mse["raw_target"]
            if delta > worst_delta:
                worst_delta = delta
                np.savez_compressed(out / "worst_salt_example.npz", **key,
                                    observation=as_numpy(y), clean=as_numpy(clean),
                                    component=as_numpy(truth.component),
                                    probability=as_numpy(scores["prob"]), correction=as_numpy(correction),
                                    raw=as_numpy(outputs["raw_target"][1]),
                                    corrected=as_numpy(outputs["latent_target"][1]), delta=delta)
    write_csv(out / "classification.csv", stats)
    write_csv(out / "restoration.csv", reconstruction)
    write_csv(out / "provenance.csv", provenance)
    np.savez_compressed(out / "curve_bins.npz",
                        **{"_".join(key): value for key, value in reliability.items()},
                        **{"_".join((*key, "residual_ranking")): value for key, value in curves.items()})


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("smoke", "development", "kodak"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--calibration", type=Path)
    args = parser.parse_args()
    if args.split == "kodak" and args.calibration is None:
        parser.error("Provide the frozen development calibration")
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    args.output.mkdir(exist_ok=False)
    if args.split == "kodak":
        frozen = args.calibration.read_bytes()
        (args.output / "calibration.json").write_bytes(frozen)
        validate(prior, device, args.output, json.loads(frozen))
    else:
        fit(prior, device, args.split, args.output)


if __name__ == "__main__":
    main()
