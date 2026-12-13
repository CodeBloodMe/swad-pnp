"""Matched-prior screening of residual weights on eight McMaster development images.

Uses four DRUNet calls for every method. This identity-only screen is
exploratory and does not participate in held-out evaluation.
"""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
import numpy as np
import torch

from swad_pnp.degradations import IdentityOperator
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption


def weight(style, standardized):
    r = standardized / 2.9
    if style == "hard":
        return (r <= 1).to(r)
    if style == "huber":
        return 1 / r.clamp(min=1)
    if style == "cauchy":
        return 1 / (1 + r.square())
    if style == "tukey":
        return (1 - r.square()).clamp(min=0).square()
    if style == "soft":
        return torch.sigmoid(8 * (1 - r))
    raise ValueError(f"Unknown weighting style: {style}")


def restore(prior, raw, repaired, sigma_ref, scale, style):
    target = repaired if style == "road_then_hqs" else raw
    z = target.clone()
    schedule = np.geomspace(49 / 255, max(3 / 255, sigma_ref * 0.9), 4)
    for sigma_d in schedule:
        rho = 0.23 * (sigma_ref / sigma_d)**2
        reliability = 1.0 if style in {"hqs", "road_then_hqs"} else weight(style, (raw - z).abs() / scale)
        x = (reliability * target + rho * z) / (reliability + rho)
        z = prior.denoise(x, float(sigma_d)).clamp(0, 1)
    return z


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    variants = ("hqs", "road_then_hqs", "hard", "huber", "cauchy", "tukey", "soft")
    settings = [("gaussian", None, 0.0, "sp"), ("shot_read_sp", 30, 0.1, "sp"),
                ("shot_read_rand", 30, 0.1, "rand")]
    scenes, seeds = (1, 2, 4, 5, 7, 8, 10, 12), (17, 43, 71)
    out_fields = ("image_id", "input_sha256", "task", "seed", "method", "device", "prior_calls", "psnr", "ssim")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.archive) as archive, args.out.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields)
        writer.writeheader()
        for scene in scenes:
            with Image.open(io.BytesIO(archive.read(f"McM/{scene}.tif", pwd=b"McM_CDM"))) as im:
                pixels = np.array(im.convert("RGB"))
            h, w = pixels.shape[:2]
            top, left = (h - 256) // 2, (w - 256) // 2
            clean = torch.from_numpy(pixels[top:top+256, left:left+256]).permute(2, 0, 1)[None]
            clean = clean.to(device=device, dtype=torch.float32) / 255
            for task, peak, rate, mode in settings:
                for seed in seeds:
                    scene_seed = scene * 1000 + seed
                    corrupted = simulate_corruption(clean, IdentityOperator(), seed=scene_seed, poisson_peak=peak,
                                                    gaussian_sigma=15 / 255, impulse_rate=rate, impulse_mode=mode)
                    raw = corrupted.observation
                    digest = hashlib.sha256(raw.cpu().contiguous().numpy().tobytes()).hexdigest()
                    mask, repaired, _ = detect_impulse_outliers(raw, k_mad=4.6, min_road_thresh=0.14)
                    _, _, sigma_ref, _ = estimate_poisson_gaussian_noise(raw)
                    _, _, _, scale = estimate_poisson_gaussian_noise(raw, mask)
                    sigma_ref = max(sigma_ref, 2 / 255)
                    scale = scale.clamp(min=0.035)
                    for style in variants:
                        output = restore(prior, raw, repaired, sigma_ref, scale, style)
                        writer.writerow(dict(image_id=scene, input_sha256=digest, task=task, seed=seed,
                                             method=style, device=device.type, prior_calls=4,
                                             psnr=compute_psnr(output, clean), ssim=compute_ssim(output, clean)))
                f.flush()
            print(f"Finished McMaster development image {scene} on {device}.", flush=True)


if __name__ == "__main__":
    main()
