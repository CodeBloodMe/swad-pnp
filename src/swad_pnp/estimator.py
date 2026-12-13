"""Training-free single-image blind impulse detection and Poisson-Gaussian noise estimation."""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F

from swad_pnp.wavelet import HaarWavelet2D


def _valid_samples(y: torch.Tensor, mask: torch.Tensor | None) -> torch.Tensor:
    finite = torch.isfinite(y)
    return finite if mask is None else finite & (mask > 0.5)


def pearson_kurtosis(
    residual: torch.Tensor, mask: torch.Tensor | None = None, *, min_samples: int = 64
) -> float | None:
    """Return the empirical Pearson moment ratio on finite valid samples."""
    values = residual[_valid_samples(residual, mask)].float()
    if values.numel() < min_samples:
        return None
    centered = values - values.mean()
    scale = centered.abs().amax()
    if scale <= 1e-6:
        return None
    squared = (centered / scale).square()
    return float((squared.square().mean() / squared.mean().square()).item())


def _neighbor_samples(y: torch.Tensor, radius: int) -> torch.Tensor:
    h, w = y.shape[-2:]
    mode = "reflect" if min(h, w) > radius else "replicate"
    pad = F.pad(y, (radius,) * 4, mode=mode)
    size = 2 * radius + 1
    flat = pad.unfold(2, size, 1).unfold(3, size, 1).flatten(-2)
    mid = size * size // 2
    return torch.cat([flat[..., :mid], flat[..., mid + 1:]], dim=-1)


def detect_impulse_outliers(
    y: torch.Tensor,
    k_mad: float = 5.8,
    min_road_thresh: float = 0.18,
    clip_tol: float = 5e-4,
    *,
    observed: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor, float]:
    """Detects single-frame sparse impulse / salt-and-pepper outliers via 8-neighbor ROAD_4 rank statistics."""
    valid = _valid_samples(y, observed)
    neighbors = _neighbor_samples(torch.where(valid, y, torch.nan), 1)

    # ROAD_4: mean of 4 smallest neighbor differences; preserves 1px edges & corners cleanly
    diffs = (torch.where(valid, y, 0).unsqueeze(-1) - neighbors).abs()
    smallest4 = diffs.nan_to_num(nan=torch.inf).topk(k=4, dim=-1, largest=False).values
    road4 = smallest4.mean(dim=-1)

    eligible = valid & torch.isfinite(road4)
    scores = torch.where(eligible, road4, torch.nan).flatten(2)
    med_road = scores.nanmedian(dim=-1, keepdim=True).values
    mad_road = (scores - med_road).abs().nanmedian(dim=-1, keepdim=True).values
    med_road = med_road.unsqueeze(-1).nan_to_num()
    mad_road = mad_road.unsqueeze(-1).nan_to_num()
    sigma_road = 1.4826 * mad_road
    adaptive_thresh = (med_road + k_mad * sigma_road).clamp(min=min_road_thresh)

    is_road_outlier = road4 > adaptive_thresh
    sat_diff = torch.maximum(med_road + 4.5 * sigma_road, torch.full_like(med_road, 0.24))
    is_sat_outlier = ((y <= clip_tol) | (y >= 1.0 - clip_tol)) & (road4 > sat_diff)
    is_outlier = eligible & (is_road_outlier | is_sat_outlier)

    valid_mask = (valid & ~is_outlier).to(y.dtype)
    med3 = neighbors.nanmedian(dim=-1).values
    y_repaired = torch.where(valid & ~is_outlier, y, med3.nan_to_num(nan=0.5))
    impulse_ratio = float((is_outlier.sum() / valid.sum().clamp(min=1)).item())
    return valid_mask, y_repaired, impulse_ratio


def _smooth_intensity(y: torch.Tensor, valid: torch.Tensor) -> torch.Tensor:
    """Compute local means on observed support with a per-channel fallback."""
    mode = "reflect" if min(y.shape[-2:]) > 2 else "replicate"
    data = torch.where(valid, y, 0)
    totals = F.avg_pool2d(F.pad(data, (2,) * 4, mode=mode), 5, 1)
    counts = F.avg_pool2d(F.pad(valid.to(y.dtype), (2,) * 4, mode=mode), 5, 1)
    n = valid.sum(dim=(-1, -2), keepdim=True)
    fallback = torch.where(n > 0, data.sum(dim=(-1, -2), keepdim=True) / n.clamp(min=1), 0.5)
    return torch.where(counts > 0, totals / counts.clamp(min=0.04), fallback)


def estimate_poisson_gaussian_noise(
    y: torch.Tensor,
    valid_mask: torch.Tensor | None = None,
    *,
    fallback_sigma: float = 2.0 / 255.0,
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
    if not math.isfinite(fallback_sigma) or not 1e-4 <= fallback_sigma <= 0.5:
        raise ValueError("fallback_sigma must be in [1e-4, 0.5].")
    valid = _valid_samples(y, valid_mask)
    haar = HaarWavelet2D().to(device=y.device, dtype=y.dtype)
    ll, _, _, hh, _ = haar(torch.where(valid, y, 0))
    # Orthogonal Haar scales mean intensity by factor 2 in LL -> divide by 2.0 for [0, 1] base
    base_ll = (ll * 0.5).clamp(0.0, 1.0)

    h, w = y.shape[-2:]
    # Exclude padded blocks so every retained coefficient represents four observations.
    pad_m = F.pad(valid.to(y.dtype), (0, w % 2, 0, h % 2))
    m_sub = F.avg_pool2d(pad_m, kernel_size=2, stride=2) > 0.99

    hh_valid = hh[m_sub]
    if hh_valid.numel() < 64:
        return 0.0, fallback_sigma**2, fallback_sigma, torch.full_like(y, fallback_sigma)
    med_hh = hh_valid.median()
    sigma_global = float((1.4826 * (hh_valid - med_hh).abs().median()).clamp(min=1e-4, max=0.5).item())

    # Fit Var(I) = a * I + b across 8 intensity quantile bins using robust per-bin MAD
    base_valid = base_ll[m_sub]

    shot_a = 0.0
    read_b = sigma_global * sigma_global
    # Sort once rather than using torch.quantile's input-size-limited path.
    sorted_base = base_valid.sort().values
    ranks = torch.linspace(0, sorted_base.numel() - 1, 9, device=y.device, dtype=torch.float64)
    edges = torch.lerp(sorted_base[ranks.floor().long()], sorted_base[ranks.ceil().long()],
                       ranks.frac().to(y.dtype))
    xs, ys_var = [], []
    for i in range(8):
        lo, hi = edges[i], edges[i + 1]
        sel = (base_valid >= lo) & (base_valid <= hi if i == 7 else base_valid < hi)
        if int(sel.sum().item()) >= 32:
            vals = hh_valid[sel]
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
            intercept = float(v_t.mean() - slope * x_t.mean())
            if slope >= 0 and intercept >= 1e-8:
                shot_a, read_b = slope, intercept
            else:
                # With an infeasible OLS fit the optimum lies on one of the two boundaries.
                axis_b = max(1e-8, float(v_t.mean()))
                axis_a = max(0.0, float(x_t @ (v_t - 1e-8) / (x_t @ x_t)))
                if (axis_a * x_t + 1e-8 - v_t).square().sum() < (axis_b - v_t).square().sum():
                    shot_a, read_b = axis_a, 1e-8
                else:
                    read_b = axis_b

    # Only trust significant positive shot slope (avoid spurious slope on tiny AWGN)
    if shot_a < 1e-4:
        shot_a = 0.0
        read_b = max(1e-8, sigma_global * sigma_global)

    y_smooth = _smooth_intensity(y, valid).clamp(0.0, 1.0)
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
