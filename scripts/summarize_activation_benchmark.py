"""Validate record completeness and summarize the activation and transfer runs."""
import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path

import numpy as np


def records(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_and_index(rows, scenarios, crops, seeds, names, field):
    expected = {(task[0], str(image), str(seed), name) for task in scenarios
                for image in crops for seed in seeds for name in names}
    indexed, hashes = {}, {}
    for row in rows:
        pair = row["task"], row["image_id"], row["seed"]
        key = (*pair, row[field])
        if row["prior_calls"] != "4" or key in indexed:
            raise ValueError(f"Unexpected call count or duplicate: {key}")
        if hashes.setdefault(pair, row["input_sha256"]) != row["input_sha256"]:
            raise ValueError(f"Methods received different observations: {pair}")
        indexed[key] = row
    if set(indexed) != expected:
        raise ValueError(f"Wrong evaluation grid: expected {len(expected)} unique rows, found {len(indexed)}")
    return indexed


def verify_routing(branches, policies, frozen, blur):
    for key, row in policies.items():
        task, crop, seed, policy = key
        actual = row["branch"]
        alt = "road_admm" if policy.endswith("admm") else ("road_pcg" if blur else "road_hqs")
        family = frozen["family"]
        if policy.startswith("always"):
            should_fire = True
        elif policy.startswith("blind"):
            should_fire = family != "never" and float(row[family] or 0) > frozen["threshold"]
        elif policy == "legacy_gate":
            should_fire = (float(row["road"]) > (0.012 if blur else 0.006)
                           or float(row["raw_kurtosis"] or 0) > (4.2 if blur else 3.8))
        elif policy == "type_oracle":
            should_fire = row["impulse_present"] == "True"
        else:
            should_fire = False
        if actual != (alt if should_fire else "hqs") or should_fire != (row["activated"] == "True"):
            raise ValueError(f"Incorrect activation or branch: {key}")
        used = branches[task, crop, seed, actual]
        for field in ("psnr", "ssim", "branch_ms", "input_sha256", "parent_scene", "split_iterations", "split_cap_hits"):
            if row[field] != used[field]:
                raise ValueError(f"Policy {key} did not preserve branch data: {field}")


def parent_means(rows, value):
    grouped = defaultdict(list)
    for row in rows:
        grouped[int(row["parent_scene"])].append(value(row))
    return np.array([np.mean(grouped[k]) for k in sorted(grouped)])


def bootstrap(x):
    rng = np.random.default_rng(302)
    sampled = rng.integers(x.size, size=(9999, x.size))
    return np.quantile(x[sampled].mean(axis=1), (0.025, 0.975))


def policy_summary(data, suite):
    for task in sorted({k[0] for k in data}):
        for policy in sorted({k[-1] for k in data}):
            rows = [r for k, r in data.items() if k[0] == task and k[-1] == policy]

            def difference(row, baseline):
                return float(row["psnr"]) - float(data[task, row["image_id"], row["seed"], baseline]["psnr"])

            psnr = parent_means(rows, lambda r: float(r["psnr"]))
            delta = parent_means(rows, lambda r: difference(r, "hqs"))
            repair = parent_means(rows, lambda r: difference(r, "always_road"))
            lo, hi = bootstrap(delta)
            road_lo, road_hi = bootstrap(repair)
            yield dict(suite=suite, task=task, policy=policy, parent_count=psnr.size,
                       crop_count=len({r["image_id"] for r in rows}), measurements=len(rows),
                       psnr=psnr.mean(), ssim=parent_means(rows, lambda r: float(r["ssim"])).mean(),
                       delta_vs_hqs=delta.mean(), hqs_ci_low=lo, hqs_ci_high=hi,
                       delta_vs_always_road=repair.mean(), road_ci_low=road_lo, road_ci_high=road_hi,
                       activated=sum(r["activated"] == "True" for r in rows),
                       parent_weighted_activation_rate=parent_means(rows, lambda r: r["activated"] == "True").mean(),
                       parent_weighted_ms=parent_means(rows, lambda r: float(r["measured_path_ms"])).mean())


def solver_summary(data):
    for task in sorted({k[0] for k in data}):
        admm = [r for (t, _, _, name), r in data.items() if t == task and name == "always_road_admm"]

        def difference(row, field):
            pcg = data[task, row["image_id"], row["seed"], "always_road"]
            return float(row[field]) - float(pcg[field])

        psnr = parent_means(admm, lambda r: difference(r, "psnr"))
        ms = parent_means(admm, lambda r: difference(r, "branch_ms"))
        lo, hi = bootstrap(psnr)
        yield dict(task=task, parent_count=psnr.size, comparisons=len(admm), admm_minus_pcg_psnr=psnr.mean(),
                   psnr_ci_low=lo, psnr_ci_high=hi, admm_minus_pcg_branch_ms=ms.mean(),
                   admm_cap_hits=sum(int(r["split_cap_hits"]) for r in admm), admm_subproblems=3*len(admm))


def outlier_summary(data, suite):
    for task in sorted({k[0] for k in data}):
        rows = [r for k, r in data.items() if k[0] == task and k[-1] == "hqs"]
        for region in ("smooth", "texture"):
            tp, fp, tn, fn = [sum(int(r[f"{region}_{kind}"]) for r in rows) for kind in ("tp", "fp", "tn", "fn")]
            yield dict(suite=suite, task=task, region=region, tp=tp, fp=fp, tn=tn, fn=fn,
                       precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None,
                       f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                       false_positive_rate=fp/(fp+tn) if fp+tn else None,
                       false_negative_rate=fn/(fn+tp) if fn+tp else None)


def write(path, rows):
    rows = list(rows)
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run
    frozen = json.loads((run / "frozen_rule.json").read_text())
    parent = {crop: p for p, group in enumerate(frozen["parent_groups"], 1) for crop in group}
    if {parent[i] for i in frozen["development"]} & {parent[i] for i in frozen["reserved"]}:
        raise ValueError("Parent-scene overlap.")
    base_policies = ("hqs", "always_road", "blind", "legacy_gate", "type_oracle")
    summaries, outliers = [], []
    check_and_index(records(run / "development_branches.csv"), frozen["denoising_tasks"],
                    frozen["development"], frozen["seeds"], ("hqs", "road_hqs"), "branch")
    for suite, blur in (("validation", False), ("transfer", True)):
        tasks = frozen["transfer_tasks" if blur else "denoising_tasks"]
        names = base_policies + ("always_road_admm", "blind_admm") if blur else base_policies
        branches = ("hqs", "road_pcg", "road_admm") if blur else ("hqs", "road_hqs")
        raw_branches, raw_policies = [records(run / f"{suite}_{name}.csv") for name in ("branches", "policies")]
        if any(parent[int(r["image_id"])] != int(r["parent_scene"]) for r in raw_branches + raw_policies):
            raise ValueError("Unexpected crop-to-parent mapping.")
        indexed = check_and_index(raw_branches, tasks, frozen["reserved"], frozen["seeds"], branches, "branch")
        data = check_and_index(raw_policies, tasks, frozen["reserved"], frozen["seeds"], names, "policy")
        verify_routing(indexed, data, frozen["selected"]["rule"], blur)
        summaries.extend(policy_summary(data, suite))
        outliers.extend(outlier_summary(data, suite))
        if blur:
            solver = list(solver_summary(data))
    write(run / "policy_summary.csv", summaries)
    write(run / "road_detection_summary.csv", outliers)
    write(run / "solver_summary.csv", solver)
    print("Verified complete paired grids, four prior calls, scene disjointness and deterministic policy routing.")


if __name__ == "__main__":
    main()
