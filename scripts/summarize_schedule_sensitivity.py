"""Summarize paired schedule effects and apply the recorded selection rule."""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

from summarize_continuation_fairness import interval

SCHEDULES = (("annealed", "annealed"), ("flat", "annealed"), ("annealed", "flat"), ("flat", "flat"))
METHODS = ("hqs", "swad")
METRICS = ("psnr_step1", "psnr_step2", "psnr", "ssim")
HASHED_CODE = (
    "scripts/run_schedule_sensitivity.py", "scripts/summarize_schedule_sensitivity.py",
    "scripts/run_censored_benchmark.py", "scripts/run_activation_benchmark.py", "scripts/run_solver_fairness.py",
    "scripts/summarize_continuation_fairness.py",
    "src/swad_pnp/continuation.py", "src/swad_pnp/censored.py",
    "src/swad_pnp/censored_numerics.py", "src/swad_pnp/degradations.py",
    "src/swad_pnp/drunet.py", "src/swad_pnp/estimator.py", "src/swad_pnp/metrics.py",
    "src/swad_pnp/simulation.py",
)


def verify_grid(path):
    records = defaultdict(dict)
    with path.open() as f:
        for row in csv.DictReader(f):
            case = records[row["image"], row["task"], row["seed"]]
            branch = (row["method"], row["denoiser"], row["penalty"])
            if (branch in case or row["prior_calls"] != "4"
                    or any(not math.isfinite(float(row[k])) for k in METRICS)):
                raise ValueError(f"Unexpected schedule row: {row}")
            case[branch] = row
    if len(records) != 30:
        raise ValueError("Expected 30 paired observations")
    expected = {(method, *schedule) for method in METHODS for schedule in SCHEDULES}
    sources = defaultdict(int)
    for case in records.values():
        if set(case) != expected or len({r["input_sha256"] for r in case.values()}) != 1:
            raise ValueError("Missing or unpaired branches")
        for branch, row in case.items():
            sources[row["source"]] += 1
            if row["source"] == "archive" and branch[1:] != SCHEDULES[0]:
                raise ValueError("Only the annealed control may come from the archive")
    if dict(sources) != {"measured": 186, "archive": 54}:
        raise ValueError(f"Unexpected mix of measured and archived paths: {sources}")
    if len({next(iter(case.values()))["input_sha256"] for case in records.values()}) != 30:
        raise ValueError("Expected 30 distinct inputs")
    return records


def contrasts_for(method):
    a, d, p, b = [(method, *pair) for pair in SCHEDULES]
    return {
        "flat_denoiser_only": ((d, 1), (a, -1)),
        "flat_penalty_only": ((p, 1), (a, -1)),
        "both_flat": ((b, 1), (a, -1)),
        "interaction": ((b, 1), (d, -1), (p, -1), (a, 1)),
    }


def summarize(records):
    for task in sorted({task for _, task, _ in records}):
        draws = [(photo, case) for (photo, name, _), case in records.items() if name == task]
        photos = {photo for photo, _ in draws}
        if len(photos) != 5 or any(sum(p == photo for p, _ in draws) != 2 for photo in photos):
            raise ValueError(f"Expected two draws per development photograph for {task}")
        for method in METHODS:
            for metric in METRICS:
                for label, terms in contrasts_for(method).items():
                    by_photo = defaultdict(list)
                    for photo, case in draws:
                        delta = sum(sign * float(case[branch][metric]) for branch, sign in terms)
                        by_photo[photo].append(delta)
                    avg, lo, hi = interval(by_photo)
                    yield dict(task=task, method=method, metric=metric, contrast=label,
                               mean=avg, lo=lo, hi=hi, photos=len(photos), draws=len(draws))


def select(rows, protocol):
    settings = protocol["selection_rule"]
    candidates = [dict(denoiser="annealed", penalty="annealed", mean_gain_db=0.,
                       worst_cell_gain_db=0., eligible=True)]
    for contrast, (denoiser, penalty) in zip(("flat_denoiser_only", "flat_penalty_only", "both_flat"),
                                          SCHEDULES[1:], strict=True):
        values = [row["mean"] for row in rows if row["metric"] == "psnr" and row["contrast"] == contrast]
        if len(values) != 6:
            raise ValueError("Selection requires the six equally weighted method-condition cells")
        avg, worst = mean(values), min(values)
        candidates.append(dict(denoiser=denoiser, penalty=penalty, mean_gain_db=avg,
                               worst_cell_gain_db=worst,
                               eligible=avg >= settings["minimum_mean_gain_db"]
                               and worst >= -settings["maximum_method_condition_loss_db"]))
    eligible = [row for row in candidates if row["eligible"]]
    best = min(eligible, key=lambda row: (-row["mean_gain_db"],
               (row["denoiser"] == "flat") + (row["penalty"] == "flat"), row["denoiser"], row["penalty"]))
    return best, candidates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("protocol", type=Path)
    parser.add_argument("summary", type=Path)
    parser.add_argument("freeze", type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    rows = list(summarize(verify_grid(args.raw)))
    selection, candidates = select(rows, protocol)
    with args.summary.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    old_freeze = json.loads(Path("submission/freeze.json").read_text(encoding="utf-8-sig"))
    manifest = dict(protocol=protocol, selected=selection, candidates=candidates,
                    checkpoint_sha256=old_freeze["checkpoint"],
                    source_sha256={path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in HASHED_CODE},
                    evidence_sha256={path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
                                     for path in (args.protocol.as_posix(), args.raw.as_posix(),
                                                  args.summary.as_posix(),
                                                  "phase3_activation/continuation_fairness_development.csv")})
    with args.freeze.open("x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    for r in rows:
        if r["metric"] == "psnr":
            print(f"{r['task']:16} {r['method']:5} {r['contrast']:20} "
                  f"{r['mean']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}]")
    print(json.dumps(dict(selected=selection, candidates=candidates), indent=2))
