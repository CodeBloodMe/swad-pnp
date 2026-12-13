"""Compare full HQS and SWaD-PnP continuations with matched clipping bounds."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import torch

from run_activation_benchmark import synchronize
from run_censored_benchmark import TASKS, configuration, development_images
from run_solver_fairness import POLICIES, SEEDS, TASK_NAMES
from swad_pnp.censored import fit_contamination, responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.degradations import BlurOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption

VARIANTS = tuple((method, policy, lower, upper)
                 for method in ("hqs", "swad")
                 for policy, lower, upper in POLICIES)


def load_reference(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    hashes, first_psnr = {}, {}
    for row in rows:
        case = int(row["image"]), row["task"], int(row["seed"])
        digest = hashes.setdefault(case, row["input_sha256"])
        if digest != row["input_sha256"]:
            raise ValueError(f"Inconsistent reference hashes for {case}")
        if row["task"] == "motion_gaussian" and row["solver"] == "fft":
            first_psnr[case, "hqs", row["policy"]] = float(row["psnr"])
        if row["task"] != "motion_gaussian" and row["solver"] == "pcg_3":
            first_psnr[case, "swad", row["policy"]] = float(row["psnr"])
    if (len(hashes), len(first_psnr)) != (30, 60):
        raise ValueError("Expected the complete one-update archive")
    return hashes, first_psnr


def branches(prior, op, clean, draw, missing, offset):
    y = draw.observation
    device = y.device
    synchronize(device)
    start = perf_counter()
    obs, mask, sigma, levels, _, pilot, mu, shot, read = configuration(y, draw.observed, op, prior, missing)
    synchronize(device)
    pilot_ms = 1e3 * (perf_counter() - start)
    start = perf_counter()
    std = (shot * mu + read).clamp((.55 * sigma)**2, (1.8 * sigma)**2).sqrt()
    rates = fit_contamination(y, mu, std, obs)
    precision = mask * (sigma / std).square()
    synchronize(device)
    calibration_ms = 1e3 * (perf_counter() - start)

    # Cycle the timing order while keeping a common pilot across all four paths.
    for method, policy, lower, upper in VARIANTS[offset:] + VARIANTS[:offset]:
        start = perf_counter()
        z = pilot
        stages = []
        for level in levels[1:]:
            rho = .23 * (sigma / level)**2
            if method == "swad":
                evidence, target, _ = stable_components(y, op.forward(z).clamp(0, 1), std)
                w = precision * responsibilities(y, evidence, rates)[0]
                x = op.solve_weighted_prox(target, w, z, rho, z, cg_iters=3,
                                           rtol=1e-7, clip=False)
            elif missing:
                x = op.solve_weighted_prox(y, mask, z, rho, z, cg_iters=3,
                                           rtol=1e-7, clip=False)
            else:
                x = op.solve_quadratic(y, z, rho)
            z = prior.denoise(x.clamp(lower, upper), float(level)).clamp(0, 1)
            stages.append(z)
        synchronize(device)
        continuation_ms = 1e3 * (perf_counter() - start)
        if not torch.isfinite(z).all():
            raise ValueError(f"Nonfinite restoration for {method}, {policy}")
        fitted_ms = calibration_ms if method == "swad" else 0.
        yield dict(method=method, policy=policy, lower=lower, upper=upper, prior_calls=len(levels),
                   psnr_step1=compute_psnr(stages[0], clean), psnr_step2=compute_psnr(stages[1], clean),
                   psnr=compute_psnr(z, clean), ssim=compute_ssim(z, clean),
                   pilot_ms=pilot_ms, calibration_ms=fitted_ms, continuation_ms=continuation_ms,
                   total_ms=pilot_ms + fitted_ms + continuation_ms)


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Archived one-update CSV")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    hashes, first_psnr = load_reference(args.reference)
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    print(json.dumps(dict(torch=torch.__version__, device=str(device),
                          gpu=torch.cuda.get_device_name(device) if device.type == "cuda" else None)), flush=True)
    offsets = dict.fromkeys(TASK_NAMES, 0)
    seen = set()
    writer = None
    with args.output.open("x", newline="", encoding="utf-8") as f:
        for image, clean in development_images(device):
            op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device)
            for task, _, read, peak, rate, mode, missing in TASKS:
                if task not in TASK_NAMES:
                    continue
                for base in SEEDS:
                    seed = base + image
                    case = image, task, seed
                    c = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255,
                                            poisson_peak=peak, impulse_rate=rate,
                                            impulse_mode=mode, missing_rate=missing)
                    digest = hashlib.sha256(c.observation.cpu().numpy().tobytes() +
                                            c.observed.cpu().numpy().tobytes()).hexdigest()
                    if case in seen or hashes.get(case) != digest:
                        raise ValueError(f"Observation mismatch or duplicate draw for {case}")
                    results = []
                    for metrics in branches(prior, op, clean, c, missing, offsets[task] % len(VARIANTS)):
                        expected = first_psnr.get((case, metrics["method"], metrics["policy"]))
                        error = abs(metrics["psnr_step1"] - expected) if expected is not None else None
                        if error is not None and error > 1e-3:
                            raise ValueError(f"One-update reproduction failed for {case}: {error} dB")
                        results.append(dict(image=image, task=task, seed=seed, input_sha256=digest,
                                            reference_step1_abs_error=error, **metrics))
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=list(results[0]))
                        writer.writeheader()
                    writer.writerows(results)
                    f.flush()
                    offsets[task] += 1
                    seen.add(case)
            print(f"Completed McMaster image {image}", flush=True)
    if seen != hashes.keys():
        raise ValueError("One or more archived draws were omitted")


if __name__ == "__main__":
    main()
