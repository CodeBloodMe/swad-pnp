"""Validate all pairs and generate photo-bootstrap estimates and LaTeX tables."""
import argparse
import csv
import random
from pathlib import Path
from statistics import mean, median

METHODS = ("hqs", "road", "irls", "weighted", "no_latent", "no_replacement", "censored")
LABELS = {
    "gaussian": "Gaussian", "shot_read": "Shot + read", "salt": "Salt/pepper",
    "uniform": "Uniform", "motion_gaussian": "Motion + Gaussian",
    "motion_salt": "Masked motion + salt/pepper", "motion_uniform": "Masked motion + uniform",
}


def load(path, expected):
    with path.open() as f:
        records = list(csv.DictReader(f))
    pairs = {}
    for r in records:
        methods = pairs.setdefault((int(r["image"]), r["task"]), {})
        if r["method"] in methods:
            raise ValueError("Duplicate pair")
        methods[r["method"]] = r
    ids = sorted({i for i, _ in pairs})
    if len(ids) != expected or set(pairs) != {(i, t) for i in ids for t in LABELS}:
        raise ValueError("Incomplete photo-by-condition grid")
    for key, rows in pairs.items():
        if set(rows) != set(METHODS) or len({r["input_sha256"] for r in rows.values()}) != 1:
            raise ValueError(f"Unpaired record {key}")
    return pairs, ids


def interval(values):
    rng = random.Random(217)
    draws = sorted(mean(rng.choices(values, k=len(values))) for _ in range(10000))
    return draws[250], draws[9749]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--expected", type=int, default=24)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    pairs, ids = load(args.raw, args.expected)

    def values(task, method, metric):
        return [float(pairs[i, task][method][metric]) for i in ids]

    fields = ("task", "method", "psnr", "ssim", "median_ms", "gain_vs_road", "lo", "hi")
    summary = []
    tex = []
    for task, label in LABELS.items():
        row = [label]
        for method in METHODS:
            psnr = values(task, method, "psnr")
            delta = [a - b for a, b in zip(psnr, values(task, "road", "psnr"))]
            lo, hi = interval(delta)
            summary.append(dict(task=task, method=method, psnr=mean(psnr),
                                ssim=mean(values(task, method, "ssim")),
                                median_ms=median(values(task, method, "path_ms")),
                                gain_vs_road=mean(delta), lo=lo, hi=hi))
            row.append(f"{mean(psnr):.2f}")
        tex.append(" & ".join(row) + r" \\")
        print(row)

    for group, tasks in (("all", list(LABELS)), ("impulse", ("salt", "uniform", "motion_salt", "motion_uniform"))):
        for baseline in METHODS[:-1]:
            by_image = [mean(float(pairs[i, task]["censored"]["psnr"]) -
                             float(pairs[i, task][baseline]["psnr"]) for task in tasks) for i in ids]
            print(group, baseline, f"{mean(by_image):.4f}", interval(by_image))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        with (args.out / "summary.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(summary)
        (args.out / "benchmark_rows.tex").write_text("\n".join(tex) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
