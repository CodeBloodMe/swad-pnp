"""Replay Kodak image 1 on two fixed impulse tasks for the visual comparison."""
import csv
import hashlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from run_censored_benchmark import TASKS, evaluate, kodak_images
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr
from swad_pnp.simulation import simulate_corruption


@torch.inference_mode()
def main():
    plt.rcParams["pdf.fonttype"] = 42
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    image_id, clean = next(kodak_images(device))
    root = Path("submission")
    with (root / "kodak_raw.csv").open() as f:
        records = {(r["task"], r["method"]): r for r in csv.DictReader(f)
                   if int(r["image"]) == image_id}
    fig, panels = plt.subplots(2, 4, figsize=(3.48, 2.04), layout="constrained")
    for axes, name in zip(panels, ("salt", "motion_uniform")):
        task, blur, read, peak, impulse, mode, missing = next(t for t in TASKS if t[0] == name)
        op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device) if blur else IdentityOperator()
        c = simulate_corruption(clean, op, seed=67931 + image_id, gaussian_sigma=read / 255,
                                poisson_peak=peak, impulse_rate=impulse, impulse_mode=mode,
                                missing_rate=missing)
        digest = hashlib.sha256(c.observation.cpu().numpy().tobytes() +
                                c.observed.cpu().numpy().tobytes()).hexdigest()
        records_to_show, _ = evaluate(prior, op, c.observation, c.observed, missing,
                                      methods=("road", "censored"))
        names = ("Observation", "Gated ROAD", "SWaD-PnP", "Reference")
        images = (c.observation, records_to_show["road"][0], records_to_show["censored"][0], clean)
        for method in records_to_show:
            row = records[task, method]
            score = compute_psnr(records_to_show[method][0], clean)
            if row["input_sha256"] != digest or abs(score - float(row["psnr"])) > 1e-3:
                raise ValueError("Visual comparison did not reproduce the recorded pair")
        for axis, label, tensor in zip(axes, names, images):
            axis.imshow(tensor[0].permute(1, 2, 0).cpu().numpy())
            axis.set_title(label, fontsize=6.5)
            axis.set_axis_off()
    fig.savefig(root / "paired_examples.pdf", dpi=300)


if __name__ == "__main__":
    main()
