"""Training-free single-image blind impulse detection and Poisson-Gaussian noise estimation."""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F

from swad_pnp.wavelet import HaarWavelet2D


def detect_impulse_outliers(
    y: torch.Tensor,
    k_mad: float = 5.8,
    min_road_thresh: float = 0.18,
    clip_tol: float = 5e-4,
) -> tuple[torch.Tensor, torch.Tensor, float]:
    """Detects single-frame sparse impulse / salt-and-pepper outliers via 8-neighbor ROAD_4 rank statistics."""
    b, c, h, w = y.shape
    pad = F.pad(y, (1, 1, 1, 1), mode="reflect")
    patches = pad.unfold(2, 3, 1).unfold(3, 3, 1)  # [B, C, H, W, 3, 3]
    flat = patches.reshape(b, c, h, w, 9)
    neighbors = torch.cat([flat[..., :4], flat[..., 5:]], dim=-1)  # [B, C, H, W, 8]
    med3 = neighbors.median(dim=-1).values

    # ROAD_4: mean of 4 smallest neighbor differences; preserves 1px edges & corners cleanly
    diffs = (y.unsqueeze(-1) - neighbors).abs()
    smallest4, _ = diffs.topk(k=4, dim=-1, largest=False)
    road4 = smallest4.mean(dim=-1)

    med_road = road4.median(dim=-1, keepdim=True).values.median(dim=-2, keepdim=True).values
    mad_road = (road4 - med_road).abs().median(dim=-1, keepdim=True).values.median(dim=-2, keepdim=True).values
    sigma_road = 1.4826 * mad_road
    adaptive_thresh = (med_road + k_mad * sigma_road).clamp(min=min_road_thresh)

    is_road_outlier = road4 > adaptive_thresh
    sat_diff = torch.maximum(med_road + 4.5 * sigma_road, torch.full_like(med_road, 0.24))
    is_sat_outlier = ((y <= clip_tol) | (y >= 1.0 - clip_tol)) & (road4 > sat_diff)
    is_outlier = is_road_outlier | is_sat_outlier

    valid_mask = (~is_outlier).to(dtype=y.dtype)
    y_repaired = torch.where(is_outlier, med3, y)
    impulse_ratio = float(is_outlier.float().mean().item())
    return valid_mask, y_repaired, impulse_ratio


def _smooth_intensity(y: torch.Tensor) -> torch.Tensor:
    """Computes smooth 5x5 local mean intensity while preserving spatial boundaries."""
    b, c, h, w = y.shape
    y_pad = F.pad(y, (2, 2, 2, 2), mode="reflect")
    return F.avg_pool2d(y_pad, kernel_size=5, stride=1)


def estimate_poisson_gaussian_noise(
    y: torch.Tensor,
    valid_mask: torch.Tensor | None = None,
) -> tuple[float, float, float, torch.Tensor]:
    """Estimates signal-dependent shot (a) + signal-independent read (b) noise variance cleanly.

    Uses Donoho-Johnstone MAD across orthonormal Haar ``HH_1`` subband conditioned on local
    intensity bins: ``Var(noise | I) = a * I + b``, clamped to physical non-negative bounds.

    Returns:
        shot_a: Estimated Poisson shot gain ``a >= 0``.
        read_b: Estimated Gaussian read variance ``b >= 0``.
        sigma_global: Global equivalent AWGN std on ``[0, 1]`` scale.
        sigma_map: Per-pixel estimated noise std map ``[B, C, H, W]``.
    """
    haar = HaarWavelet2D().to(device=y.device, dtype=y.dtype)
    ll, _, _, hh, _ = haar(y)
    # Orthogonal Haar scales mean intensity by factor 2 in LL -> divide by 2.0 for [0, 1] base
    base_ll = (ll * 0.5).clamp(0.0, 1.0)

    if valid_mask is not None:
        pad_m = F.pad(valid_mask, (0, valid_mask.shape[-1] % 2, 0, valid_mask.shape[-2] % 2), mode="replicate")
        m_sub = F.avg_pool2d(pad_m, kernel_size=2, stride=2) > 0.99
    else:
        m_sub = torch.ones_like(hh, dtype=torch.bool)

    hh_valid = hh[m_sub]
    if hh_valid.numel() < 64:
        hh_valid = hh.reshape(-1)
    med_hh = hh_valid.median()
    sigma_global = float((1.4826 * (hh_valid - med_hh).abs().median()).clamp(min=1e-4, max=0.5).item())

    # Fit Var(I) = a * I + b across 8 intensity quantile bins using robust per-bin MAD
    base_valid = base_ll[m_sub] if m_sub.sum() >= 128 else base_ll.reshape(-1)
    hh_flat = hh[m_sub] if m_sub.sum() >= 128 else hh.reshape(-1)

    shot_a = 0.0
    read_b = sigma_global * sigma_global
    qs = torch.linspace(0.0, 1.0, 9, device=y.device, dtype=y.dtype)
    edges = torch.quantile(base_valid, qs)
    xs, ys_var = [], []
    for i in range(8):
        lo, hi = edges[i], edges[i + 1]
        sel = (base_valid >= lo) & (base_valid <= hi if i == 7 else base_valid < hi)
        if int(sel.sum().item()) >= 32:
            vals = hh_flat[sel]
            s_bin = 1.4826 * (vals - vals.median()).abs().median()
            xs.append(float(base_valid[sel].mean().item()))
            ys_var.append(float((s_bin * s_bin).item()))

    if len(xs) >= 3:
        x_t = torch.tensor(xs, dtype=torch.float64)
        v_t = torch.tensor(ys_var, dtype=torch.float64)
        vx = x_t - x_t.mean()
        denom = float((vx * vx).sum().item())
        if denom > 1e-8:
            slope = float(((vx * (v_t - v_t.mean())).sum() / denom).item())
            shot_a = max(0.0, slope)
            read_b = max(1e-8, float(v_t.mean().item()) - shot_a * float(x_t.mean().item()))

    # Only trust significant positive shot slope (avoid spurious slope on tiny AWGN)
    if shot_a < 1e-4:
        shot_a = 0.0
        read_b = max(1e-8, sigma_global * sigma_global)

    y_smooth = _smooth_intensity(y).clamp(0.0, 1.0)
    sigma_map = torch.sqrt((shot_a * y_smooth + read_b).clamp(min=1e-8, max=0.25))
    return shot_a, read_b, sigma_global, sigma_map


def generalized_anscombe_forward(x: torch.Tensor, shot_a: float, read_b: float) -> torch.Tensor:
    """Applies closed-form Generalized Anscombe Transform stabilizing shot+read variance to ~1.0."""
    if shot_a <= 1e-5:
        sigma = math.sqrt(max(read_b, 1e-8))
        return x / sigma
    z = (x / shot_a) + (3.0 / 8.0) + (read_b / (shot_a * shot_a))
    return 2.0 * torch.sqrt(z.clamp(min=1e-8))


def generalized_anscombe_inverse(y_vst: torch.Tensor, shot_a: float, read_b: float) -> torch.Tensor:
    """Applies unbiased asymptotic inverse Generalized Anscombe Transform returning [0, 1] domain."""
    if shot_a <= 1e-5:
        sigma = math.sqrt(max(read_b, 1e-8))
        return (y_vst * sigma).clamp(0.0, 1.0)
    t = (y_vst * 0.5).clamp(min=1e-4)
    # Makitalo-Foi closed-form asymptotic approximation correcting Poisson bias
    inv = (t * t + 0.25 * math.sqrt(1.5) / t - 1.375 / (t * t) + 0.625 * math.sqrt(1.5) / (t * t * t) - 0.125 - (read_b / (shot_a * shot_a)))
    return (inv * shot_a).clamp(0.0, 1.0)
