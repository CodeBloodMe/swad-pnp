"""Fixed CBSD68 transfer check, eight equally spaced filenames, one seed each."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
import torch
from run_activation_benchmark import DENOISING, evaluate
from swad_pnp.degradations import IdentityOperator
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.repair_benefit import decide_repair
from swad_pnp.simulation import simulate_corruption


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    files = sorted(Path("data/CBSD68/CBSD68/0").glob("*.png"))
    if len(files) != 68:
        raise ValueError("Expected 68 clean images")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(1)
    prior = load_frozen_drunet(device)
    op = IdentityOperator()
    writer = None
    with args.output.open("x", newline="") as f:
        for idx in np.linspace(0, 67, 8).round().astype(int):
            path = files[idx]
            with Image.open(path) as im:
                rgb = np.array(im.convert("RGB"))
            h, w = rgb.shape[:2]
            top, left = (h - 128) // 2, (w - 128) // 2
            crop = rgb[top:top + 128, left:left + 128]
            clean = torch.from_numpy(crop).permute(2, 0, 1)[None].to(device, torch.float32) / 255
            seed = 9421 + int(idx)
            for task, gaussian, peak, rate, mode, missing in DENOISING:
                c = simulate_corruption(clean, op, seed=seed, gaussian_sigma=gaussian/255,
                                        poisson_peak=peak, impulse_rate=rate, impulse_mode=mode)
                features, branches, *_ = evaluate(prior, clean, op, c, missing)
                kurt = features["standardized_kurtosis"]
                decision = decide_repair(c.observation, prior, kurt)
                raw, road = [branches[b]["psnr"] for b in ("hqs", "road_hqs")]
                row = dict(image=path.name, parent=path.stem, task=task, seed=seed,
                           crop_sha256=hashlib.sha256(crop.tobytes()).hexdigest(),
                           reason=decision.reason, activate=int(decision.repair),
                           gain=decision.proxy_gain, block_se=decision.block_se, raw=raw,
                           road=road, frozen=road if kurt > 5 else raw,
                           selected=road if decision.repair else raw)
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                f.flush()


if __name__ == "__main__":
    main()
