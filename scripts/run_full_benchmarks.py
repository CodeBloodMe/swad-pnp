"""Master reproducible benchmark suite for SWaD-PnP (Urban100-20, Set3c, full CBSD68, ablations, GS-DRUNet)."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch

from swad_pnp import (
    BlurOperator,
    IdentityOperator,
    LPIPSEvaluator,
    MaskedBlurOperator,
    PnPConfig,
    compute_hf_error_ratio,
    compute_psnr,
    compute_ssim,
    corrupt_image,
    gaussian_kernel_2d,
    load_frozen_drunet,
    load_frozen_gsdrunet,
    motion_kernel_2d,
    run_pnp_solver,
    save_solver_visual_grid,
)


def load_dataset(paths: list[Path], device: torch.device, center_crop: int | None = None) -> list[tuple[str, torch.Tensor]]:
    items = []
    for p in paths:
        rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
        if center_crop is not None:
            h, w = rgb.shape[:2]
            ch, cw = min(h, center_crop), min(w, center_crop)
            y0, x0 = (h - ch) // 2, (w - cw) // 2
            rgb = rgb[y0 : y0 + ch, x0 : x0 + cw]
        t = torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1).unsqueeze(0).float().to(device) / 255.0
        items.append((p.name, t))
    return items


def build_tasks(dev: torch.device):
    return [
        (
            "Clean_GaussBlur",
            lambda h, w, s: BlurOperator(gaussian_kernel_2d(15, 1.6), h, w, dev),
            dict(gaussian_sigma=15.0 / 255.0, poisson_peak=None, impulse_prob=0.0, impulse_mode="sp"),
        ),
        (
            "Clean_MotionBlur",
            lambda h, w, s: BlurOperator(motion_kernel_2d(19, 35.0), h, w, dev),
            dict(gaussian_sigma=20.0 / 255.0, poisson_peak=None, impulse_prob=0.0, impulse_mode="sp"),
        ),
        (
            "GaussBlur_PG_SP5",
            lambda h, w, s: BlurOperator(gaussian_kernel_2d(15, 1.6), h, w, dev),
            dict(gaussian_sigma=10.0 / 255.0, poisson_peak=30.0, impulse_prob=0.05, impulse_mode="sp"),
        ),
        (
            "MotionBlur_PG_SP5",
            lambda h, w, s: BlurOperator(motion_kernel_2d(19, 35.0), h, w, dev),
            dict(gaussian_sigma=10.0 / 255.0, poisson_peak=40.0, impulse_prob=0.05, impulse_mode="sp"),
        ),
        (
            "MaskedBlur_PG_SP5",
            lambda h, w, s: MaskedBlurOperator(
                BlurOperator(motion_kernel_2d(19, 35.0), h, w, dev),
                (torch.rand(1, 1, h, w, generator=torch.Generator(device=dev).manual_seed(1000 + s), device=dev) > 0.20)
                .float()
                .expand(1, 3, h, w),
            ),
            dict(gaussian_sigma=10.0 / 255.0, poisson_peak=40.0, impulse_prob=0.05, impulse_mode="sp"),
        ),
        (
            "Mixed_PG25_G15_SP10",
            lambda h, w, s: IdentityOperator(),
            dict(gaussian_sigma=15.0 / 255.0, poisson_peak=25.0, impulse_prob=0.10, impulse_mode="sp"),
        ),
        (
            "Mixed_PG15_G25_Rand10",
            lambda h, w, s: IdentityOperator(),
            dict(gaussian_sigma=25.0 / 255.0, poisson_peak=15.0, impulse_prob=0.10, impulse_mode="rand"),
        ),
        (
            "Pure_PoissonGaussian",
            lambda h, w, s: IdentityOperator(),
            dict(gaussian_sigma=10.0 / 255.0, poisson_peak=15.0, impulse_prob=0.0, impulse_mode="sp"),
        ),
    ]


def eval_task_on_images(
    task_name: str,
    op_fn,
    deg_kw: dict,
    dataset: list[tuple[str, torch.Tensor]],
    methods: list[tuple[str, PnPConfig]],
    denoiser,
    lpips_fn: LPIPSEvaluator,
    dev: torch.device,
    visual_out: Path | None = None,
) -> dict[str, dict[str, float]]:
    stats: dict[str, dict[str, list[float]]] = {
        mname: {"psnr": [], "ssim": [], "lpips": [], "hf": [], "ms": []} for mname, _ in methods
    }
    vis_rows = []
    for idx, (fname, x) in enumerate(dataset):
        _, _, h, w = x.shape
        op = op_fn(h, w, idx)
        y = corrupt_image(x, op, seed=50 + idx, **deg_kw)
        vis_preds = {}
        for mname, cfg in methods:
            if dev.type == "cuda":
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            out, _ = run_pnp_solver(y, op, denoiser, cfg)
            if dev.type == "cuda":
                torch.cuda.synchronize()
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ps = compute_psnr(out, x)
            ss = compute_ssim(out, x)
            lp = lpips_fn(out, x)
            hf = compute_hf_error_ratio(out, x)
            stats[mname]["psnr"].append(ps)
            stats[mname]["ssim"].append(ss)
            stats[mname]["lpips"].append(lp)
            stats[mname]["hf"].append(hf)
            stats[mname]["ms"].append(dt_ms)
            if visual_out is not None and idx < 2 and mname in {"direct", "hqs", "dcpnpdp_fft", "swad_pnp"}:
                vis_preds[mname] = (out.detach(), ps, ss)
        if visual_out is not None and idx < 2:
            vis_rows.append((f"{fname}", y.detach(), vis_preds, x.detach()))

    if visual_out is not None and vis_rows:
        save_solver_visual_grid(vis_rows, visual_out)

    summary = {}
    for mname in stats:
        summary[mname] = {k: round(float(np.mean(v)), 4) for k, v in stats[mname].items()}
    return summary


def run_suite_urban_tasks(dr, lpips_fn: LPIPSEvaluator, dev: torch.device, out_dir: Path, fig_dir: Path) -> None:
    dataset = load_dataset(sorted(Path("data/Urban100_20").glob("*.png")), dev, center_crop=256) + load_dataset(
        sorted(Path("data/Set3c").glob("*.png")), dev
    )
    print(f"\n[Suite 1] Running 8 tasks across {len(dataset)} images (Urban100-20 + Set3c)...", flush=True)
    methods = [
        ("median_tv", PnPConfig(method="median_tv", iters=8)),
        ("direct", PnPConfig(method="direct", iters=8)),
        ("hqs", PnPConfig(method="hqs", iters=8)),
        ("admm", PnPConfig(method="admm", iters=8)),
        ("dcpnpdp_fft", PnPConfig(method="dcpnpdp_fft", iters=8)),
        ("swad_pnp", PnPConfig(method="swad_pnp", iters=8)),
    ]
    all_res = {}
    vis_targets = {
        "MotionBlur_PG_SP5": fig_dir / "vis_motion_blur_mixed.png",
        "Mixed_PG25_G15_SP10": fig_dir / "vis_mixed_noise_sp.png",
        "MaskedBlur_PG_SP5": fig_dir / "vis_masked_blur_mixed.png",
    }
    for tname, op_fn, deg_kw in build_tasks(dev):
        t0 = time.perf_counter()
        res = eval_task_on_images(
            tname, op_fn, deg_kw, dataset, methods, dr, lpips_fn, dev, visual_out=vis_targets.get(tname)
        )
        all_res[tname] = res
        line = " | ".join(f"{m}:{res[m]['psnr']:.2f}" for m, _ in methods)
        print(f"  {tname:24s} ({time.perf_counter()-t0:.1f}s) => {line}", flush=True)

    # Worst-case PSNR gap computation across all 8 degradation regimes (mirroring PERSTAT 2026)
    worst_gap = {}
    mean_psnr = {}
    for m, _ in methods:
        gaps = []
        psnrs = []
        for tname in all_res:
            best_t = max(all_res[tname][mm]["psnr"] for mm, _ in methods)
            gaps.append(best_t - all_res[tname][m]["psnr"])
            psnrs.append(all_res[tname][m]["psnr"])
        worst_gap[m] = round(float(max(gaps)), 2)
        mean_psnr[m] = round(float(np.mean(psnrs)), 2)
    payload = {"n_images": len(dataset), "tasks": all_res, "mean_psnr": mean_psnr, "worst_case_gap": worst_gap}
    (out_dir / "suite_urban_tasks.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("  [Suite 1 Mean PSNR]:", mean_psnr)
    print("  [Suite 1 Worst-Case Gap (lower=better)]:", worst_gap, flush=True)


def run_suite_cbsd68(dr, lpips_fn: LPIPSEvaluator, dev: torch.device, out_dir: Path) -> None:
    paths = sorted(Path("data/CBSD68").rglob("*.png"))
    dataset = load_dataset(paths, dev)
    print(f"\n[Suite 2] Running full CBSD68 ({len(dataset)} images) across 4 primary regimes...", flush=True)
    methods = [
        ("median_tv", PnPConfig(method="median_tv", iters=8)),
        ("direct", PnPConfig(method="direct", iters=8)),
        ("hqs", PnPConfig(method="hqs", iters=8)),
        ("dcpnpdp_fft", PnPConfig(method="dcpnpdp_fft", iters=8)),
        ("swad_pnp", PnPConfig(method="swad_pnp", iters=8)),
    ]
    pick = {"Clean_MotionBlur", "GaussBlur_PG_SP5", "Mixed_PG25_G15_SP10", "Mixed_PG15_G25_Rand10"}
    all_res = {}
    for tname, op_fn, deg_kw in build_tasks(dev):
        if tname not in pick:
            continue
        t0 = time.perf_counter()
        res = eval_task_on_images(tname, op_fn, deg_kw, dataset, methods, dr, lpips_fn, dev)
        all_res[tname] = res
        line = " | ".join(f"{m}:{res[m]['psnr']:.2f}" for m, _ in methods)
        print(f"  {tname:24s} ({time.perf_counter()-t0:.1f}s) => {line}", flush=True)
    (out_dir / "suite_cbsd68_full.json").write_text(json.dumps({"n_images": len(dataset), "tasks": all_res}, indent=2), encoding="utf-8")


def run_suite_ablations_and_crossprior(dr, gs, lpips_fn: LPIPSEvaluator, dev: torch.device, out_dir: Path) -> None:
    dataset = load_dataset(sorted(Path("data/Urban100_20").glob("*.png")), dev, center_crop=256) + load_dataset(
        sorted(Path("data/Set3c").glob("*.png")), dev
    )
    print(f"\n[Suite 3] Running single-variable ablations & GS-DRUNet cross-prior ({len(dataset)} images)...", flush=True)

    abls = [
        ("A1_HQS_Baseline", PnPConfig(method="hqs", iters=8)),
        ("A2_IRLS_Only_NoSplit_NoSpat", PnPConfig(method="swad_pnp", iters=8, use_kurtosis_gate=True, use_irls_mask=True, use_spatial_sigma=False, use_var_split=False)),
        ("A3_IRLS_Plus_ExactSplit", PnPConfig(method="swad_pnp", iters=8, use_kurtosis_gate=True, use_irls_mask=True, use_spatial_sigma=False, use_var_split=True)),
        ("A4_Full_SWaD_PnP", PnPConfig(method="swad_pnp", iters=8, use_kurtosis_gate=True, use_irls_mask=True, use_spatial_sigma=True, use_var_split=True)),
        ("A5_No_KurtosisGate", PnPConfig(method="swad_pnp", iters=8, use_kurtosis_gate=False, use_irls_mask=True, use_spatial_sigma=True, use_var_split=True)),
        ("A6_With_ValleyNoise_Abl", PnPConfig(method="swad_pnp", iters=8, use_kurtosis_gate=True, use_irls_mask=True, use_spatial_sigma=True, use_var_split=True, use_wavelet_valley_ablation=True)),
    ]
    abl_tasks = {"Clean_MotionBlur", "MotionBlur_PG_SP5", "Mixed_PG25_G15_SP10"}
    abl_res = {}
    for tname, op_fn, deg_kw in build_tasks(dev):
        if tname not in abl_tasks:
            continue
        res = eval_task_on_images(tname, op_fn, deg_kw, dataset, abls, dr, lpips_fn, dev)
        abl_res[tname] = res
        print("  [Ablation]", tname, "=>", " | ".join(f"{m}:{res[m]['psnr']:.2f}" for m, _ in abls), flush=True)

    # Cross-Prior verification with conservative GS-DRUNet (ICLR 2022)
    gs_methods = [
        ("direct", PnPConfig(method="direct", iters=8)),
        ("hqs", PnPConfig(method="hqs", iters=8)),
        ("dcpnpdp_fft", PnPConfig(method="dcpnpdp_fft", iters=8)),
        ("swad_pnp", PnPConfig(method="swad_pnp", iters=8)),
    ]
    gs_tasks = {"MotionBlur_PG_SP5", "Mixed_PG25_G15_SP10"}
    gs_res = {}
    for tname, op_fn, deg_kw in build_tasks(dev):
        if tname not in gs_tasks:
            continue
        res = eval_task_on_images(tname, op_fn, deg_kw, dataset, gs_methods, gs, lpips_fn, dev)
        gs_res[tname] = res
        print("  [GS-DRUNet]", tname, "=>", " | ".join(f"{m}:{res[m]['psnr']:.2f}" for m, _ in gs_methods), flush=True)

    (out_dir / "suite_ablations_and_crossprior.json").write_text(
        json.dumps({"ablations": abl_res, "gs_drunet": gs_res}, indent=2), encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", type=str, default="all", choices=["urban", "cbsd68", "ablation", "all"])
    parser.add_argument("--out_dir", type=Path, required=True, help="New directory for this run")
    parser.add_argument("--fig_dir", type=Path, help="New directory for run figures, defaults to OUT_DIR/figures")
    args = parser.parse_args()

    out_dir = args.out_dir
    fig_dir = args.fig_dir if args.fig_dir is not None else out_dir / "figures"
    if out_dir.exists() or fig_dir.exists():
        parser.error("Choose new output directories to preserve earlier runs and figures.")
    out_dir.mkdir(parents=True, exist_ok=False)
    if fig_dir != out_dir:
        fig_dir.mkdir(parents=True, exist_ok=False)

    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Benchmarking on {dev} ({torch.cuda.get_device_name(0) if dev.type == 'cuda' else 'CPU'})")
    dr = load_frozen_drunet(dev)
    lpips_fn = LPIPSEvaluator(dev)

    t_start = time.perf_counter()
    if args.suite in {"urban", "all"}:
        run_suite_urban_tasks(dr, lpips_fn, dev, out_dir, fig_dir)
    if args.suite in {"cbsd68", "all"}:
        run_suite_cbsd68(dr, lpips_fn, dev, out_dir)
    if args.suite in {"ablation", "all"}:
        gs = load_frozen_gsdrunet(dev)
        run_suite_ablations_and_crossprior(dr, gs, lpips_fn, dev, out_dir)
    print(f"\nALL REQUESTED BENCHMARK SUITES COMPLETED IN {time.perf_counter() - t_start:.1f}s!")


if __name__ == "__main__":
    main()
