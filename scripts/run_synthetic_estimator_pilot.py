"""Measure the unmodified Phase 2 estimator and ROAD detector on synthetic truth."""
import argparse
import csv
from pathlib import Path

import torch

from swad_pnp.degradations import IdentityOperator
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.simulation import simulate_corruption


def scenes():
    axis = torch.arange(160)
    ramp = torch.linspace(0.15, 0.8, axis.numel()).expand(axis.numel(), -1)
    yy, xx = torch.meshgrid(axis, axis, indexing="ij")
    patch = (yy >= 40) & (yy < 120) & (xx > 20) & (xx < 140)
    checker = (2 * ((yy + xx) % 2) - 1) * 0.12
    yield "ramp", ramp, torch.zeros_like(ramp, dtype=torch.bool)
    yield "checker_patch", ramp + checker * patch, patch
    edge = ((xx >= 40) & (xx < 120)) ^ ((yy >= 40) & (yy < 120))
    edge_boundary = (edge ^ torch.roll(edge, 1, -1)) | (edge ^ torch.roll(edge, 1, -2))
    yield "rectangular_edges", 0.25 + 0.4 * edge + 0.1 * ramp, edge_boundary


def records():
    tasks = [
        ("gaussian", None, 0.0, "sp", 0.0),
        ("shot_read", 30.0, 0.0, "sp", 0.0),
        ("shot_read_sp", 30.0, 0.10, "sp", 0.0),
        ("shot_read_random", 30.0, 0.10, "rand", 0.0),
        ("shot_read_sp_missing", 30.0, 0.10, "sp", 0.4),
    ]
    seeds = (17, 43, 71, 101, 137)
    for scene, pixels, texture in scenes():
        image = pixels[None, None]
        for task, peak, rate, mode, missing in tasks:
            for seed in seeds:
                c = simulate_corruption(image, IdentityOperator(), seed=seed, poisson_peak=peak,
                                        gaussian_sigma=15 / 255, impulse_rate=rate, impulse_mode=mode,
                                        missing_rate=missing)
                road, _, fraction = detect_impulse_outliers(c.observation, k_mad=4.6, min_road_thresh=0.14,
                                                          observed=c.observed)
                estimates = {
                    "validity_only": c.observed,
                    "road": road > 0.5,
                    "oracle_support": c.observed & ~c.impulse,
                }
                detected = c.observed & (road <= 0.5)
                for estimator, support in estimates.items():
                    gain, read, _, sigma = estimate_poisson_gaussian_noise(c.observation, support)
                    for region, area in (("smooth", ~texture), ("textured_or_edge", texture)):
                        valid = c.observed & area
                        if not valid.any():
                            continue
                        clean_inliers = valid & ~c.impulse & ~c.clipped
                        error = (sigma.square() - c.variance)[clean_inliers]
                        row = dict(scene=scene, task=task, seed=seed, estimator=estimator, region=region,
                                   observed_count=int(valid.sum()), fit_support_pixels=int(support.sum()),
                                   preclip_inlier_count=error.numel(), true_a=c.shot_gain, estimated_a=gain,
                                   true_b=c.read_variance, estimated_b=read,
                                   variance_map_mae=float(error.abs().mean()) if error.numel() else None,
                                   clip_count=int((valid & c.clipped).sum()))
                        if estimator == "road":
                            row.update(road_fraction=fraction, exceeds_blur_road_threshold=fraction > 0.012,
                                       tp=int((valid & detected & c.impulse).sum()),
                                       fp=int((valid & detected & ~c.impulse).sum()),
                                       tn=int((valid & ~detected & ~c.impulse).sum()),
                                       fn=int((valid & ~detected & c.impulse).sum()))
                        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    rows = list(records())
    columns = list(dict.fromkeys(key for row in rows for key in row))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} image/regime/seed/estimator/region records using Torch {torch.__version__}")


if __name__ == "__main__":
    main()
