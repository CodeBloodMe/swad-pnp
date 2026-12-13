"""Observation-only repair selection for fully observed RGB denoising."""
from dataclasses import dataclass

import torch

from .estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise


@dataclass(frozen=True)
class RepairDecision:
    repair: bool
    reason: str
    proxy_gain: float = 0.0
    block_se: float = 0.0


def probe_inputs(y):
    """Hold out every fourth row/column intersection, jointly across colors."""
    if y.ndim != 4 or y.shape[:2] != (1, 3) or min(y.shape[-2:]) < 32:
        raise ValueError("Expected one fully observed RGB image of at least 32 by 32.")
    h, w = y.shape[-2:]
    # Multiples of eight suit the prior and give equally sized score quadrants.
    th, tw = min(128, h // 8 * 8), min(128, w // 8 * 8)
    top, left = (h - th) // 2, (w - tw) // 2
    tile = y[..., top:top + th, left:left + tw]
    masked = tile.clone()
    sites = (..., slice(2, None, 4), slice(2, None, 4))
    masked[sites] = (tile[..., 1::4, 2::4] + tile[..., 3::4, 2::4]
                     + tile[..., 2::4, 1::4] + tile[..., 2::4, 3::4]) / 4
    return masked, tile[sites]


@torch.inference_mode()
def decide_repair(y, prior, standardized_kurtosis):
    """Choose the raw or ROAD target before continuing the common HQS pilot."""
    if standardized_kurtosis is not None and standardized_kurtosis > 5:
        return RepairDecision(True, "kurtosis")
    masked, witness = probe_inputs(y)
    _, repaired, _ = detect_impulse_outliers(masked, k_mad=4.6, min_road_thresh=0.14)
    _, _, sigma, _ = estimate_poisson_gaussian_noise(masked)
    level = max(3 / 255, 0.9 * sigma)
    raw = prior.denoise(masked, level).clamp(0, 1)[..., 2::4, 2::4]
    road = prior.denoise(repaired, level).clamp(0, 1)[..., 2::4, 2::4]
    gain = (raw - witness).square() - (road - witness).square()
    blocks = torch.stack([quadrant.mean() for half in gain.chunk(2, -2)
                          for quadrant in half.chunk(2, -1)])
    mean, se = blocks.mean().item(), (blocks.std() / 2).item()
    return RepairDecision(mean > se, "probe", mean, se)
