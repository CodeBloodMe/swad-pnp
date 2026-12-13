"""Validate paired solver experiments and compare the two clipping policies."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median, mean


def summarize(path, expected):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    paired = defaultdict(dict)
    for row in rows:
        case = paired[row["image"], row["task"], row["seed"]]
        key = row["solver"], row["policy"]
        if key in case:
            raise ValueError(f"Duplicate result {key}")
        case[key] = row
    if len(paired) != expected * 3 or len(rows) != expected * 32:
        raise ValueError("Incomplete development grid")
    effects = defaultdict(list)
    budget = defaultdict(list)
    for (_, task, _), case in paired.items():
        if len({r["input_sha256"] for r in case.values()}) != 1:
            raise ValueError("Mismatched observation hashes in a pair")
        gaussian = task == "motion_gaussian"
        reference = "fft" if gaussian else "pcg_100"
        for (solver, policy), row in case.items():
            psnr = float(row["psnr"])
            effects[task, solver, policy].append(psnr - float(case[reference, policy]["psnr"]))
            if policy != "display":
                continue
            effects[task, solver, "extended_minus_display"].append(
                float(case[solver, "extended"]["psnr"]) - psnr)
            reference_row = case[reference, policy]
            best = float(reference_row["objective"])
            gap = (float(row["objective"]) - best) / best if row["fidelity"] == reference_row["fidelity"] else None
            if solver == "pcg_3_mask_only":
                for bound in ("display", "extended"):
                    effects[task, solver, f"{bound}_vs_posterior"].append(
                        float(case[solver, bound]["psnr"]) - float(case["pcg_3", bound]["psnr"]))
            budget[task, solver].append((float(row["relative_residual"]),
                                         gap,
                                         float(row["solver_ms"]), float(row["ssim"]),
                                         max(float(row["solver_peak_bytes"] or 0),
                                             float(row["prior_peak_bytes"] or 0))))
    return [dict(task=task, solver=solver, draws=len(values),
                 median_relative_residual=median(row[0] for row in values),
                 median_relative_objective_gap=median(row[1] for row in values) if values[0][1] is not None else None,
                 median_solver_ms=median(row[2] for row in values),
                 mean_display_ssim=mean(row[3] for row in values),
                 max_gpu_allocated_mib=(max(row[4] for row in values) / 2**20) or None,
                 mean_display_psnr_delta=mean(effects[task, solver, "display"]),
                 mean_extended_psnr_delta=mean(effects[task, solver, "extended"]),
                 mean_clip_policy_delta=mean(effects[task, solver, "extended_minus_display"]),
                 mean_extended_mask_minus_posterior=mean(effects[task, solver, "extended_vs_posterior"])
                 if solver == "pcg_3_mask_only" else None)
            for (task, solver), values in budget.items()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected", type=int, default=10, help="Number of draws per condition")
    args = parser.parse_args()
    results = summarize(args.raw, args.expected)
    with args.output.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"Validated {len(results)} condition-by-solver groups")
