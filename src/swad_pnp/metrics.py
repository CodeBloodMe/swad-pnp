"""Standardized evaluation metrics for inverse imaging benchmarks."""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F

from swad_pnp.wavelet import HaarWavelet2D


def compute_psnr(
    pred: torch.Tensor, target: torch.Tensor, data_range: float = 1.0
) -> float:
    """Computes mean batch PSNR in dB."""
    mse = (pred.clamp(0.0, 1.0) - target.clamp(0.0, 1.0)).pow(2).mean(dim=(1, 2, 3)).clamp(min=1e-12)
    psnr = 10.0 * torch.log10((data_range * data_range) / mse)
    return float(psnr.mean().item())


def compute_ssim(pred: torch.Tensor, target: torch.Tensor, window_size: int = 11) -> float:
    """Computes differentiable single-scale SSIM on [0, 1] RGB/gray tensors."""
    pred = pred.clamp(0.0, 1.0)
    target = target.clamp(0.0, 1.0)
    c = pred.shape[1]
    coords = torch.arange(window_size, dtype=pred.dtype, device=pred.device) - window_size // 2
    g = torch.exp(-(coords * coords) / (2.0 * 1.5 * 1.5))
    g = g / g.sum()
    window = torch.outer(g, g).view(1, 1, window_size, window_size).expand(c, 1, window_size, window_size)
    pad = window_size // 2

    mu1 = F.conv2d(pred, window, padding=pad, groups=c)
    mu2 = F.conv2d(target, window, padding=pad, groups=c)
    mu1_sq, mu2_sq, mu1_mu2 = mu1 * mu1, mu2 * mu2, mu1 * mu2

    sigma1_sq = F.conv2d(pred * pred, window, padding=pad, groups=c) - mu1_sq
    sigma2_sq = F.conv2d(target * target, window, padding=pad, groups=c) - mu2_sq
    sigma12 = F.conv2d(pred * target, window, padding=pad, groups=c) - mu1_mu2

    c1, c2 = 0.01**2, 0.03**2
    ssim_map = ((2.0 * mu1_mu2 + c1) * (2.0 * sigma12 + c2)) / (
        (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2)
    )
    return float(ssim_map.mean().item())


def compute_hf_error_ratio(pred: torch.Tensor, target: torch.Tensor) -> float:
    """Measures high-frequency diagonal error ratio (RMSE in HH relative to target HH energy)."""
    haar = HaarWavelet2D().to(device=pred.device)
    _, _, _, p_hh, _ = haar(pred.clamp(0.0, 1.0))
    _, _, _, t_hh, _ = haar(target.clamp(0.0, 1.0))
    err_energy = (p_hh - t_hh).pow(2).mean().clamp(min=1e-12)
    ref_energy = t_hh.pow(2).mean().clamp(min=1e-12)
    return float(math.sqrt((err_energy / ref_energy).item()))
