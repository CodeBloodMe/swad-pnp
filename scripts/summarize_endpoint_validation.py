"""Aggregate over corruption draws within photos before paired resampling."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def paired_interval(values):
    samples = np.asarray(values)
    rng = np.random.default_rng(92831)
    means = rng.choice(samples, size=(10_000, len(samples))).mean(1)
    lo, hi = np.quantile(means, [.025, .975])
    return dict(photos=len(samples), mean=mean(values), lo=float(lo), hi=float(hi),
                positive_photos=sum(v > 0 for v in values))


def by_photo(values):
    return [mean(entries) for entries in values.values()]


def report(directory):
    rows = read(directory / "classification.csv")
    provenance = read(directory / "provenance.csv")
    cases = {(r["image"], r["task"], r["seed"]) for r in provenance}
    assert (len(cases), len(provenance), len({r["input_sha256"] for r in provenance})) == (360, 360, 360)
    assert {(r["image"], r["task"], r["seed"]) for r in rows} == cases and len(rows) == 360 * 12
    if len({(r["image"], r["task"], r["seed"], r["method"], r["support"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate classification record")
    group = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for field in ("auc", "average_precision", "brier", "precision", "recall", "f1"):
            if r[field]:
                group[r["task"], r["support"], r["method"], field][r["image"]].append(float(r[field]))
    for (task, support, method, metric), values in group.items():
        yield dict(kind="classification", task=task, support=support, method=method,
                   metric=metric, **paired_interval(by_photo(values)))

    pairs = defaultdict(dict)
    for r in rows:
        pairs[r["image"], r["task"], r["seed"], r["support"]][r["method"]] = r
    paired = defaultdict(lambda: defaultdict(list))
    for (image, task, _, support), methods in pairs.items():
        for metric in ("auc", "average_precision", "brier"):
            a, b = [methods[m][metric] for m in ("posterior", "residual")]
            if a and b:
                paired[task, support, metric][image].append(float(a) - float(b))
    for (task, support, metric), values in paired.items():
        yield dict(kind="classification_difference", task=task, support=support,
                   method="posterior_minus_residual", metric=metric, **paired_interval(by_photo(values)))

    rows = read(directory / "restoration.csv")
    assert {(r["image"], r["task"], r["seed"]) for r in rows} == cases and len(rows) == 360 * 30
    pairs = defaultdict(dict)
    for r in rows:
        if r["mse"]:
            key = tuple(r[k] for k in ("image", "task", "seed", "stage", "space", "region"))
            pairs[key][r["method"]] = float(r["mse"])
    errors = defaultdict(lambda: defaultdict(list))
    for (image, task, _, stage, space, support), pair in pairs.items():
        if pair["raw_target"] > 0 and pair["latent_target"] > 0:
            change = 10 * np.log10(pair["raw_target"] / pair["latent_target"])
            errors[task, stage, space, support][image].append(float(change))
    for (task, stage, space, support), values in errors.items():
        yield dict(kind="restoration_difference", task=task, support=f"{space}_{support}",
                   method=stage, metric="mse_gain_db", **paired_interval(by_photo(values)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    results = list(report(args.directory))
    with (args.directory / "summary.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    for row in results:
        if ((row["kind"] == "restoration_difference" and row["support"] == "measurement_clipped") or
            (row["kind"] == "classification_difference" and row["support"] == "endpoint")):
            print(row["task"], row["support"], row["method"], row["metric"],
                  *(f"{row[k]:.5f}" for k in ("mean", "lo", "hi")))
