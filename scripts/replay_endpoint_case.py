"""Recover diagnostic maps for a recorded draw and verify the saved MSE pair."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
import torch

from run_censored_benchmark import kodak_images
from run_endpoint_validation import CONDITIONS, as_numpy, diagnostics
from swad_pnp.corruption_truth import corruption_truth
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.simulation import simulate_corruption


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("image", type=int)
    parser.add_argument("task", choices=[t[0] for t in CONDITIONS])
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    clean = next(crop for image, crop in kodak_images(device) if image == args.image)
    name, blur, read, peak, rate, mode, missing = next(t for t in CONDITIONS if t[0] == args.task)
    op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device) if blur else IdentityOperator()
    c = simulate_corruption(clean, op, seed=args.seed, gaussian_sigma=read / 255, poisson_peak=peak,
                            impulse_rate=rate, impulse_mode=mode, missing_rate=missing)

    def match(row):
        return int(row["image"]) == args.image and row["task"] == args.task and int(row["seed"]) == args.seed

    with (args.directory / "provenance.csv").open() as f:
        saved = next(row for row in csv.DictReader(f) if match(row))
    digest = hashlib.sha256(as_numpy(c.observation).tobytes() + as_numpy(c.observed).tobytes()).hexdigest()
    if digest != saved["input_sha256"]:
        raise ValueError("Observation checksum differs from the recorded input")
    with (args.directory / "restoration.csv").open() as f:
        expected = {r["method"]: float(r["mse"]) for r in csv.DictReader(f)
                    if match(r) and r["space"] == "image" and r["stage"] == "after_prior"}
    truth = corruption_truth(c, mode, rate)
    scores, outputs, _, correction, _ = diagnostics(load_frozen_drunet(device), op, c.observation,
                                                      c.observed, missing, True)
    actual = {key: float((z - clean).square().mean()) for key, (_, z) in outputs.items()}
    if any(abs(value - expected[key]) > 1e-7 for key, value in actual.items()):
        raise ValueError("Saved MSE pair did not reproduce")
    with (args.directory / "regression_example.npz").open("xb") as f:
        np.savez_compressed(f, image=args.image, task=name, seed=args.seed, blur=blur,
                            observation=as_numpy(c.observation), clean=as_numpy(clean),
                            component=as_numpy(truth.component), probability=as_numpy(scores["prob"]),
                            correction=as_numpy(correction), raw=as_numpy(outputs["raw_target"][1]),
                            corrected=as_numpy(outputs["latent_target"][1]))
    print(f"Verified image {args.image}, {name}, seed {args.seed}, MSE {actual}")


if __name__ == "__main__":
    main()
