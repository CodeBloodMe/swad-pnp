"""Verify the full matched grid and report paired effects over photos."""
import argparse
import csv
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

METHODS = ("hqs", "swad")
POLICIES = ("display", "extended")
TASKS = {"motion_gaussian", "motion_salt", "motion_uniform"}
COMPARISONS = {
    "swad_minus_hqs_display": (("swad", "display"), ("hqs", "display")),
    "swad_minus_hqs_extended": (("swad", "extended"), ("hqs", "extended")),
    "mismatched_bounds_gap": (("swad", "extended"), ("hqs", "display")),
    "hqs_extended_minus_display": (("hqs", "extended"), ("hqs", "display")),
    "swad_extended_minus_display": (("swad", "extended"), ("swad", "display")),
}


def interval(per_photo):
    values = [mean(draws) for draws in per_photo.values()]
    rng = random.Random(54821)
    boot = sorted(mean(rng.choices(values, k=len(values))) for _ in range(10000))
    return mean(values), boot[250], boot[9749]


def read_grid(path):
    cases = defaultdict(dict)
    variants = {(method, policy) for method in METHODS for policy in POLICIES}
    with path.open() as f:
        for row in csv.DictReader(f):
            case = cases[row["image"], row["task"], row["seed"]]
            key = row["method"], row["policy"]
            if key in case or key not in variants or row["prior_calls"] != "4":
                raise ValueError(f"Unexpected variant or call budget in {row}")
            for metric in ("psnr_step1", "psnr_step2", "psnr", "ssim", "total_ms"):
                if not math.isfinite(float(row[metric])):
                    raise ValueError(f"Nonfinite metric {metric}")
            case[key] = row
    if len(cases) != 30 or {task for _, task, _ in cases} != TASKS:
        raise ValueError("Expected 30 cases across all three tasks")
    for case in cases.values():
        if set(case) != variants or len({r["input_sha256"] for r in case.values()}) != 1:
            raise ValueError("Missing or unpaired continuation")
    if len({next(iter(case.values()))["input_sha256"] for case in cases.values()}) != 30:
        raise ValueError("Expected 30 distinct observations")
    errors = [float(r["reference_step1_abs_error"]) for case in cases.values()
              for r in case.values() if r["reference_step1_abs_error"] != ""]
    if len(errors) != 60 or max(errors) > 1e-3:
        raise ValueError("First update did not reproduce on the required 60 paths")
    print(f"Verified 120 rows, 30 observation hashes and 60 first updates. Max error {max(errors):.6g} dB.")
    return cases


def summarize(cases):
    for task in sorted(TASKS):
        draws = [(photo, case) for (photo, name, _), case in cases.items() if name == task]
        photos = {photo for photo, _ in draws}
        if len(photos) != 5 or any(sum(p == photo for p, _ in draws) != 2 for photo in photos):
            raise ValueError(f"Missing pairs for {task}")
        for stage in ("psnr_step1", "psnr_step2", "psnr", "ssim"):
            for contrast, (a, b) in COMPARISONS.items():
                paired = defaultdict(list)
                for photo, case in draws:
                    paired[photo].append(float(case[a][stage]) - float(case[b][stage]))
                average, lo, hi = interval(paired)
                yield dict(task=task, metric=stage, comparison=contrast, mean=average, lo=lo, hi=hi,
                           photos=len(photos), draws=len(draws))
        for a in sorted(draws[0][1]):
            for metric in ("psnr", "ssim", "total_ms"):
                values = [float(case[a][metric]) for _, case in draws]
                value = median(values) if metric == "total_ms" else mean(values)
                yield dict(task=task, metric=metric, comparison="_".join(a), mean=value, lo=None, hi=None,
                           photos=len(photos), draws=len(draws))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = list(summarize(read_grid(args.raw)))
    with args.output.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    for row in summary:
        if row["metric"] == "psnr" and row["lo"] is not None:
            print(f"{row['task']:16} {row['comparison']:28} "
                  f"{row['mean']:+.4f} [{row['lo']:+.4f}, {row['hi']:+.4f}]")
