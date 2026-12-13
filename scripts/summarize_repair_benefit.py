"""Compare the masked probe with a scalar fallback selected on development."""
import csv
from pathlib import Path
from statistics import mean

ROOT = Path("phase3_activation")


def read_split(split):
    with (ROOT / f"benefit_{split}.csv").open() as f:
        records = list(csv.DictReader(f))
    with (ROOT / "scene_disjoint" / f"{split}_branches.csv").open() as f:
        fractions = {r["input_sha256"]: float(r["road"]) for r in csv.DictReader(f)}
    for row in records:
        row["fraction"] = fractions[row["sha256"]]
    return records


def task_scores(rows, score):
    by_parent = {}
    for r in rows:
        by_parent.setdefault((r["task"], r["parent"]), []).append(score(r))
    by_task = {}
    for (task, _), values in by_parent.items():
        by_task.setdefault(task, []).append(mean(values))
    return {task: mean(values) for task, values in by_task.items()}


def cheap(row, threshold):
    use_road = row["reason"] == "kurtosis" or row["fraction"] > threshold
    return float(row["road"] if use_road else row["raw"])


def main():
    dev = read_split("development")
    thresholds = sorted({0., 1., *(r["fraction"] for r in dev)})
    # Optimize equal-task, equal-parent PSNR; ties favor fewer interventions.
    best = max(thresholds, key=lambda t: (mean(task_scores(dev, lambda r: cheap(r, t)).values()), t))
    print(f"Development-selected ROAD fraction threshold = {best:.9f}")
    for split in ("development", "validation"):
        rows = read_split(split)
        methods = {name: task_scores(rows, lambda r: float(r[name]))
                   for name in ("raw", "road", "frozen", "selected")}
        methods["cheap"] = task_scores(rows, lambda r: cheap(r, best))
        print(split, *methods)
        for task in methods["raw"]:
            print(task, *(f"{v[task]:.4f}" for v in methods.values()))
        print("equal-task mean", *(f"{mean(v.values()):.4f}" for v in methods.values()))


if __name__ == "__main__":
    main()
