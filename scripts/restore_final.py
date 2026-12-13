"""Run the bounded, censoring-aware four-call restoration on an RGB image."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import torch

from final_methods import restore_grid
from swad_pnp.degradations import BlurOperator, IdentityOperator
from swad_pnp.drunet import load_frozen_drunet


@torch.inference_mode()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--psf", type=Path, help="Optional nonnegative grayscale PNG kernel")
    p.add_argument("--mask", type=Path, help="Optional white-observed mask at image resolution")
    args = p.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with Image.open(args.input) as source:
        y = torch.from_numpy(np.array(source.convert("RGB"))).permute(2, 0, 1)[None].to(device, torch.float32) / 255
    obs = torch.ones_like(y[:, :1], dtype=torch.bool)
    if args.mask:
        with Image.open(args.mask) as source:
            obs = torch.from_numpy(np.array(source.convert("L")) >= 128)[None, None].to(device)
        if obs.shape[-2:] != y.shape[-2:] or not obs.any():
            p.error("The mask must have matching dimensions and contain observations")
        y = torch.where(obs, y, 0.)
    op = IdentityOperator()
    if args.psf:
        with Image.open(args.psf) as source:
            psf = torch.from_numpy(np.array(source.convert("L"))).to(device, torch.float32)
        if not psf.sum() or any(k > d for k, d in zip(psf.shape, y.shape[-2:])):
            p.error("The PSF must be nonzero and fit within the image")
        op = BlurOperator(psf / psf.sum(), *y.shape[-2:], device)
    result = next(restore_grid(load_frozen_drunet(device), op, y, obs, ("swad",), {}))[1]
    pixels = result[0].permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
    with args.output.open("xb") as out:
        Image.fromarray(pixels).save(out, format="PNG")


if __name__ == "__main__":
    main()
