"""Paired development check of clipping, FFT parity and weighted PCG budgets."""
import argparse
import csv
import hashlib
from pathlib import Path
from time import perf_counter

import torch

from run_activation_benchmark import synchronize
from run_censored_benchmark import TASKS, configuration, development_images
from swad_pnp.censored import fit_contamination, responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.degradations import BlurOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption

TASK_NAMES = ("motion_gaussian", "motion_salt", "motion_uniform")
BUDGETS = (1, 3, 5, 10, 20, 100)
POLICIES = (("display", 0., 1.), ("extended", -.2, 1.2))
SEEDS = (541229, 664331)


def compute_case(prior, op, clean, c, missing, key):
    y = c.observation
    obs, mask, sigma, levels, _, pilot, mu, shot, read = configuration(
        y, c.observed, op, prior, missing)
    level = float(levels[1])
    rho = .23 * (sigma / level)**2
    if missing:
        std = (shot * mu + read).clamp((.55 * sigma)**2, (1.8 * sigma)**2).sqrt()
        rates = fit_contamination(y, mu, std, obs)
        evidence, target, _ = stable_components(y, mu, std)
        weight = mask * (sigma / std).square() * responsibilities(y, evidence, rates)[0]
        options = [(f"pcg_{n}", n, weight, "posterior") for n in BUDGETS]
        options.append(("pcg_3_mask_only", 3, mask, "mask_only"))
    else:
        target = y
        options = [("fft", 0, mask, "uniform"), ("pcg_3", 3, mask, "uniform")]
    device = clean.device
    gpu = device.type == "cuda"
    for name, iterations, w, fidelity in options:
        rhs = op.adjoint(w * target) + rho * pilot
        synchronize(device)
        if gpu:
            torch.cuda.reset_peak_memory_stats(device)
        start = perf_counter()
        if iterations:
            x = op.solve_weighted_prox(target, w, pilot, rho, pilot, cg_iters=iterations,
                                       rtol=1e-7, clip=False)
        else:
            x = op.solve_quadratic(target, pilot, rho)
        synchronize(device)
        solver_ms = 1000 * (perf_counter() - start)
        solver_memory = torch.cuda.max_memory_allocated(device) if gpu else None
        prediction = op.forward(x)
        residual = (op.adjoint(w * prediction) + rho * x - rhs).norm() / rhs.norm().clamp_min(1e-12)
        objective = (.5 * (w * (prediction - target).square()).sum()
                     + .5 * rho * (x - pilot).square().sum())
        for policy, lower, upper in POLICIES:
            synchronize(device)
            if gpu:
                torch.cuda.reset_peak_memory_stats(device)
            start = perf_counter()
            z = prior.denoise(x.clamp(lower, upper), level).clamp(0, 1)
            synchronize(device)
            prior_ms = 1000 * (perf_counter() - start)
            rows = dict(key, solver=name, fidelity=fidelity, policy=policy, iteration_cap=iterations,
                        relative_residual=float(residual), objective=float(objective), rho=rho,
                        clipped_fraction=float(((x < lower) | (x > upper)).float().mean()),
                        psnr=compute_psnr(z, clean), ssim=compute_ssim(z, clean),
                        solver_ms=solver_ms, prior_ms=prior_ms, solver_peak_bytes=solver_memory,
                        prior_peak_bytes=torch.cuda.max_memory_allocated(device) if gpu else None)
            yield rows


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    writer = None
    with args.output.open("x", newline="", encoding="utf-8") as f:
        for image, clean in development_images(device):
            op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device)
            for task, _, read, peak, rate, mode, missing in TASKS:
                if task not in TASK_NAMES:
                    continue
                for base in SEEDS[:1] if args.smoke else SEEDS:
                    seed = base + image
                    c = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255,
                                            poisson_peak=peak, impulse_rate=rate,
                                            impulse_mode=mode, missing_rate=missing)
                    digest = hashlib.sha256(c.observation.cpu().numpy().tobytes() +
                                            c.observed.cpu().numpy().tobytes()).hexdigest()
                    key = dict(image=image, seed=seed, task=task, input_sha256=digest)
                    for row in compute_case(prior, op, clean, c, missing, key):
                        if writer is None:
                            writer = csv.DictWriter(f, fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow(row)
                    f.flush()
            print(f"Completed development image {image}", flush=True)
            if args.smoke:
                break


if __name__ == "__main__":
    main()
