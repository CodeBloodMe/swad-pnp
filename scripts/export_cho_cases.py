"""Export the paired development observations and an auditable Cho input manifest."""
import argparse
import csv
import hashlib
from pathlib import Path

from scipy.io import savemat
import torch

from run_censored_benchmark import TASKS, development_images
from run_solver_fairness import SEEDS, TASK_NAMES
from swad_pnp.degradations import BlurOperator, motion_kernel_2d
from swad_pnp.estimator import estimate_poisson_gaussian_noise
from swad_pnp.simulation import simulate_corruption


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Archived full-continuation metrics")
    parser.add_argument("author_code", type=Path, help="Extracted author code directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with args.archive.open() as f:
        records = {(int(r["image"]), r["task"], int(r["seed"])): r["input_sha256"]
                   for r in csv.DictReader(f) if r["method"] == "hqs" and r["policy"] == "display"}
    files = []
    args.output.mkdir()
    kernel = motion_kernel_2d(19, 35)
    for image, clean in development_images(device):
        op = BlurOperator(kernel, *clean.shape[-2:], device)
        for task, _, read, peak, rate, mode, missing in TASKS:
            if task not in TASK_NAMES:
                continue
            for offset in SEEDS:
                seed = offset + image
                draw = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255, poisson_peak=peak,
                                           impulse_rate=rate, impulse_mode=mode, missing_rate=missing)
                y, mask = draw.observation, draw.observed
                digest = hashlib.sha256(y.cpu().numpy().tobytes() + mask.cpu().numpy().tobytes()).hexdigest()
                if digest != records.pop((image, task, seed)):
                    raise ValueError(f"Archived observation mismatch: {image}, {task}, {seed}")
                _, _, sigma, _ = estimate_poisson_gaussian_noise(y, mask.expand_as(y))
                case = f"{image:02d}_{task}_{seed}"
                savemat(args.output / f"{case}.mat", {
                    "blurred": y[0].permute(1, 2, 0).cpu().numpy(),
                    "observed": mask[0, 0].cpu().numpy(),
                    "clean": clean[0].permute(1, 2, 0).cpu().numpy(),
                    "psf": kernel.numpy().astype("float64"),
                    "sigma": max(sigma, 2 / 255),
                    "missing": bool(missing),
                })
                files.append(dict(case=case, image=image, task=task, seed=seed, input_sha256=digest,
                                  sigma=max(sigma, 2 / 255), missing=int(bool(missing))))
    if records or len(files) != 30:
        raise ValueError("Expected the complete matched 30-observation grid")
    with (args.output / "cases.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(files[0]))
        writer.writeheader()
        writer.writerows(files)

    source = (args.author_code / "deconv_outlier.m").read_text()
    changes = {
        "deconv_outlier(blurred, psf, sigma, reg_strength)": (
            "cho_periodic_mask(blurred, psf, sigma, reg_strength, observed)"),
        "blurred_w = wrap_boundary_liu(blurred, opt_fft_size([H W]+size(psf)-1));": "blurred_w = blurred;",
        "mask = zeros(size(blurred_w), 'single');\nmask(1:H, 1:W, :) = 1;": (
            "mask = repmat(single(observed), [1, 1, size(blurred_w, 3)]);"),
    }
    for old, new in changes.items():
        if source.count(old) != 1:
            raise ValueError("Expected exact released source before applying the compatibility changes")
        source = source.replace(old, new)
    (args.output / "cho_periodic_mask.m").write_text(source, encoding="utf-8")
    print("Verified and exported 30 archived observations and masks.")


if __name__ == "__main__":
    main()
