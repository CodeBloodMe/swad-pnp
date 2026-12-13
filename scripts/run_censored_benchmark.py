"""Paired test of censored replacement likelihood with a shared frozen prior."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from PIL import Image
import torch
from run_activation_benchmark import gate_features, get_image, step, synchronize
from swad_pnp.censored import components, fit_contamination, responsibilities
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption

# Peak 20 is a shot-noise stress condition. The second restoration operator
# includes known motion blur and 20% missing RGB pixels.
TASKS = (
    ("gaussian", False, 25, None, 0., "sp", 0.),
    ("shot_read", False, 10, 20, 0., "sp", 0.),
    ("salt", False, 10, 20, .05, "sp", 0.),
    ("uniform", False, 10, 20, .10, "rand", 0.),
    ("motion_gaussian", True, 20, None, 0., "sp", 0.),
    ("motion_salt", True, 10, 30, .05, "sp", .20),
    ("motion_uniform", True, 10, 30, .10, "rand", .20),
)
METHODS = ("hqs", "road", "irls", "weighted", "no_latent", "no_replacement", "censored")


def configuration(y, observed, operator, prior, missing):
    obs = observed.expand_as(y)
    weights = obs.to(y.dtype)
    shot, read, sigma, _ = estimate_poisson_gaussian_noise(y, obs)
    sigma = max(sigma, 2 / 255)
    blur = isinstance(operator, BlurOperator)
    levels = np.geomspace(max(49 / 255, 1.8 * sigma),
                          max((7.65 if blur else 3) / 255, sigma * (.85 if blur else .9)), 4)
    solver = "pcg" if missing else "uniform"
    first, _, _ = step(operator, y, weights, y, .23 * (sigma / levels[0])**2, solver)
    pilot = prior.denoise(first.clamp(-.2, 1.2), float(levels[0])).clamp(0, 1)
    predicted = operator.forward(pilot).clamp(0, 1)
    return obs, weights, sigma, levels, solver, pilot, predicted, shot, read


def evaluate(prior, operator, y, observed, missing, methods=METHODS, return_images=False):
    device = y.device
    synchronize(device)
    start = perf_counter()
    obs, weights, sigma, levels, solver, pilot, predicted, shot, read = configuration(
        y, observed, operator, prior, missing)
    synchronize(device)
    shared_ms = 1000 * (perf_counter() - start)

    start = perf_counter()
    support, repaired, fraction = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=.14, observed=obs)
    _, _, _, shot_map = estimate_poisson_gaussian_noise(y, support)
    features = gate_features(y, predicted, obs, support > .5, fraction, shot_map)
    road_active = (features["standardized_kurtosis"] or 0) > 5
    synchronize(device)
    road_ms = 1000 * (perf_counter() - start)

    start = perf_counter()
    std = (shot * predicted + read).clamp(min=(.55 * sigma)**2, max=(1.8 * sigma)**2).sqrt()
    rates = fit_contamination(y, predicted, std, obs)
    precision = weights * (sigma / std).square()
    synchronize(device)
    mixture_ms = 1000 * (perf_counter() - start)
    salt, uniform = rates.flip(0).tolist()
    records = {}
    for method in methods:
        synchronize(device)
        start = perf_counter()
        z = pilot
        for level in levels[1:]:
            target, weight, linear_solver = y, weights, solver
            if method == "road" and road_active:
                if isinstance(operator, IdentityOperator):
                    target = repaired
                else:
                    weight, linear_solver = support, "pcg"
            elif method == "weighted":
                weight, linear_solver = precision, "pcg"
            elif method in ("irls", "no_latent", "no_replacement", "censored"):
                mu = operator.forward(z).clamp(0, 1)
                linear_solver = "pcg"
                if method == "irls":
                    weight = precision / (1 + ((y - mu) / (2 * std)).square()).sqrt()
                else:
                    evidence, latent = components(y, mu, std)
                    keep = 1 if method == "no_replacement" else responsibilities(y, evidence, rates)[0]
                    target = y if method == "no_latent" else latent
                    weight = precision * keep
            x, _, _ = step(operator, target, weight, z, .23 * (sigma / level)**2, linear_solver)
            z = prior.denoise(x.clamp(-.2, 1.2), float(level)).clamp(0, 1)
        synchronize(device)
        extra = road_ms if method == "road" else 0.
        if method in ("no_latent", "censored"):
            extra = mixture_ms
        records[method] = (z, shared_ms + extra + 1000 * (perf_counter() - start))
    return records, dict(uniform_rate=uniform, salt_rate=salt, kurtosis=features["standardized_kurtosis"])


def kodak_images(device):
    root = Path("data/Kodak24")
    hashes = dict(line.split()[::-1] for line in (root / "SHA256SUMS").read_text().splitlines())
    for number in range(1, 25):
        path = root / f"kodim{number:02d}.png"
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.name]:
            raise ValueError(f"Source hash mismatch: {path}")
        with Image.open(path) as image:
            rgb = np.array(image.convert("RGB"))
        h, w = rgb.shape[:2]
        top, left = (h - 256) // 2, (w - 256) // 2
        crop = rgb[top:top + 256, left:left + 256]
        yield number, torch.from_numpy(crop).permute(2, 0, 1)[None].to(device, torch.float32) / 255


def development_images(device):
    with ZipFile("data/McMaster_official.zip") as archive:
        for number in (1, 4, 5, 7, 10):
            yield number, get_image(archive, number, device)


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "kodak"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    kernel = motion_kernel_2d(19, 35)
    print(json.dumps(dict(device=str(device), torch=torch.__version__, methods=METHODS, tasks=TASKS)), flush=True)
    images = kodak_images(device) if args.split == "kodak" else development_images(device)
    writer = None
    with args.output.open("x", newline="") as f:
        for image_id, clean in images:
            for task, blur, read, peak, impulse, mode, missing in TASKS:
                operator = BlurOperator(kernel, *clean.shape[-2:], device) if blur else IdentityOperator()
                seed = (67931 if args.split == "kodak" else 23609) + image_id
                c = simulate_corruption(clean, operator, seed=seed, gaussian_sigma=read/255,
                                        poisson_peak=peak, impulse_rate=impulse, impulse_mode=mode,
                                        missing_rate=missing)
                outputs, diagnostics = evaluate(prior, operator, c.observation, c.observed, missing)
                digest = hashlib.sha256(c.observation.cpu().numpy().tobytes()
                                        + c.observed.cpu().numpy().tobytes()).hexdigest()
                for method, (z, elapsed) in outputs.items():
                    row = dict(image=image_id, task=task, seed=seed, method=method, input_sha256=digest,
                               psnr=compute_psnr(z, clean), ssim=compute_ssim(z, clean),
                               path_ms=elapsed, **diagnostics)
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                f.flush()
            print(f"{args.split} {image_id} complete", flush=True)


if __name__ == "__main__":
    main()
