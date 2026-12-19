"""Paired SIDD-CC sRGB transfer diagnostic for the frozen SWaD-PnP update.

The rendered sRGB codes are not physical sensor codes. This experiment tests
whether the conditional target transfers to color data and the RGB denoiser's
native input format; it does not validate a RAW clipping likelihood.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat, whosmat
import torch

from journal_checks import ROOT, evaluate, IdentityOperator, load_frozen_drunet


BLOCKS = (0, 15, 31)
METHODS = ("hqs", "observed_target", "swad")
EXPECTED_SHAPE = (29, 32, 256, 256, 3)


def read_blocks(kind):
    path = ROOT / "data/SIDD-CC" / f"Benchmark{kind}BlocksSrgb.mat"
    assert path.is_file(), path
    variables = [(name, shape, dtype) for name, shape, dtype in whosmat(path)
                 if tuple(shape) == EXPECTED_SHAPE]
    assert len(variables) == 1 and variables[0][2] == "uint8", variables
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    return loadmat(path, variable_names=[variables[0][0]])[variables[0][0]], sha


def rgb(tile, device):
    return torch.as_tensor(np.ascontiguousarray(tile), device=device).permute(2, 0, 1)[None].float() / 255


def main():
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    noisy, noisy_sha = read_blocks("Noisy")
    truth, truth_sha = read_blocks("Gt")
    assert noisy.shape == truth.shape == EXPECTED_SHAPE
    prior = load_frozen_drunet(device)
    output = ROOT / "ia_pnp/real_srgb_validation.json"
    payload = dict(dataset="SIDD-CC paired rendered sRGB test blocks",
                   blocks=list(BLOCKS), methods=list(METHODS), device=str(device),
                   noisy_sha256=noisy_sha, truth_sha256=truth_sha,
                   selection="fixed positions 0, 15, 31 in each of 29 benchmark instances",
                   qualification="rendered sRGB diagnostic, not a sensor-code likelihood test",
                   rows=[])
    for entry in range(EXPECTED_SHAPE[0]):
        for block in BLOCKS:
            y = noisy[entry, block]
            x = truth[entry, block]
            scene = f"{entry:02d}:{block:02d}"
            rows = evaluate(prior, IdentityOperator(), rgb(y, device), rgb(x, device),
                            METHODS, scene, report_endpoint=True)
            stats = dict(noisy_zero_fraction=float(np.mean(y == 0)),
                         noisy_one_fraction=float(np.mean(y == 255)),
                         truth_zero_fraction=float(np.mean(x == 0)),
                         truth_one_fraction=float(np.mean(x == 255)))
            payload["rows"].extend(dict(row, entry=entry, block=block, **stats)
                                   for row in rows)
        output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
        print(f"entry {entry + 1}/29 completed", flush=True)


if __name__ == "__main__":
    main()
