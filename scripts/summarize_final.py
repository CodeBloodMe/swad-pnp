"""Validate the frozen paired grid and generate statistics and manuscript inputs."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev

import numpy as np

from final_protocol import ABLATIONS, COMMON, PRIMARY, STRESS, sha

LABELS = {
    "gaussian": "Gaussian",
    "shot_read": "Shot + read",
    "salt": "Salt/pepper",
    "uniform": "Uniform",
    "motion_gaussian": "Motion + Gaussian",
    "motion_salt": "Masked motion + salt/pepper",
    "motion_uniform": "Masked motion + uniform",
    "motion_dual": "Masked motion + both replacements",
}


def load(directory, cfg):
    records = []
    seen = set()
    case_hashes = set()
    for path in sorted(directory.glob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not rows:
            raise ValueError(f"Empty case {path}")
        r = rows[0]
        cohort, index, seed, task = [r[k] for k in ("cohort", "image_index", "seed", "task")]
        key = cohort, index, seed, task
        cohort_index = list(cfg["images"]).index(cohort)
        is_diagnostic = index < 4 and seed == cfg["seeds"][0] + 10000 * cohort_index + index and task != STRESS[0]
        is_external = index < 4 and task in ("motion_gaussian", "motion_salt", "motion_uniform")
        expected = list(COMMON) + (list(ABLATIONS) if is_diagnostic else []) + (["cho", "cho_pnp"] if is_external else [])
        if key in seen or sorted(q["method"] for q in rows) != sorted(expected):
            raise ValueError(f"Duplicate or incomplete methods in {path}")
        expected_seeds = {base + 10000 * cohort_index + index for base in cfg["seeds"]}
        if seed not in expected_seeds or r["photo"] != Path(cfg["images"][cohort][index]["file"]).name:
            raise ValueError(f"Unplanned input in {path}")
        if len({q["input_sha256"] for q in rows}) != 1 or r["input_sha256"] in case_hashes:
            raise ValueError(f"Invalid observation pairing in {path}")
        for q in rows:
            if any(q[k] != r[k] for k in ("cohort", "image_index", "seed", "task")):
                raise ValueError(f"Crossed case in {path}")
            if q["prior_calls"] != (0 if q["method"] == "cho" else 4):
                raise ValueError("Unmatched denoiser budget")
            if any(not math.isfinite(q[k]) for k in ("psnr", "ssim", "seconds")):
                raise ValueError("Nonfinite result")
        case_hashes.add(r["input_sha256"])
        seen.add(key)
        records.extend(rows)
    if len(seen) != 864 or len(records) != 4344:
        raise ValueError(f"Expected 864 observations and 4344 scores, got {len(seen)}, {len(records)}")
    return records


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def photo_effect(by_case, opponent, metric, task_set, cohorts=None, index_cap=None):
    photos = defaultdict(list)
    for (cohort, index, task, _), methods in by_case.items():
        if (task in task_set and (cohorts is None or cohort in cohorts)
                and (index_cap is None or index < index_cap) and opponent in methods):
            photos[cohort, index].append(methods["swad"][metric] - methods[opponent][metric])
    return {p: mean(values) for p, values in photos.items()}


def describe(effects, rng_seed=809241):
    by_cohort = defaultdict(list)
    for (cohort, _), value in effects.items():
        by_cohort[cohort].append(value)
    rng = np.random.default_rng(rng_seed)
    samples = np.stack([rng.choice(values, (10000, len(values))).mean(axis=1)
                        for values in by_cohort.values()]).mean(axis=0)
    lo, hi = np.quantile(samples, [.025, .975])
    values = list(effects.values())
    return dict(photos=len(values), mean=mean(mean(v) for v in by_cohort.values()), lo=float(lo), hi=float(hi),
                median=median(values), std=stdev(values), p10=float(np.quantile(values, .1)),
                wins=sum(v > 0 for v in values), losses=sum(v < 0 for v in values))


def results(records, output):
    cases = defaultdict(dict)
    raw = defaultdict(list)
    for record in records:
        key = tuple(record[k] for k in ("cohort", "image_index", "task", "seed"))
        cases[key][record["method"]] = record
        raw[record["task"], record["method"]].append(record)
    metrics = []
    for (task, method), rows in raw.items():
        values = [r["psnr"] for r in rows]
        metrics.append(dict(task=task, method=method, draws=len(rows), psnr=mean(values),
                            psnr_median=median(values), psnr_std=stdev(values),
                            psnr_p10=float(np.quantile(values, .1)), ssim=mean(r["ssim"] for r in rows),
                            median_seconds=median(r["seconds"] for r in rows),
                            max_peak_bytes=max((r["gpu_peak_bytes"] or 0) for r in rows)))
    differences = []
    for task in LABELS:
        for method in ("hqs", "road", "irls", "cho", "cho_pnp", *ABLATIONS):
            for metric in ("psnr", "ssim"):
                e = photo_effect(cases, method, metric, (task,))
                if e:
                    differences.append(dict(task=task, comparison=method, metric=metric, **describe(e)))
    primary = describe(photo_effect(cases, "hqs", "psnr", PRIMARY))
    external = describe(photo_effect(cases, "cho", "psnr", ("motion_salt", "motion_uniform")))
    by_cohort = {cohort: describe(photo_effect(cases, "hqs", "psnr", PRIMARY, (cohort,)))
                 for cohort in sorted({r["cohort"] for r in records})}
    idx = {(r["task"], r["method"]): r for r in metrics}
    table = []
    for task, label in LABELS.items():
        row = [label, *(f"{idx[task, m]['psnr']:.2f}" for m in COMMON)]
        table.append(" & ".join(row) + r" \\")
    external_table = []
    for task in ("motion_gaussian", "motion_salt", "motion_uniform"):
        rows = {m: mean(case[m]["psnr"] for key, case in cases.items() if key[2] == task and "cho" in case)
                for m in ("hqs", "cho", "cho_pnp", "swad")}
        external_table.append(" & ".join([LABELS[task], *(f"{v:.2f}" for v in rows.values())]) + r" \\")
    ablated = {}
    for method in ABLATIONS:
        effects = photo_effect(cases, method, "psnr", PRIMARY)
        ablated[method] = describe(effects)
    score_summary = dict(primary=primary, external=external, by_cohort=by_cohort, ablations=ablated)
    write_csv(output / "expanded_raw.csv", records)
    write_csv(output / "expanded_metrics.csv", metrics)
    write_csv(output / "expanded_pairwise.csv", differences)
    (output / "expanded_inference.json").write_text(json.dumps(score_summary, indent=2), encoding="utf-8")
    (output / "benchmark_rows.tex").write_text("\n".join(table) + "\n", encoding="ascii")
    (output / "external_rows.tex").write_text("\n".join(external_table) + "\n", encoding="ascii")
    print(json.dumps(score_summary, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cases", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    config = json.loads(args.manifest.read_text(encoding="utf-8"))
    args.output.mkdir(exist_ok=True, parents=True)
    rows = load(args.cases, config)
    results(rows, args.output)
