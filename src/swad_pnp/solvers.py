"""Unified Plug-and-Play and classical solvers sharing identical schedules and frozen priors."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import torch

from swad_pnp.degradations import BlurOperator, DiagonalGainOperator, IdentityOperator, MaskedBlurOperator
from swad_pnp.drunet import DRUNet, GSDRUNetPrior
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise, pearson_kurtosis
from swad_pnp.homogenizer import fft_spectral_homogenize, wavelet_spectral_homogenize
from swad_pnp.splitting import solve_weighted_split


@dataclass
class PnPConfig:
    """Configuration enabling clean single-variable ablations across all solvers."""

    method: str = "swad_pnp"  # median_tv | direct | hqs | admm | dcpnpdp_fft | swad_pnp
    iters: int = 16
    sigma_start: float = 49.0 / 255.0
    sigma_end: float | None = None
    lambda_reg: float = 0.23
    # Clean single-variable ablation toggles for SWaD-PnP
    use_kurtosis_gate: bool = True
    use_irls_mask: bool = True
    use_spatial_sigma: bool = True
    use_var_split: bool = True
    use_wavelet_valley_ablation: bool = False
    cg_iters: int = 10
    cg_rtol: float = 1e-5
    split_iters: int = 3
    split_atol: float = 1e-5
    split_rtol: float = 1e-3
    split_measurement_box: bool = False


def _noise_schedule(iters: int, sigma_start: float, sigma_end: float) -> list[float]:
    """Log-linear geometric noise continuation schedule matching DPIR / PnP standards."""
    if iters <= 1:
        return [float(sigma_end)]
    s0 = max(float(sigma_start), float(sigma_end) * 1.2)
    s1 = max(float(sigma_end), 1e-4)
    vals = np.exp(np.linspace(math.log(s0), math.log(s1), iters))
    return [float(v) for v in vals]


def _chambolle_pock_tv_prox(v: torch.Tensor, weight: float, n_iters: int = 24) -> torch.Tensor:
    """Computes Chambolle (2004) dual TV proximal operator min_x 0.5||x - v||^2 + weight * TV(x)."""
    if weight <= 1e-8:
        return v.clamp(0.0, 1.0)
    px = torch.zeros_like(v)
    py = torch.zeros_like(v)
    tau = 0.12  # Strictly < 1/8 guarantees convergence of 2D divergence/gradient dual ascent
    v_scaled = v / float(weight)
    for _ in range(n_iters):
        div_p = torch.zeros_like(v)
        div_p[..., :-1, :] += px[..., :-1, :]
        div_p[..., 1:, :] -= px[..., :-1, :]
        div_p[..., :, :-1] += py[..., :, :-1]
        div_p[..., :, 1:] -= py[..., :, :-1]

        u = div_p - v_scaled
        gx = torch.zeros_like(v)
        gy = torch.zeros_like(v)
        gx[..., :-1, :] = u[..., 1:, :] - u[..., :-1, :]
        gy[..., :, :-1] = u[..., :, 1:] - u[..., :, :-1]

        norm_g = torch.sqrt(gx * gx + gy * gy)
        denom = 1.0 + tau * norm_g
        px = (px + tau * gx) / denom
        py = (py + tau * gy) / denom

    div_p = torch.zeros_like(v)
    div_p[..., :-1, :] += px[..., :-1, :]
    div_p[..., 1:, :] -= px[..., :-1, :]
    div_p[..., :, :-1] += py[..., :, :-1]
    div_p[..., :, 1:] -= py[..., :, :-1]
    return (v - float(weight) * div_p).clamp(0.0, 1.0)


@torch.no_grad()
def run_pnp_solver(
    y: torch.Tensor,
    op: BlurOperator | IdentityOperator | DiagonalGainOperator | MaskedBlurOperator,
    denoiser: DRUNet | GSDRUNetPrior,
    cfg: PnPConfig,
    known_sigma: float | None = None,
) -> tuple[torch.Tensor, dict[str, float]]:
    """Solves ``y = A(x) + mixed_noise`` zero-shot using an identical frozen denoiser prior."""
    is_blur = isinstance(op, (BlurOperator, MaskedBlurOperator))
    is_masked_op = isinstance(op, MaskedBlurOperator)
    base_blur = op.blur_op if is_masked_op else (op if isinstance(op, BlurOperator) else None)
    obs_mask = (op.obs_mask > 0.5) & torch.ones_like(y, dtype=torch.bool) if is_masked_op else torch.ones_like(y, dtype=torch.bool)
    if not torch.isfinite(y[obs_mask]).all():
        raise ValueError("Observed measurements must be finite.")
    y = torch.where(obs_mask, y, 0)
    if cfg.method == "swad_pnp" and cfg.split_measurement_box and not cfg.use_var_split:
        raise ValueError("CG solves the unboxed problem. Enable variable splitting for a measurement box.")

    # Pre-estimation: only ROAD-repair when using SWaD-PnP (with mask) or classical ROAD+TV
    use_mask = (cfg.method == "swad_pnp" and cfg.use_irls_mask) or (cfg.method == "median_tv")
    if use_mask:
        m1, yc1, imp_r = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=0.14, observed=obs_mask)
    else:
        m1 = obs_mask.to(y.dtype)
        yc1 = y
        imp_r = 0.0

    has_imp = cfg.method == "swad_pnp" and use_mask and (imp_r > 0.012 or not cfg.use_kurtosis_gate)
    # An inactive blur branch starts with the same reference estimate as HQS.
    use_repaired_fit = cfg.method == "median_tv" or has_imp or (use_mask and not is_blur)
    shot_a, _, sigma_est, sigma_map = estimate_poisson_gaussian_noise(
        yc1 if use_repaired_fit else y, m1 if use_repaired_fit else obs_mask,
    )
    sigma_ref = max(float(known_sigma) if known_sigma is not None else sigma_est, 2.0 / 255.0)

    # 1. Single-shot frozen Gaussian denoiser baseline
    if cfg.method == "direct":
        pred = denoiser.denoise(y, sigma_ref).clamp(0.0, 1.0)
        return pred, {"sigma_est": sigma_est, "imp_ratio": imp_r, "shot_a": shot_a, "prior_calls": 1}

    # 2. Pure Classical Statistical Baseline: ROAD Median + TV Splitting (no deep net)
    if cfg.method == "median_tv":
        if not is_blur:
            lam_tv = max(sigma_est * 0.85, 0.015)
            return _chambolle_pock_tv_prox(yc1, weight=lam_tv, n_iters=28), {
                "sigma_est": sigma_est,
                "imp_ratio": imp_r,
                "shot_a": shot_a,
            }
        x = yc1.clone()
        z = yc1.clone()
        s_aux = yc1.clone()
        d_split = torch.zeros_like(y)
        tv_w = max(sigma_est * 0.35, 0.008)
        for _ in range(cfg.iters):
            rho = 0.25
            beta = 2.0
            wy = m1 * yc1
            for _j in range(2):
                hx = base_blur.forward(x)
                s_aux = ((wy + beta * (hx + d_split)) / (m1 + beta)).clamp(0.0, 1.0)
                x = base_blur.solve_uniform_prox(s_aux - d_split, z, rho / beta)
                d_split = d_split + (base_blur.forward(x) - s_aux)
            z = _chambolle_pock_tv_prox(x, weight=tv_w / rho, n_iters=16)
        return z.clamp(0.0, 1.0), {"sigma_est": sigma_est, "imp_ratio": imp_r, "shot_a": shot_a}

    # 3. SWaD-PnP (Identity / Mixed-Noise Denoising branch)
    if cfg.method == "swad_pnp" and isinstance(op, IdentityOperator):
        cond0 = sigma_map.mean(dim=1, keepdim=True) if cfg.use_spatial_sigma else sigma_ref
        z = denoiser.denoise(yc1, cond0).clamp(0.0, 1.0)
        if not cfg.use_irls_mask:
            return z, {"sigma_est": sigma_est, "imp_ratio": imp_r, "shot_a": shot_a, "prior_calls": 1}
        mask = m1
        triggers = 0
        for k in range(3):
            resid = y - z
            kurt = pearson_kurtosis(resid, obs_mask) if cfg.use_kurtosis_gate else None

            y_inp = torch.where(mask > 0.5, y, z)
            _, _, sg_r, smap_r = estimate_poisson_gaussian_noise(y_inp, mask)
            sig_use = smap_r if cfg.use_spatial_sigma else torch.full_like(y, sg_r)
            if not cfg.use_kurtosis_gate or (kurt is not None and kurt > 3.8) or imp_r > 0.006:
                triggers += 1
                mask = ((resid.abs() <= 2.75 * sig_use.clamp(min=0.035)) & (m1 > 0.5)).to(y.dtype)
            y_clean_k = torch.where(mask > 0.5, y, z)
            shot_a, _, sg_clean, smap_clean = estimate_poisson_gaussian_noise(y_clean_k, mask)

            w_p = mask / sig_use.pow(2).clamp(min=1e-7)
            w_p = (w_p / w_p.mean().clamp(min=1e-6)).clamp(0.0, 4.0)
            v_k = (0.35 * w_p * y_clean_k + z) / (0.35 * w_p + 1.0)
            cond = smap_clean.mean(dim=1, keepdim=True) if cfg.use_spatial_sigma else sg_clean
            z = denoiser.denoise(v_k if k < 2 else y_clean_k, cond).clamp(0.0, 1.0)
        return z, {"sigma_est": sg_clean, "imp_ratio": 1.0 - float(mask.mean().item()), "shot_a": shot_a,
                   "residual_triggers": triggers, "prior_calls": 4}

    # 4. Iterative Deblurring / Masked Inversion Solvers (HQS, ADMM, DC-PnPDP FFT-SH, SWaD-PnP)
    sigma_end = cfg.sigma_end if cfg.sigma_end is not None else (
        max(7.65 / 255.0, sigma_ref * 0.85) if is_blur else max(3.0 / 255.0, sigma_ref * 0.9)
    )
    sched = _noise_schedule(cfg.iters, max(cfg.sigma_start, sigma_ref * 1.8), sigma_end)

    x = yc1.clone() if has_imp else y.clone()
    z = x.clone()
    u = torch.zeros_like(x)
    mask = m1 if has_imp else obs_mask.to(y.dtype)
    y_inp = yc1.clone() if has_imp else y.clone()
    smap_curr = sigma_map
    split_steps = split_subproblems = split_cap_hits = residual_triggers = 0
    last_split = None

    rho_prev: float | None = None
    for k, sig_d in enumerate(sched):
        if (
            cfg.method == "swad_pnp"
            and cfg.use_irls_mask
            and base_blur is not None
            and k > 0 and k % 4 == 0
        ):
            pred_y = base_blur.forward(z)
            resid = y - pred_y
            kurt = pearson_kurtosis(resid, obs_mask) if cfg.use_kurtosis_gate else None
            trigger = not cfg.use_kurtosis_gate or (kurt is not None and kurt > 4.2) or imp_r > 0.012

            if trigger:
                residual_triggers += 1
                has_imp = True
                res_ok = resid[mask > 0.5]
                mad_res = (float(1.4826 * (res_ok - res_ok.median()).abs().median())
                           if res_ok.numel() >= 64 else sigma_ref)
                loc_sig = torch.maximum(smap_curr, torch.full_like(smap_curr, max(mad_res, 0.02)))
                mask = ((resid.abs() <= 2.9 * loc_sig) & (obs_mask > 0.5)).to(y.dtype)
                y_inp = torch.where(mask > 0.5, y, pred_y)
                shot_a, _, sg_new, smap_curr = estimate_poisson_gaussian_noise(y_inp, mask)
                if known_sigma is None:
                    sigma_ref = max(sg_new, 4.0 / 255.0)

        rho = cfg.lambda_reg * (sigma_ref * sigma_ref) / max(sig_d * sig_d, 1e-8)
        if rho_prev is not None and cfg.method in {"admm", "dcpnpdp_fft"}:
            u = u * (rho_prev / rho)
        rho_prev = rho

        # --- Data Consistency Step ---
        if cfg.method == "swad_pnp":
            need_split = has_imp or is_masked_op or (cfg.use_spatial_sigma and shot_a >= 1e-3)
            if not need_split and base_blur is not None:
                x = base_blur.solve_uniform_prox(y, z, rho)
            elif base_blur is not None:
                w_map = mask
                if cfg.use_spatial_sigma:
                    inv_var = 1.0 / smap_curr.pow(2).clamp(min=1e-7)
                    vmean = (inv_var * mask).sum().clamp(min=1e-8) / mask.sum().clamp(min=1.0)
                    w_map = (mask * inv_var / vmean).clamp(0.0, 4.0)
                if cfg.use_var_split:
                    last_split = solve_weighted_split(
                        base_blur, y_inp, w_map, z, rho, max(4.0 * rho, 1.5), x,
                        max_iters=cfg.split_iters, measurement_box=cfg.split_measurement_box,
                        atol=cfg.split_atol, rtol=cfg.split_rtol,
                    )
                    x = last_split.image
                    split_subproblems += 1
                    split_steps += last_split.iterations
                    split_cap_hits += int(not last_split.converged)
                else:
                    x = base_blur.solve_weighted_prox(
                        y_inp, w_map, z, rho, x_init=x, cg_iters=cfg.cg_iters,
                        rtol=cfg.cg_rtol, clip=False,
                    )
            else:
                x = op.solve_weighted_prox(y_inp, mask, z, rho, x_init=x, cg_iters=cfg.cg_iters)
        else:
            x = op.solve_uniform_prox(y, z - u if cfg.method != "hqs" else z, rho)

        # --- Prior Interface Conditioning ---
        sig_cond: float | torch.Tensor = sig_d
        if cfg.method == "hqs":
            v_in = x
        elif cfg.method == "admm":
            v_in = x + u
        elif cfg.method == "dcpnpdp_fft":
            v_in = fft_spectral_homogenize(x + u, z, sigma_target=sig_d)
        elif cfg.method == "swad_pnp":
            v_in = x
            if cfg.use_wavelet_valley_ablation:
                v_in, sig_cond = wavelet_spectral_homogenize(
                    v_in, z, sigma_target=sig_d, sigma_map=(smap_curr if cfg.use_spatial_sigma else None), valley_noise_scale=1.0
                )
            elif cfg.use_spatial_sigma and (has_imp or shot_a >= 1e-3 or is_masked_op) and k >= cfg.iters // 2:
                s_sp = smap_curr.mean(dim=1, keepdim=True)
                s_ratio = (s_sp / s_sp.mean().clamp(min=1e-6)).clamp(0.75, 1.45)
                sig_cond = (sig_d * s_ratio).clamp(min=sig_d * 0.75, max=min(max(sig_d * 1.5, 0.2), 0.25))
        else:
            raise ValueError(f"Unknown solver method: {cfg.method}")

        z = denoiser.denoise(v_in.clamp(-0.2, 1.2), sig_cond).clamp(0.0, 1.0)
        if cfg.method in {"admm", "dcpnpdp_fft"}:
            u = u + (x - z)

    stats = {
        "sigma_est": sigma_ref,
        "imp_ratio": float((obs_mask & (mask <= 0.5)).sum() / obs_mask.sum().clamp(min=1)),
        "shot_a": shot_a,
        "prior_calls": len(sched),
        "residual_triggers": residual_triggers,
        "split_subproblems": split_subproblems,
        "split_steps": split_steps,
        "split_cap_hits": split_cap_hits,
    }
    if last_split is not None:
        stats["split_primal_norm"] = last_split.primal_norm
        stats["split_dual_norm"] = last_split.dual_norm
    return z.clamp(0.0, 1.0), stats
