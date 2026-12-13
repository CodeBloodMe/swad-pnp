"""Restore a fully observed RGB image with the experimental benefit selector."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import torch

from run_activation_benchmark import gate_features, step
from swad_pnp.degradations import IdentityOperator
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.repair_benefit import decide_repair


@torch.inference_mode()
def restore(y, prior):
    obs = torch.ones_like(y, dtype=torch.bool)
    _, _, sigma, _ = estimate_poisson_gaussian_noise(y, obs)
    sigma = max(2 / 255, sigma)
    levels = np.geomspace(max(49 / 255, 1.8 * sigma), max(3 / 255, 0.9 * sigma), 4)
    operator = IdentityOperator()
    weights = obs.to(y.dtype)
    def update(target, previous, level):
        x, _, _ = step(operator, target, weights, previous, 0.23 * (sigma / level)**2, "uniform")
        return prior.denoise(x.clamp(-0.2, 1.2), float(level)).clamp(0, 1)
    pilot = update(y, y, levels[0])
    support, repair, fraction = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=0.14, observed=obs)
    _, _, _, shot_map = estimate_poisson_gaussian_noise(y, support)
    stats = gate_features(y, pilot, obs, support > 0.5, fraction, shot_map)
    decision = decide_repair(y, prior, stats["standardized_kurtosis"])
    target = repair if decision.repair else y
    z = pilot
    for level in levels[1:]:
        z = update(target, z, level)
    return z, decision


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="New PNG output path")
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with Image.open(args.input) as image:
        rgb = np.array(image.convert("RGB"))
    y = torch.from_numpy(rgb).permute(2, 0, 1)[None].to(device, torch.float32) / 255
    restored, decision = restore(y, load_frozen_drunet(device))
    pixels = restored[0].permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
    with args.output.open("xb") as output:
        Image.fromarray(pixels).save(output, format="PNG")
    print(decision)
