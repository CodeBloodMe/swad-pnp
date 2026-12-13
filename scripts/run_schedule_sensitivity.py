"""Cross annealed and flat continuation schedules on archived development draws."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import geometric_mean
from time import perf_counter

import torch

from run_activation_benchmark import synchronize
from run_censored_benchmark import TASKS, configuration, development_images
from run_solver_fairness import SEEDS, TASK_NAMES
from swad_pnp.censored import fit_contamination
from swad_pnp.continuation import continue_blur
from swad_pnp.degradations import BlurOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption

METHODS = ("hqs", "swad")
VARIANTS = (("annealed", "annealed"), ("flat", "annealed"), ("annealed", "flat"), ("flat", "flat"))
SCORES = ("psnr_step1", "psnr_step2", "psnr", "ssim")


def load_archive(path):
    archive = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            if row["policy"] != "display":
                continue
            key = (int(row["image"]), row["task"], int(row["seed"]), row["method"])
            if key in archive or row["prior_calls"] != "4":
                raise ValueError(f"Duplicated or incompatible archive entry: {key}")
            archive[key] = row
    if len(archive) != 60:
        raise ValueError("Expected the 60 matched display-bound archive rows")
    return archive


def evaluate(prior, operator, clean, draw, missing, check_anchor, offset):
    y = draw.observation
    obs, mask, sigma, original_levels, _, pilot, prediction, shot, read = configuration(
        y, draw.observed, operator, prior, missing)
    std = (shot * prediction + read).clamp((.55 * sigma)**2, (1.8 * sigma)**2).sqrt()
    calibration = (std, mask * (sigma / std).square(), fit_contamination(y, prediction, std, obs))
    levels = tuple(float(level) for level in original_levels[1:])
    penalties = tuple(.23 * (sigma / level)**2 for level in levels)
    schedules = {"annealed": levels, "flat": (geometric_mean(levels),) * len(levels)}
    data_steps = {"annealed": penalties, "flat": (geometric_mean(penalties),) * len(penalties)}
    variants = [(method, denoiser, penalty)
                for method in METHODS
                for denoiser, penalty in (VARIANTS if check_anchor else VARIANTS[1:])]
    order = offset % len(variants)
    for method, denoiser, penalty in variants[order:] + variants[:order]:
        synchronize(clean.device)
        start = perf_counter()
        iterates = list(continue_blur(prior, operator, pilot, y, mask, schedules[denoiser],
                                     data_steps[penalty], missing=missing,
                                     calibration=calibration if method == "swad" else None))
        synchronize(clean.device)
        elapsed = 1000 * (perf_counter() - start)
        if not all(torch.isfinite(x).all() for x in iterates):
            raise ValueError("A continuation produced non-finite values")
        psnr = [compute_psnr(x, clean) for x in iterates]
        yield dict(method=method, denoiser=denoiser, penalty=penalty, prior_calls=1 + len(iterates),
                   level_1=schedules[denoiser][0], level_2=schedules[denoiser][1],
                   level_3=schedules[denoiser][2], rho_1=data_steps[penalty][0],
                   rho_2=data_steps[penalty][1], rho_3=data_steps[penalty][2],
                   psnr_step1=psnr[0], psnr_step2=psnr[1], psnr=psnr[2],
                   ssim=compute_ssim(iterates[-1], clean), continuation_ms=elapsed, source="measured")


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    archive = load_archive(args.archive)
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    print(json.dumps(dict(torch=torch.__version__, device=str(device),
                          gpu=torch.cuda.get_device_name(device) if device.type == "cuda" else None)), flush=True)
    writer = None
    seen = set()
    checks = set()
    count = dict.fromkeys(TASK_NAMES, 0)
    with args.output.open("x", newline="", encoding="utf-8") as f:
        for image, clean in development_images(device):
            op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device)
            for task, _, read, peak, rate, mode, missing in TASKS:
                if task not in TASK_NAMES:
                    continue
                for offset in SEEDS:
                    seed = offset + image
                    case = image, task, seed
                    c = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255,
                                            poisson_peak=peak, impulse_rate=rate,
                                            impulse_mode=mode, missing_rate=missing)
                    digest = hashlib.sha256(c.observation.cpu().numpy().tobytes() +
                                            c.observed.cpu().numpy().tobytes()).hexdigest()
                    if case in seen or any(archive[*case, method]["input_sha256"] != digest for method in METHODS):
                        raise ValueError(f"Observation mismatch or duplicate draw for {case}")
                    rows = []
                    for result in evaluate(prior, op, clean, c, missing, task not in checks, count[task]):
                        if (result["denoiser"], result["penalty"]) == VARIANTS[0]:
                            anchor = archive[*case, result["method"]]
                            if any(abs(result[m] - float(anchor[m])) > 1e-4 for m in SCORES):
                                raise ValueError(f"Annealed control failed to reproduce {case}")
                        rows.append(result)
                    if task in checks:
                        for method in METHODS:
                            anchor = archive[*case, method]
                            rows.append(dict(method=method, denoiser="annealed", penalty="annealed",
                                             prior_calls=4, **{m: anchor[m] for m in SCORES},
                                             continuation_ms=anchor["continuation_ms"], source="archive"))
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=["image", "task", "seed", "input_sha256"]
                                                + list(rows[0]))
                        writer.writeheader()
                    for row in rows:
                        writer.writerow(dict(image=image, task=task, seed=seed, input_sha256=digest, **row))
                    f.flush()
                    checks.add(task)
                    seen.add(case)
                    count[task] += 1
            print(f"Completed McMaster image {image}", flush=True)
    if len(seen) != 30 or checks != set(TASK_NAMES):
        raise ValueError("The expected sensitivity grid is incomplete")


if __name__ == "__main__":
    main()
