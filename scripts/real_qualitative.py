"""Qualitative replay on the unreferenced real parking-lot example of Cho et al."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch

from final_methods import restore_grid
from swad_pnp.degradations import BlurOperator
from swad_pnp.drunet import load_frozen_drunet


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    base = "handleoutlier-master/examples/6_parking_lot/"
    with ZipFile(args.archive) as z:
        original = z.read(base + "blurred.png")
        kernel = z.read(base + "psf.png")
        release = z.read(base + "deblurred_outlier_4_0.01.png")
    observed = Image.open(io.BytesIO(original)).convert("RGB")
    reference = Image.open(io.BytesIO(release)).convert("RGB")
    if reference.size != observed.size:
        raise ValueError("Archived images must align")
    w, h = observed.size
    width = min(256, w, h)
    left, top = (w - width) // 2, (h - width) // 2
    area = left, top, left + width, top + width
    observed = observed.crop(area)
    y = torch.from_numpy(np.array(observed)).permute(2, 0, 1)[None].float() / 255
    psf = torch.as_tensor(np.array(Image.open(io.BytesIO(kernel)).convert("L")), dtype=y.dtype)
    op = BlurOperator(psf / psf.sum(), width, width, y.device)
    support = torch.ones_like(y[:, :1], dtype=torch.bool)
    outputs = [("Observed crop", observed), ("Cho archive crop", reference.crop(area))]
    metadata = dict(source="Cho et al. 2011, parking-lot archive example", crop=list(area),
                    observation_sha256=hashlib.sha256(original).hexdigest(),
                    psf_sha256=hashlib.sha256(kernel).hexdigest(), has_clean_reference=False,
                    appearance_only=True, methods={})
    for label, estimate, seconds, _, calls, rates in restore_grid(
            load_frozen_drunet(y.device), op, y, support, ("hqs", "swad"), {}):
        estimate = estimate[0].permute(1, 2, 0).mul(255).round().byte().numpy()
        outputs.append(({"hqs": "HQS crop", "swad": "SWaD-PnP crop"}[label], Image.fromarray(estimate)))
        metadata["methods"][label] = dict(seconds=seconds, prior_calls=calls,
                                          estimated_uniform_rate=rates[0], estimated_endpoint_rate=rates[1])
    canvas = Image.new("RGB", (4 * width + 36, width + 48), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=17)
    for i, (title, pixels) in enumerate(outputs):
        x = 6 + i * (width + 8)
        canvas.paste(pixels, (x, 32))
        draw.text((x, 7), title, font=font, fill="black")
    args.out.mkdir(exist_ok=False, parents=True)
    canvas.save(args.out / "parking_lot.png")
    (args.out / "parking_lot.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata))


if __name__ == "__main__":
    main()
