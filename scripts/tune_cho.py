"""Verify the accelerated solver and tune only on McMaster development draws."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np
from scipy.io import loadmat
import torch

from swad_pnp.cho_baseline import cho_periodic
from swad_pnp.degradations import BlurOperator
from swad_pnp.metrics import compute_psnr, compute_ssim

REGULARIZERS = (.03, .10, .30)
SIGMA_FACTORS = (.8, 1., 1.25)


def load_case(path, device):
    case = loadmat(path)

    def image(key):
        return torch.from_numpy(np.ascontiguousarray(case[key])).permute(2, 0, 1)[None].to(device)

    y, clean = image("blurred"), image("clean")
    mask = torch.from_numpy(case["observed"] != 0)[None, None].to(device)
    operator = BlurOperator(torch.as_tensor(case["psf"], dtype=y.dtype), *y.shape[-2:], device)
    return y, clean, mask, operator, float(case["sigma"].item())


def verify(cases, references, device):
    checks = []
    for filename in sorted(references.glob("reg_0.03_*.mat")):
        name = filename.name.removeprefix("reg_0.03_")
        y, clean, mask, op, sigma = load_case(cases / name, device)
        expected = torch.from_numpy(loadmat(filename)["estimate"]).permute(2, 0, 1)[None].to(device).clamp(0, 1)
        actual = cho_periodic(y, mask, op, sigma, .03)
        mae = float((actual - expected).abs().mean())
        gap = compute_psnr(actual, clean) - compute_psnr(expected, clean)
        checks.append(dict(case=name, mae=mae, psnr_difference=gap))
        print(checks[-1], flush=True)
        if mae > .002 or abs(gap) > .03:
            raise ValueError("Accelerated solver diverges from the adapted Octave implementation")
    if len(checks) != 3:
        raise ValueError("Expected the three Octave comparators")
    return checks


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("references", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    args.out.mkdir(exist_ok=False, parents=True)
    checks = verify(args.cases, args.references, device)
    (args.out / "octave_parity.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    with (args.cases / "cases.csv").open() as f:
        cases = [r for r in csv.DictReader(f) if int(r["seed"]) - int(r["image"]) == 541229]
    all_rows = []
    with (args.out / "cho_tuning.csv").open("x", newline="", encoding="utf-8") as f:
        writer = None
        for row in cases:
            y, target, mask, op, sigma = load_case(args.cases / f"{row['case']}.mat", device)
            for strength in REGULARIZERS:
                for factor in SIGMA_FACTORS:
                    if device.type == "cuda":
                        torch.cuda.synchronize()
                    start = perf_counter()
                    z = cho_periodic(y, mask, op, sigma * factor, strength)
                    if device.type == "cuda":
                        torch.cuda.synchronize()
                    seconds = perf_counter() - start
                    if not torch.isfinite(z).all():
                        raise ValueError("Nonfinite Cho estimate")
                    record = dict(row, regularization=strength, sigma_factor=factor,
                                  psnr=compute_psnr(z, target), ssim=compute_ssim(z, target), seconds=seconds)
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=list(record))
                        writer.writeheader()
                    writer.writerow(record)
                    all_rows.append(record)
            f.flush()
            print("Tuned", row["case"], flush=True)
    if len(all_rows) != 135:
        raise ValueError("Incomplete tuning grid")
    selected = {}
    for missing in ("0", "1"):
        scores = []
        for reg in REGULARIZERS:
            for factor in SIGMA_FACTORS:
                score = mean(row["psnr"] for row in all_rows if row["missing"] == missing and
                             row["regularization"] == reg and row["sigma_factor"] == factor)
                scores.append((score, reg, factor))
        score, reg, factor = max(scores)
        selected[missing] = dict(regularization=reg, sigma_factor=factor, development_mean_psnr=score)
    (args.out / "cho_selected.json").write_text(json.dumps(selected, indent=2), encoding="utf-8")
    print(json.dumps(selected), flush=True)


if __name__ == "__main__":
    main()
