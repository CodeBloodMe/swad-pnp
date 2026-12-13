"""Replay both scored HQS continuations after verifying every observation hash."""
import argparse
import csv
import hashlib
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import torch
from run_activation_benchmark import DENOISING, get_image, synchronize
from swad_pnp.degradations import IdentityOperator
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.repair_benefit import decide_repair
from swad_pnp.simulation import simulate_corruption


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branches", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.branches.open() as f:
        pairs = {}
        for row in csv.DictReader(f):
            key = int(row["image_id"]), row["task"], int(row["seed"])
            pairs.setdefault(key, {})[row["branch"]] = row
    tasks = {name: params for name, *params in DENOISING}
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    writer = None
    with ZipFile("data/McMaster_official.zip") as archive, args.output.open("x", newline="") as out:
        images = {scene: get_image(archive, scene, device) for scene in {k[0] for k in pairs}}
        for (scene, task, seed), branches in pairs.items():
            gaussian, peak, rate, mode, missing = tasks[task]
            c = simulate_corruption(images[scene], IdentityOperator(), seed=scene * 1000 + seed,
                                    gaussian_sigma=gaussian / 255, poisson_peak=peak,
                                    impulse_rate=rate, impulse_mode=mode, missing_rate=missing)
            y = c.observation
            digest = hashlib.sha256(y.cpu().contiguous().numpy().tobytes()
                                    + c.observed.cpu().numpy().tobytes()).hexdigest()
            if any(row["input_sha256"] != digest for row in branches.values()):
                raise ValueError(f"Observation mismatch for {scene}, {task}, {seed}")
            base = branches["hqs"]
            kurt = float(base["standardized_kurtosis"])
            synchronize(device)
            start = perf_counter()
            choice = decide_repair(y, prior, kurt)
            synchronize(device)
            elapsed = (perf_counter() - start) * 1000
            raw, road = [float(branches[b]["psnr"]) for b in ("hqs", "road_hqs")]
            record = dict(image=scene, parent=base["parent_scene"], task=task, seed=seed,
                          sha256=digest, reason=choice.reason, activate=int(choice.repair),
                          gain=choice.proxy_gain, block_se=choice.block_se, extra_ms=elapsed,
                          raw=raw, road=road, frozen=road if kurt > 5 else raw,
                          selected=road if choice.repair else raw)
            if writer is None:
                writer = csv.DictWriter(out, fieldnames=list(record))
                writer.writeheader()
            writer.writerow(record)
            out.flush()


if __name__ == "__main__":
    main()
