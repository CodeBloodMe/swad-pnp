"""Summarize the complete matched McMaster weighting screen by scene."""
import argparse
import csv
from pathlib import Path

import numpy as np


SCENES = {1, 2, 4, 5, 7, 8, 10, 12}
SEEDS = {17, 43, 71}
METHODS = ("hqs", "road_then_hqs", "hard", "huber", "cauchy", "tukey", "soft")
TASKS = ("gaussian", "shot_read_sp", "shot_read_rand")


def summarize(rows):
    expected = {(task, scene, seed, method) for task in TASKS for scene in SCENES
                for seed in SEEDS for method in METHODS}
    cells = {}
    hashes = {}
    for r in rows:
        pair = r["task"], int(r["image_id"]), int(r["seed"])
        key = (*pair, r["method"])
        if key in cells or r["prior_calls"] != "4":
            raise ValueError(f"Duplicate evaluation or unexpected prior budget: {key}")
        if hashes.setdefault(pair, r["input_sha256"]) != r["input_sha256"]:
            raise ValueError(f"Input mismatch: {pair}")
        cells[key] = (float(r["psnr"]), float(r["ssim"]))
    if set(cells) != expected:
        raise ValueError(f"Expected {len(expected)} rows, got {len(cells)}")
    rng = np.random.default_rng(65)
    indices = rng.integers(len(SCENES), size=(9999, len(SCENES)))

    def scene_metrics(task, method):
        return np.array([[cells[task, scene, seed, method] for seed in sorted(SEEDS)]
                         for scene in sorted(SCENES)]).mean(axis=1)

    for task in TASKS:
        hqs = scene_metrics(task, "hqs")
        repaired = scene_metrics(task, "road_then_hqs")
        for m in METHODS:
            scores = scene_metrics(task, m)
            delta = scores[:, 0] - repaired[:, 0]
            lo, hi = np.quantile(delta[indices].mean(axis=1), (0.025, 0.975))
            yield dict(task=task, method=m, images=len(SCENES), seeds=len(SEEDS),
                       mean_psnr=float(scores[:, 0].mean()), mean_ssim=float(scores[:, 1].mean()),
                       delta_psnr_vs_hqs=float((scores[:, 0] - hqs[:, 0]).mean()),
                       delta_psnr_vs_road_hqs=float(delta.mean()), road_delta_ci_low=float(lo),
                       road_delta_ci_high=float(hi))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    with args.raw.open(encoding="utf-8", newline="") as source:
        summary = list(summarize(csv.DictReader(source)))
    with args.summary.open("x", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"Verified input pairing and generated {len(summary)} regime-method summaries.")


if __name__ == "__main__":
    main()
