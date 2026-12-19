"""Inventory upper saturation and black-level range in every SIDD RAW block."""
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/SIDD-CC"


def read(kind):
    path = DATA / f"Benchmark{kind}BlocksRaw.mat"
    resume = path.with_suffix(".mat.resume")
    if resume.is_file() and resume.stat().st_size == 243269824:
        path = resume
    return loadmat(path, variable_names=["data"])["data"]


def main():
    y, x = read("Noisy"), read("Gt")
    assert y.shape == x.shape == (29, 32, 256, 256)
    metrics = {
        "noisy_upper": np.mean(y >= 1, axis=(2, 3)),
        "noisy_negative": np.mean(y < 0, axis=(2, 3)),
        "truth_upper": np.mean(x >= 1, axis=(2, 3)),
        "truth_negative": np.mean(x < 0, axis=(2, 3)),
    }
    rows = [dict(entry=e, block=b, **{key: float(v[e, b])
                                      for key, v in metrics.items()})
            for e in range(29) for b in range(32)]
    summary = dict(n_blocks=len(rows),
                   noisy_upper_ge_1pct=sum(r["noisy_upper"] >= .01 for r in rows),
                   noisy_upper_positive=sum(r["noisy_upper"] > 0 for r in rows),
                   truth_upper_ge_1pct=sum(r["truth_upper"] >= .01 for r in rows),
                   noisy_negative_ge_1pct=sum(r["noisy_negative"] >= .01 for r in rows),
                   top_upper=sorted(rows, key=lambda r: -r["noisy_upper"])[:20],
                   rows=rows)
    path = ROOT / "ia_pnp/real_raw_endpoint_scan.json"
    path.write_text(json.dumps(summary, indent=2) + "\n")
    print({key: value for key, value in summary.items() if key not in ("rows", "top_upper")})
    print(summary["top_upper"][:10])


if __name__ == "__main__":
    main()
