"""Prospective synthetic benchmark with separately seeded corruption components."""

from dataclasses import dataclass
import hashlib
import math

import torch

from swad_pnp.degradations import BlurOperator, IdentityOperator


@dataclass(frozen=True)
class Corruption:
    observation: torch.Tensor
    observed: torch.Tensor
    impulse: torch.Tensor
    clipped: torch.Tensor
    signal: torch.Tensor
    shot_error: torch.Tensor
    read_error: torch.Tensor
    shot_gain: float
    read_variance: float

    @property
    def variance(self) -> torch.Tensor:
        """Conditional variance before clipping and impulse replacement."""
        return self.shot_gain * self.signal + self.read_variance


def _generator(seed: int, component: str) -> torch.Generator:
    stream = hashlib.sha256(f"swad-pnp-v1/{seed}/{component}".encode()).digest()
    return torch.Generator().manual_seed(int.from_bytes(stream[:8], "big"))


@torch.no_grad()
def simulate_corruption(
    clean: torch.Tensor,
    operator: BlurOperator | IdentityOperator,
    *,
    seed: int,
    gaussian_sigma: float = 0.0,
    poisson_peak: float | None = None,
    impulse_rate: float = 0.0,
    impulse_mode: str = "sp",
    missing_rate: float = 0.0,
) -> Corruption:
    """Draw shot, read, clipping, impulses, then missingness; return ground truth.

    Random draws happen on CPU with independent component streams. Missingness
    is common across RGB channels. Impulses replace individual channel values.
    Seed equality is meaningful within a pinned PyTorch version.
    """
    if not isinstance(operator, (BlurOperator, IdentityOperator)):
        raise TypeError("Pass the underlying unmasked blur or identity operator.")
    if clean.ndim != 4 or not clean.is_floating_point() or clean.numel() == 0:
        raise ValueError("Expected a nonempty floating point BCHW clean image.")
    if not torch.isfinite(clean).all() or (clean < 0).any() or (clean > 1).any():
        raise ValueError("Clean intensities must be finite and in [0, 1].")
    if not math.isfinite(gaussian_sigma) or gaussian_sigma < 0:
        raise ValueError("Gaussian sigma must be finite and nonnegative.")
    if poisson_peak is not None and (not math.isfinite(poisson_peak) or poisson_peak <= 0):
        raise ValueError("Poisson peak must be positive and finite.")
    if not (0 <= impulse_rate <= 1 and 0 <= missing_rate <= 1):
        raise ValueError("Corruption probabilities must be in [0, 1].")
    if impulse_mode not in {"sp", "rand"}:
        raise ValueError("Impulse mode must be 'sp' or 'rand'.")

    signal = operator.forward(clean).to(device="cpu", dtype=torch.float64).clamp(0, 1)
    if poisson_peak is None:
        shot_gain = 0.0
        shot_error = torch.zeros_like(signal)
    else:
        shot_gain = 1.0 / poisson_peak
        counts = torch.poisson(signal * poisson_peak, generator=_generator(seed, "shot"))
        shot_error = counts / poisson_peak - signal
    read_error = gaussian_sigma * torch.randn(signal.shape, dtype=signal.dtype, generator=_generator(seed, "read"))
    noisy = signal + shot_error + read_error
    clipped = (noisy < 0) | (noisy > 1)
    impulse = torch.rand(noisy.shape, generator=_generator(seed, "impulse_support")) < impulse_rate
    replacement = torch.rand(noisy.shape, dtype=noisy.dtype, generator=_generator(seed, "impulse_value"))
    if impulse_mode == "sp":
        replacement = (replacement >= 0.5).to(noisy.dtype)
    b, _, h, w = noisy.shape
    observed = torch.rand((b, 1, h, w), generator=_generator(seed, "missing")) >= missing_rate
    observation = torch.where(observed, torch.where(impulse, replacement, noisy.clamp(0, 1)), 0)
    return Corruption(observation.to(clean), observed.to(clean.device), impulse.to(clean.device),
                      clipped.to(clean.device), signal.to(clean), shot_error.to(clean), read_error.to(clean),
                      shot_gain, gaussian_sigma**2)
