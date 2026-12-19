"""Replay the frozen primary observations with a matched prior-only continuation.

This control preserves the HQS pilot and all four frozen denoiser calls, then
omits the three later data attachments. Original benchmark files are read only.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from final_protocol import PRIMARY, sha
from run_censored_benchmark import TASKS, configuration
from run_final_evaluation import crop128, simulate
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr


@torch.inference_mode()
def main():
    cfg = json.loads((ROOT / "phase4_final/expanded_freeze.json").read_text())
    tasks = {spec[0]: spec for spec in TASKS if spec[0] in PRIMARY}
    assert set(tasks) == set(PRIMARY)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(4)
    prior = load_frozen_drunet(device)
    output = ROOT / "ia_pnp/prior_only_frozen_synthetic.json"
    rows = []
    for cohort_index, (cohort, files) in enumerate(cfg["images"].items()):
        assert len(files) == 12
        for image_index, entry in enumerate(files):
            path = ROOT / entry["file"]
            assert sha(path) == entry["sha256"]
            with Image.open(path) as image:
                clean = torch.from_numpy(np.array(image.convert("RGB"))).permute(2, 0, 1)[None]
                clean = crop128(clean.to(device, torch.float32) / 255)
            for base in cfg["seeds"]:
                seed = base + 10000 * cohort_index + image_index
                for name in PRIMARY:
                    _, blur, read, peak, rate, mode, missing = tasks[name]
                    op = (BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device)
                          if blur else IdentityOperator())
                    y, observed, _ = simulate(clean, op, seed, read, peak,
                                              rate, mode, missing)
                    digest = hashlib.sha256(y.cpu().numpy().tobytes() +
                                            observed.cpu().numpy().tobytes()).hexdigest()
                    archived = ROOT / "phase4_final/crop" / f"{cohort}_{image_index:02d}_{seed}_{name}.json"
                    anchor = {r["method"]: r for r in json.loads(archived.read_text())}
                    assert anchor["swad"]["input_sha256"] == digest
                    assert anchor["hqs"]["input_sha256"] == digest
                    _, _, _, levels, _, pilot, _, _, _ = configuration(
                        y, observed, op, prior, bool(missing))
                    z = pilot
                    for level in levels[1:]:
                        z = prior.denoise(z.clamp(0, 1), float(level)).clamp(0, 1)
                    rows.append(dict(cohort=cohort, image_index=image_index,
                                     photo=path.name, seed=seed, task=name,
                                     input_sha256=digest,
                                     prior_only_psnr=compute_psnr(z, clean),
                                     swad_psnr=anchor["swad"]["psnr"],
                                     hqs_psnr=anchor["hqs"]["psnr"]))
            output.write_text(json.dumps(dict(protocol="frozen primary panel; matched prior calls",
                                              rows=rows), indent=2, allow_nan=False) + "\n")
            print(f"{cohort} {image_index + 1}/12 completed", flush=True)
    assert len(rows) == 36 * 3 * 4
    summary = dict(n_photos=36, n_rows=len(rows),
                   mean_psnr_db={method: float(np.mean([r[method + "_psnr"] for r in rows]))
                                 for method in ("prior_only", "swad", "hqs")},
                   condition_effects={name: dict(
                       swad_minus_prior_only_db=float(np.mean([
                           r["swad_psnr"] - r["prior_only_psnr"] for r in rows
                           if r["task"] == name])),
                       positive_rows=int(np.sum([
                           r["swad_psnr"] > r["prior_only_psnr"] for r in rows
                           if r["task"] == name]))) for name in PRIMARY})
    photo_delta = np.array([np.mean([r["swad_psnr"] - r["prior_only_psnr"]
                                     for r in rows if r["cohort"] == cohort and
                                     r["image_index"] == image_index])
                            for cohort in cfg["images"] for image_index in range(12)])
    rng = np.random.default_rng(20261215)
    picks = rng.integers(0, 36, size=(20000, 36))
    summary["swad_minus_prior_only"] = dict(
        mean_db=float(photo_delta.mean()),
        photo_bootstrap_ci95=np.quantile(photo_delta[picks].mean(axis=1),
                                         [.025, .975]).tolist(),
        positive_photos=int(np.sum(photo_delta > 0)))
    (ROOT / "ia_pnp/prior_only_frozen_synthetic_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
