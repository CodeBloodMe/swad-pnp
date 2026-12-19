"""Frozen, paired RAW denoising check on three SIDD blocks per benchmark entry.

The four CFA planes are processed independently as replicated grayscale images.
This is a diagnostic of the data update, not a full RAW imaging pipeline.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
from scipy.io import loadmat, whosmat
import torch

from journal_checks import ROOT, evaluate, load_frozen_drunet, IdentityOperator


BLOCKS = (0, 15, 31)  # Block 0 was previously explored; 15 and 31 add fixed positions.
METHODS = ("hqs", "observed_target", "swad")


def read_blocks(kind):
    folder = ROOT / "data/SIDD-CC"
    path = folder / f"Benchmark{kind}BlocksRaw.mat"
    resume = path.with_suffix(".mat.resume")
    if resume.is_file() and resume.stat().st_size == 243269824:
        path = resume  # Match the earlier one-block run's input bytes.
    assert path.stat().st_size == 243269824, path
    variables = [(name, shape) for name, shape, _ in whosmat(path)
                 if len(shape) == 4 and shape[1:] == (32, 256, 256)]
    assert len(variables) == 1, variables
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    return loadmat(path, variable_names=[variables[0][0]])[variables[0][0]], sha


def planes(tile, device):
    packed = np.stack([tile[i::2, j::2] for i in (0, 1) for j in (0, 1)])
    return torch.as_tensor(packed, device=device).float()[:, None].expand(-1, 3, -1, -1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject", action="store_true",
                        help="Add 5% endpoint and 10% uniform replacements to captured noise")
    args = parser.parse_args()
    output = ROOT / ("ia_pnp/real_raw_injected_validation.json" if args.inject
                     else "ia_pnp/real_raw_validation.json")
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    noisy, noisy_sha = read_blocks("Noisy")
    truth, truth_sha = read_blocks("Gt")
    assert noisy.shape == truth.shape == (29, 32, 256, 256)
    assert np.isfinite(noisy).all() and np.isfinite(truth).all()
    prior = load_frozen_drunet(device)
    payload = dict(dataset="SIDD RAW benchmark blocks", blocks=list(BLOCKS),
                   methods=list(METHODS), device=str(device),
                   noisy_sha256=noisy_sha, truth_sha256=truth_sha,
                   cfa_processing="four separate planes, each replicated to RGB",
                   injected_replacements=args.inject,
                   injection_seed=20261215 if args.inject else None,
                   rows=[])
    for entry in range(noisy.shape[0]):
        for block in BLOCKS:
            native_y, x = noisy[entry, block], truth[entry, block]
            y = native_y.clip(0, 1).copy()
            if args.inject:
                rng = np.random.default_rng(20261215 + 1000 * entry + block)
                draw = rng.random(y.shape)
                endpoint = draw < .05
                uniform = (draw >= .05) & (draw < .15)
                y[endpoint] = rng.integers(0, 2, size=int(endpoint.sum()))
                y[uniform] = rng.random(int(uniform.sum()))
            scene = f"{entry:02d}:{block:02d}"
            out = evaluate(prior, IdentityOperator(), planes(y, device),
                           planes(x, device), METHODS, scene, raw=True)
            stats = dict(noisy_zero_fraction=float(np.mean(native_y == 0)),
                         noisy_one_fraction=float(np.mean(native_y == 1)),
                         noisy_below_zero_fraction=float(np.mean(native_y < 0)),
                         noisy_above_one_fraction=float(np.mean(native_y > 1)),
                         truth_zero_fraction=float(np.mean(x == 0)),
                         truth_one_fraction=float(np.mean(x == 1)),
                         truth_below_zero_fraction=float(np.mean(x < 0)),
                         post_corruption_zero_fraction=float(np.mean(y == 0)),
                         post_corruption_one_fraction=float(np.mean(y == 1)),
                         injected_endpoint_fraction=float(np.mean(endpoint)) if args.inject else 0.,
                         injected_uniform_fraction=float(np.mean(uniform)) if args.inject else 0.)
            payload["rows"].extend(dict(row, entry=entry, block=block, **stats)
                                   for row in out)
        output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
        print(f"entry {entry + 1}/29 completed", flush=True)


if __name__ == "__main__":
    main()
