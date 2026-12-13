"""Resumable, checksum-verified, scene-paired restoration evaluation."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
import torch

from final_methods import restore_grid
from final_protocol import ABLATIONS, COMMON, SEEDS, STRESS, sha
from run_activation_benchmark import get_image
from run_censored_benchmark import TASKS
from swad_pnp.corruption_truth import Component, corruption_truth
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption


def crop128(x):
    h, w = x.shape[-2:]
    top, left = (h - 128) // 2, (w - 128) // 2
    return x[..., top:top + 128, left:left + 128]


def simulate(clean, op, seed, read, peak, rate, mode, missing):
    result = simulate_corruption(clean, op, seed=seed, gaussian_sigma=read / 255,
                                 poisson_peak=peak, impulse_rate=rate if mode != "dual" else 0,
                                 impulse_mode=mode if mode != "dual" else "sp", missing_rate=missing)
    if mode != "dual":
        return result.observation, result.observed, corruption_truth(result, mode, rate)
    rng = torch.Generator().manual_seed(seed + 82571)
    shape = result.observation.shape
    pick = torch.rand(shape, generator=rng).to(clean.device)
    amplitude = torch.rand(shape, generator=rng).to(clean.device)
    endpoint, uniform = pick < rate / 2, (pick >= rate / 2) & (pick < rate)
    y = torch.where(endpoint, (amplitude >= .5).to(clean), torch.where(uniform, amplitude, result.observation))
    y = torch.where(result.observed, y, 0.)
    truth = corruption_truth(result, "sp", 0.)
    labels = truth.component.clone()
    labels[endpoint & result.observed] = Component.ENDPOINT_REPLACEMENT
    labels[uniform & result.observed] = Component.UNIFORM_REPLACEMENT
    return y, result.observed, replace(truth, component=labels, nominal_replacement_rates=(rate / 2, rate / 2))


def case_rows(prior, op, clean, y, observed, truth, methods, cfg, meta):
    digest = hashlib.sha256(y.cpu().numpy().tobytes() + observed.cpu().numpy().tobytes()).hexdigest()
    labels = truth.component
    n = int((labels != Component.MISSING).sum())
    clip_fraction = int((labels == Component.CLIPPED).sum()) / n
    impulse_fraction = int((labels >= Component.ENDPOINT_REPLACEMENT).sum()) / n
    rows = []
    for method, z, seconds, peak, calls, fitted in restore_grid(
            prior, op, y, observed, methods, cfg["cho"], oracle=truth):
        row = dict(meta, input_sha256=digest, method=method, psnr=compute_psnr(z, clean),
                         ssim=compute_ssim(z, clean), seconds=seconds, gpu_peak_bytes=peak,
                         prior_calls=calls, clip_fraction=clip_fraction, impulse_fraction=impulse_fraction,
                         nominal_uniform=truth.nominal_replacement_rates[0],
                         nominal_endpoint=truth.nominal_replacement_rates[1],
                         fitted_uniform=fitted[0], fitted_endpoint=fitted[1])
        if meta.get("size") == "full":
            row.update(center_psnr=compute_psnr(crop128(z), crop128(clean)),
                       center_ssim=compute_ssim(crop128(z), crop128(clean)))
        rows.append(row)
    return rows


def save_case(path, rows):
    scratch = path.with_suffix(".tmp")
    scratch.write_text(json.dumps(rows, allow_nan=False), encoding="utf-8")
    scratch.replace(path)


def run(prior, device, cfg, out, mode):
    out.mkdir(exist_ok=True, parents=True)
    freeze_id = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    lock = out / "freeze_id.txt"
    if lock.exists():
        if lock.read_text().strip() != freeze_id:
            raise ValueError("Output directory belongs to a different frozen benchmark")
    else:
        with lock.open("x", encoding="utf-8") as f:
            f.write(freeze_id + "\n")
    if mode == "smoke":
        with ZipFile("data/McMaster_official.zip") as archive:
            clean = crop128(get_image(archive, 1, device))
        for spec in (TASKS[2], STRESS):
            name, blur, read, peak, rate, kind, missing = spec
            op = BlurOperator(motion_kernel_2d(13, -27), *clean.shape[-2:], device) if blur else IdentityOperator()
            y, obs, truth = simulate(clean, op, SEEDS[0], read, peak, rate, kind, missing)
            methods = COMMON + ABLATIONS + (("cho", "cho_pnp") if blur else ())
            save_case(out / f"{name}.json", case_rows(prior, op, clean, y, obs, truth, methods, cfg,
                                                      dict(cohort="development", photo=1, seed=SEEDS[0], task=name)))
        return
    for cohort_index, (cohort, files) in enumerate(cfg["images"].items()):
        selected = files[:1] if mode == "full" else files
        for image_index, entry in enumerate(selected):
            path = Path(entry["file"])
            if sha(path) != entry["sha256"]:
                raise ValueError(f"Dataset hash mismatch {path}")
            with Image.open(path) as image:
                rgb = np.array(image.convert("RGB"))
            clean = torch.from_numpy(rgb).permute(2, 0, 1)[None].to(device, torch.float32) / 255
            if mode == "crop":
                clean = crop128(clean)
            specs = (TASKS[2],) if mode == "full" else (*TASKS, STRESS)
            for seed_index, base in enumerate(cfg["seeds"][:1] if mode == "full" else cfg["seeds"]):
                seed = base + 10000 * cohort_index + image_index
                for name, blur, read, peak, rate, kind, missing in specs:
                    filename = out / f"{cohort}_{image_index:02d}_{seed}_{name}.json"
                    if filename.exists():
                        continue
                    kernel = motion_kernel_2d(13, -27) if name == STRESS[0] else motion_kernel_2d(19, 35)
                    op = BlurOperator(kernel, *clean.shape[-2:], device) if blur else IdentityOperator()
                    y, observed, truth = simulate(clean, op, seed, read, peak, rate, kind, missing)
                    base_meta = dict(cohort=cohort, photo=path.name, image_index=image_index, seed=seed, task=name)
                    if mode == "full":
                        rows = case_rows(prior, op, clean, y, observed, truth, ("hqs", "swad"), cfg,
                                         dict(base_meta, size="full"))
                        # Use the identical full-image draw as input to both crop and full paths.
                        cropped_truth = replace(truth, component=crop128(truth.component),
                                                pre_clipping=crop128(truth.pre_clipping),
                                                variance=crop128(truth.variance))
                        rows += case_rows(prior, op, crop128(clean), crop128(y), crop128(observed),
                                          cropped_truth, ("hqs", "swad"), cfg, dict(base_meta, size="crop_from_full"))
                    else:
                        external = image_index < 4 and blur and name != STRESS[0]
                        methods = COMMON + (("cho", "cho_pnp") if external else ())
                        if image_index < 4 and seed_index == 0 and name != STRESS[0]:
                            methods += ABLATIONS
                        offset = (image_index + seed_index) % len(methods)
                        rows = case_rows(prior, op, clean, y, observed, truth, methods[offset:] + methods[:offset],
                                         cfg, dict(base_meta, size="crop"))
                    save_case(filename, rows)
            print(f"{mode} {cohort} {image_index + 1}/{len(selected)} complete", flush=True)


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("smoke", "crop", "full"))
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    for path, digest in cfg["source_sha256"].items():
        if sha(path) != digest:
            raise ValueError(f"Source hash mismatch: {path}")
    from huggingface_hub import hf_hub_download
    checkpoint = hf_hub_download("deepinv/drunet", "drunet_color.pth", repo_type="model", local_files_only=True)
    if sha(checkpoint) != cfg["checkpoint_sha256"]:
        raise ValueError("Unexpected DRUNet checkpoint")
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(json.dumps({"torch": torch.__version__, "device": str(device),
                      "gpu": torch.cuda.get_device_name(device) if device.type == "cuda" else None}), flush=True)
    run(load_frozen_drunet(device), device, cfg, args.output, args.mode)


if __name__ == "__main__":
    main()
