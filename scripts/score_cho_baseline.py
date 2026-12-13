"""Score author-example output and the paired Cho development paths."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import numpy as np
from PIL import Image
from scipy.io import loadmat
import torch

from summarize_continuation_fairness import interval
from swad_pnp.degradations import BlurOperator
from swad_pnp.metrics import compute_psnr, compute_ssim


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rgb(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGB"), dtype=np.float32) / 255


def tensor(array):
    return torch.as_tensor(np.ascontiguousarray(array), dtype=torch.float32).permute(2, 0, 1)[None]


def score_example(directory, result, output):
    example = directory / "examples" / "1_city_night_view_synthetic"
    result = loadmat(result)
    estimate = result["estimate"].clip(0, 1)
    stored = rgb(example / "deblurred_outlier_5_0.003.png")
    target = tensor(rgb(example / "ground_truth.png"))
    pred = tensor(estimate)
    data = dict(psnr_reproduced=compute_psnr(pred, target),
                psnr_author_png=compute_psnr(tensor(stored), target),
                ssim_reproduced=compute_ssim(pred, target),
                ssim_author_png=compute_ssim(tensor(stored), target),
                mean_absolute_error_vs_author_png=float(np.abs(estimate - stored).mean()),
                within_one_8bit_code=float(np.mean(np.abs(estimate - stored) <= 1 / 255)),
                psnr_vs_author_png=compute_psnr(pred, tensor(stored)),
                solver_seconds=float(result["seconds"].item()))
    with output.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(json.dumps(data))


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def score_development(cases, results, archive, output, summary):
    rows = []
    baselines = {(r["image"], r["task"], r["seed"], r["method"]): r
                 for r in read(archive) if r["policy"] == "display"}
    gains = defaultdict(lambda: defaultdict(list))
    times = defaultdict(list)
    for case in read(cases / "cases.csv"):
        key = case["image"], case["task"], case["seed"]
        original = loadmat(cases / f"{case['case']}.mat")
        digest = hashlib.sha256(original["blurred"].transpose(2, 0, 1).tobytes() +
                                original["observed"].astype(bool).tobytes()).hexdigest()
        if digest != case["input_sha256"]:
            raise ValueError(f"Exported observation or mask changed: {key}")
        target = tensor(original["clean"])
        for method in ("released", "periodic_mask"):
            if method == "released" and case["missing"] == "1":
                continue
            result = loadmat(results / f"{method}_{case['case']}.mat")
            estimate = tensor(result["estimate"])
            if estimate.shape != target.shape or not torch.isfinite(estimate).all():
                raise ValueError(f"Invalid reconstruction: {method}, {key}")
            psnr, ssim = compute_psnr(estimate, target), compute_ssim(estimate, target)
            seconds = float(result["seconds"].item())
            if not np.isfinite(seconds) or seconds <= 0:
                raise ValueError(f"Invalid solver time: {method}, {key}")
            rows.append(dict(case, method=method, psnr=psnr, ssim=ssim, solver_seconds=seconds))
            times[case["task"], method].append(seconds)
            for control in ("hqs", "swad"):
                matched = baselines[*key, control]
                if case["input_sha256"] != matched["input_sha256"]:
                    raise ValueError(f"Unpaired input: {key}")
                for metric, score in (("psnr", psnr), ("ssim", ssim)):
                    gains[case["task"], method, control, metric][case["image"]].append(
                        float(matched[metric]) - score)
    if len(rows) != 40:
        raise ValueError("Expected 30 mask-aware and 10 released paths")
    write_csv(output, rows)
    summaries = []
    for (task, method, control, metric), photos in gains.items():
        avg, lo, hi = interval(photos)
        group = [r[metric] for r in rows if r["task"] == task and r["method"] == method]
        summaries.append(dict(task=task, cho_method=method, control=control, metric=metric,
                              cho_mean=mean(group), control_minus_cho=avg, lo=lo, hi=hi,
                              median_cho_solver_seconds=median(times[task, method]),
                              photos=len(photos), draws=len(group)))
    write_csv(summary, summaries)
    for r in summaries:
        if r["metric"] == "psnr":
            print(f"{r['task']} {r['cho_method']} Cho {r['cho_mean']:.4f} "
                  f"{r['control']}-Cho {r['control_minus_cho']:+.4f} "
                  f"[{r['lo']:+.4f}, {r['hi']:+.4f}] "
                  f"median {r['median_cho_solver_seconds']:.3f}s")


def score_strength(cases, results, initial, output):
    anchors = {r["case"]: r for r in read(initial)
               if r["image"] == "4" and r["seed"] == "541233" and r["method"] == "periodic_mask"}
    rows = []
    kernel_data = loadmat(cases / "04_motion_gaussian_541233.mat")
    x = tensor(kernel_data["clean"])
    op = BlurOperator(torch.as_tensor(kernel_data["psf"], dtype=x.dtype), *x.shape[-2:], x.device)
    difference = op.forward(x) - tensor(loadmat(results / "kernel_check.mat")["forward_image"])
    forward_error = float(difference.abs().max())
    if forward_error > 2e-6:
        raise ValueError(f"Different circular PSF conventions: {forward_error}")
    for option in sorted(results.glob("reg_*.mat")):
        case = option.stem.split("_", 2)[2]
        expected = anchors[case]
        c = loadmat(cases / f"{case}.mat")
        result = loadmat(option)
        prediction, target = tensor(result["estimate"]), tensor(c["clean"])
        score = compute_psnr(prediction, target)
        rows.append(dict(case=case, input_sha256=expected["input_sha256"],
                         regularization=float(result["regularization"].item()), psnr=score,
                         ssim=compute_ssim(prediction, target),
                         psnr_difference_vs_003=score - float(expected["psnr"]),
                         solver_seconds=float(result["seconds"].item()),
                         forward_parity_max_abs_error=forward_error))
    if len(rows) != 12 or len({(row["case"], row["regularization"]) for row in rows}) != 12:
        raise ValueError("Expected 12 distinct strength probe paths")
    write_csv(output, rows)
    print(f"Circular forward operator difference {forward_error:.3g}")
    for row in rows:
        print(row["case"], row["regularization"], round(row["psnr"], 3),
              round(row["psnr_difference_vs_003"], 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="mode", required=True)
    example = mode.add_parser("example")
    for arg in ("directory", "result", "output"):
        example.add_argument(arg, type=Path)
    development = mode.add_parser("development")
    for arg in ("cases", "results", "archive", "output", "summary"):
        development.add_argument(arg, type=Path)
    strength = mode.add_parser("strength")
    for arg in ("cases", "results", "initial", "output"):
        strength.add_argument(arg, type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.mode == "example":
        score_example(args.directory, args.result, args.output)
    elif args.mode == "development":
        score_development(args.cases, args.results, args.archive, args.output, args.summary)
    else:
        score_strength(args.cases, args.results, args.initial, args.output)
