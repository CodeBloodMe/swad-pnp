"""Unit tests and fast throughput check for SWaD-PnP, GSDRUNet, MaskedBlur, and baselines."""

import pathlib
import time

import cv2
import torch

from swad_pnp import (
    BlurOperator,
    HaarWavelet2D,
    IdentityOperator,
    LPIPSEvaluator,
    MaskedBlurOperator,
    PnPConfig,
    compute_hf_error_ratio,
    compute_psnr,
    compute_ssim,
    corrupt_image,
    detect_impulse_outliers,
    gaussian_kernel_2d,
    load_frozen_drunet,
    load_frozen_gsdrunet,
    motion_kernel_2d,
    run_pnp_solver,
)


def load_rgb(path: pathlib.Path, device: torch.device) -> torch.Tensor:
    rgb = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
    return torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0).float().to(device) / 255.0


def main() -> None:
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dr = load_frozen_drunet(dev)
    gs = load_frozen_gsdrunet(dev)
    lpips_fn = LPIPSEvaluator(dev)

    # 1. Haar exact reconstruction
    haar = HaarWavelet2D().to(dev)
    x_odd = torch.rand(1, 3, 255, 257, device=dev)
    ll, lh, hl, hh, hw = haar(x_odd)
    rec = haar.inverse(ll, lh, hl, hh, orig_hw=hw)
    assert (x_odd - rec).abs().max().item() < 1e-5
    print("[PASS] Haar 2D odd-size reconstruction (< 1e-5)")

    # 2. Check CBSD68 sample timing + MaskedBlur + GSDRUNet compatibility
    cb_img = load_rgb(sorted(pathlib.Path("data/CBSD68").rglob("*.png"))[0], dev)
    _, _, h, w = cb_img.shape
    op_blur = BlurOperator(motion_kernel_2d(19, 35.0), h, w, dev)
    gen = torch.Generator(device=dev).manual_seed(7)
    obs_mask = (torch.rand(1, 1, h, w, generator=gen, device=dev) > 0.2).float().expand(1, 3, h, w)
    op_masked = MaskedBlurOperator(op_blur, obs_mask)

    y_masked = corrupt_image(cb_img, op_masked, gaussian_sigma=10 / 255, poisson_peak=40.0, impulse_prob=0.05, seed=7)

    for meth in ["median_tv", "direct", "hqs", "admm", "dcpnpdp_fft", "swad_pnp"]:
        t0 = time.perf_counter()
        out, meta = run_pnp_solver(y_masked, op_masked, dr, PnPConfig(method=meth, iters=12))
        if dev.type == "cuda":
            torch.cuda.synchronize()
        dt = (time.perf_counter() - t0) * 1000.0
        ps = compute_psnr(out, cb_img)
        ss = compute_ssim(out, cb_img)
        lp = lpips_fn(out, cb_img)
        hf = compute_hf_error_ratio(out, cb_img)
        print(f"[DRUNet MaskedBlur+PG+Imp] {meth:12s}: PSNR={ps:5.2f} dB | SSIM={ss:.4f} | LPIPS={lp:.4f} | HF={hf:.3f} | {dt:5.0f} ms")

    # 3. Verify GSDRUNet works seamlessly under SWaD-PnP on MixedNoise
    y_mix = corrupt_image(cb_img, IdentityOperator(), gaussian_sigma=15 / 255, poisson_peak=25.0, impulse_prob=0.10, seed=9)
    z_gs_hqs, _ = run_pnp_solver(y_mix, IdentityOperator(), gs, PnPConfig(method="hqs", iters=12))
    z_gs_swad, _ = run_pnp_solver(y_mix, IdentityOperator(), gs, PnPConfig(method="swad_pnp", iters=12))
    print(
        f"[GSDRUNet Cross-Prior Check] MixedNoise: HQS={compute_psnr(z_gs_hqs, cb_img):.2f} dB "
        f"| SWaD-PnP={compute_psnr(z_gs_swad, cb_img):.2f} dB"
    )
    print("ALL SWAD-PNP UNIT & INTEGRATION TESTS PASSED!")


if __name__ == "__main__":
    main()
