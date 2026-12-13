"""Restore a single RGB PNG with the frozen censored-likelihood configuration."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import torch

from run_censored_benchmark import evaluate
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--motion", type=float, nargs=2, metavar=("KERNEL_SIZE", "DEGREES"))
    parser.add_argument("--mask", type=Path, help="PNG observation mask, white indicates observed")
    args = parser.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with Image.open(args.input) as image:
        rgb = np.array(image.convert("RGB"))
    y = torch.from_numpy(rgb).permute(2, 0, 1)[None].to(device, torch.float32) / 255
    if args.mask:
        with Image.open(args.mask) as image:
            observed = torch.from_numpy(np.array(image.convert("L")) >= 128)[None, None].to(device)
        if observed.shape[-2:] != y.shape[-2:] or not observed.any():
            parser.error("Mask dimensions must match the image and contain at least one observation")
        y = torch.where(observed, y, 0.)
    else:
        observed = torch.ones_like(y[:, :1], dtype=torch.bool)
    operator = IdentityOperator()
    if args.motion:
        size, angle = args.motion
        if size != int(size) or not 3 <= size <= min(y.shape[-2:]):
            parser.error("Motion kernel size must be an integer from 3 to the smaller image dimension")
        operator = BlurOperator(motion_kernel_2d(int(size), angle), *y.shape[-2:], device)
    outputs, diagnostic = evaluate(load_frozen_drunet(device), operator, y, observed,
                                   missing=bool(args.mask), methods=("censored",))
    z, latency = outputs["censored"]
    pixels = z[0].permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
    with args.output.open("xb") as output:
        Image.fromarray(pixels).save(output, format="PNG")
    print({**diagnostic, "path_ms": latency})


if __name__ == "__main__":
    main()
