"""Physical linear operators (Gaussian/Motion blur, Identity, Illumination) and mixed sensor noise."""

from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn.functional as F


def gaussian_kernel_2d(ksize: int = 15, sigma_x: float = 1.6, sigma_y: float | None = None, angle_deg: float = 0.0) -> torch.Tensor:
    """Generates normalized 2D isotropic or anisotropic rotated Gaussian blur kernel."""
    sigma_y = sigma_x if sigma_y is None else sigma_y
    ax = torch.arange(ksize, dtype=torch.float32) - (ksize - 1) / 2.0
    yy, xx = torch.meshgrid(ax, ax, indexing="ij")
    theta = math.radians(angle_deg)
    xr = xx * math.cos(theta) + yy * math.sin(theta)
    yr = -xx * math.sin(theta) + yy * math.cos(theta)
    k = torch.exp(-0.5 * ((xr / sigma_x) ** 2 + (yr / sigma_y) ** 2))
    return (k / k.sum()).clamp(min=0.0)


def motion_kernel_2d(ksize: int = 19, angle_deg: float = 35.0, curvature: float = 0.25) -> torch.Tensor:
    """Generates curved deterministic camera-shake motion blur kernel summing cleanly to 1.0."""
    k = torch.zeros((ksize, ksize), dtype=torch.float32)
    c = (ksize - 1) / 2.0
    theta = math.radians(angle_deg)
    steps = 128
    ts = torch.linspace(-0.5, 0.5, steps)
    length = (ksize - 3) * 0.85
    for t in ts:
        u = t * length
        v = curvature * length * (t * t - 0.12)
        px = c + u * math.cos(theta) - v * math.sin(theta)
        py = c + u * math.sin(theta) + v * math.cos(theta)
        ix, iy = int(round(float(px.item()))), int(round(float(py.item())))
        if 0 <= ix < ksize and 0 <= iy < ksize:
            k[iy, ix] += 1.0
    # Slight subpixel antialiasing so OTF has smooth support
    k = F.avg_pool2d(F.pad(k.unsqueeze(0).unsqueeze(0), (1, 1, 1, 1)), 3, 1).squeeze()
    return k / k.sum()


def psf2otf(psf: torch.Tensor, h: int, w: int) -> torch.Tensor:
    """Converts spatial PSF [kh, kw] into centered 2D FFT optical transfer function [1, 1, H, W]."""
    kh, kw = psf.shape
    if not (0 < kh <= h and 0 < kw <= w):
        raise ValueError("The PSF must be nonempty and fit inside the circular domain.")
    pad = psf.new_zeros((h, w), dtype=torch.float64 if psf.dtype == torch.float64 else torch.float32)
    pad[:kh, :kw] = psf
    pad = torch.roll(pad, shifts=(-(kh // 2), -(kw // 2)), dims=(0, 1))
    return torch.fft.fft2(pad).unsqueeze(0).unsqueeze(0)


class BlurOperator:
    """Circular 2D convolution operator with exact FFT diagonalization & masked weighted CG solver."""

    def __init__(self, psf: torch.Tensor, h: int, w: int, device: torch.device) -> None:
        self.psf = psf.to(device=device)
        self.h = h
        self.w = w
        self.otf = psf2otf(self.psf, h, w)
        self.otf_conj = torch.conj(self.otf)
        self.abs_sq = self.otf.real.pow(2) + self.otf.imag.pow(2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.fft.ifft2(self.otf * torch.fft.fft2(x.to(self.otf.real.dtype))).real.to(dtype=x.dtype)

    def adjoint(self, y: torch.Tensor) -> torch.Tensor:
        return torch.fft.ifft2(self.otf_conj * torch.fft.fft2(y.to(self.otf.real.dtype))).real.to(dtype=y.dtype)

    def solve_uniform_prox(self, y: torch.Tensor, z_minus_u: torch.Tensor, rho: float) -> torch.Tensor:
        """Return the legacy clipped HQS update."""
        return self.solve_quadratic(y, z_minus_u, rho).clamp(0.0, 1.0)

    def solve_quadratic(self, y: torch.Tensor, center: torch.Tensor, rho: float) -> torch.Tensor:
        """Solve the unconstrained uniform quadratic using circular convolution."""
        if not math.isfinite(rho) or rho <= 0:
            raise ValueError("rho must be positive and finite.")
        dtype = self.otf.real.dtype
        rhs = self.otf_conj * torch.fft.fft2(y.to(dtype)) + rho * torch.fft.fft2(center.to(dtype))
        return torch.fft.ifft2(rhs / (self.abs_sq + rho)).real.to(y.dtype)

    def solve_weighted_prox(
        self,
        y: torch.Tensor,
        w_map: torch.Tensor,
        z_minus_u: torch.Tensor,
        rho: float,
        x_init: torch.Tensor,
        cg_iters: int = 10,
        *,
        clip: bool = True,
        rtol: float = 1e-5,
    ) -> torch.Tensor:
        """Solve the weighted quadratic by circulant-preconditioned CG."""
        if not math.isfinite(rho) or rho <= 0 or cg_iters < 1 or not math.isfinite(rtol) or rtol < 0:
            raise ValueError("Expected positive finite rho and CG iterations, and nonnegative finite rtol.")
        dtype = self.otf.real.dtype
        y_f = torch.where(w_map > 0, y, 0).to(dtype)
        w_f = w_map.to(dtype)
        target = z_minus_u.to(dtype)
        b_rhs = self.adjoint(w_f * y_f) + float(rho) * target

        def _matvec(v: torch.Tensor) -> torch.Tensor:
            return self.adjoint(w_f * self.forward(v)) + float(rho) * v

        # Diagonal preconditioner approximates A^T W A + rho*I using mean spatial weight
        w_mean = w_f.mean(dim=(-2, -1), keepdim=True)
        precond_otf = w_mean * self.abs_sq + float(rho)

        def _precond(r_vec: torch.Tensor) -> torch.Tensor:
            return torch.fft.ifft2(torch.fft.fft2(r_vec) / precond_otf).real

        x = x_init.to(dtype)
        r = b_rhs - _matvec(x)
        tolerance = rtol * torch.linalg.vector_norm(b_rhs, dim=(-2, -1), keepdim=True)
        z = _precond(r)
        p = z.clone()
        rz_old = (r * z).sum(dim=(-2, -1), keepdim=True)

        for _ in range(cg_iters):
            ap = _matvec(p)
            denom = (p * ap).sum(dim=(-2, -1), keepdim=True)
            active = (torch.linalg.vector_norm(r, dim=(-2, -1), keepdim=True) > tolerance) & (denom > 0)
            if not active.any():
                break
            alpha = torch.where(active, rz_old / torch.where(active, denom, 1), 0)
            x = x + alpha * p
            r = r - alpha * ap
            z = _precond(r)
            rz_new = (r * z).sum(dim=(-2, -1), keepdim=True)
            beta = torch.where(active, rz_new / torch.where(active, rz_old, 1), 0)
            p = z + beta * p
            rz_old = rz_new

        return (x.clamp(0.0, 1.0) if clip else x).to(dtype=y.dtype)


class IdentityOperator:
    """Identity degradation H = I with exact elementwise closed-form weighted solver."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x

    def adjoint(self, y: torch.Tensor) -> torch.Tensor:
        return y

    def solve_uniform_prox(self, y: torch.Tensor, z_minus_u: torch.Tensor, rho: float) -> torch.Tensor:
        return ((y.float() + float(rho) * z_minus_u.float()) / (1.0 + float(rho))).clamp(0.0, 1.0).to(dtype=y.dtype)

    def solve_weighted_prox(
        self,
        y: torch.Tensor,
        w_map: torch.Tensor,
        z_minus_u: torch.Tensor,
        rho: float,
        x_init: torch.Tensor | None = None,
        cg_iters: int = 1,
    ) -> torch.Tensor:
        w_f = w_map.float()
        x = (w_f * y.float() + float(rho) * z_minus_u.float()) / (w_f + float(rho)).clamp(min=1e-8)
        return x.clamp(0.0, 1.0).to(dtype=y.dtype)


class DiagonalGainOperator:
    """Per-pixel Retinex illumination scaling H(x) = L * x with closed-form diagonal inversion."""

    def __init__(self, illum: torch.Tensor) -> None:
        self.illum = illum.float().clamp(min=0.05, max=1.0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return (self.illum * x.float()).to(dtype=x.dtype)

    def adjoint(self, y: torch.Tensor) -> torch.Tensor:
        return (self.illum * y.float()).to(dtype=y.dtype)

    def solve_uniform_prox(self, y: torch.Tensor, z_minus_u: torch.Tensor, rho: float) -> torch.Tensor:
        l_sq = self.illum * self.illum
        x = (self.illum * y.float() + float(rho) * z_minus_u.float()) / (l_sq + float(rho))
        return x.clamp(0.0, 1.0).to(dtype=y.dtype)

    def solve_weighted_prox(
        self,
        y: torch.Tensor,
        w_map: torch.Tensor,
        z_minus_u: torch.Tensor,
        rho: float,
        x_init: torch.Tensor | None = None,
        cg_iters: int = 1,
    ) -> torch.Tensor:
        w_f = w_map.float()
        x = (w_f * self.illum * y.float() + float(rho) * z_minus_u.float()) / (w_f * self.illum * self.illum + float(rho)).clamp(min=1e-8)
        return x.clamp(0.0, 1.0).to(dtype=y.dtype)


class MaskedBlurOperator:
    """Incomplete-measurement blurred forward operator ``A(x) = M_obs * (H x)`` (e.g. dead/occluded pixels)."""

    def __init__(self, blur_op: BlurOperator, obs_mask: torch.Tensor) -> None:
        self.blur_op = blur_op
        self.obs_mask = obs_mask.to(dtype=torch.float32)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return (self.obs_mask * self.blur_op.forward(x)).to(dtype=x.dtype)

    def adjoint(self, y: torch.Tensor) -> torch.Tensor:
        return self.blur_op.adjoint(self.obs_mask * y.float()).to(dtype=y.dtype)

    def solve_uniform_prox(self, y: torch.Tensor, z_minus_u: torch.Tensor, rho: float) -> torch.Tensor:
        """Solves ``0.5||M_obs*(Hx - y)||^2 + 0.5*rho||x - (z-u)||^2`` via Jacobi-CG."""
        return self.blur_op.solve_weighted_prox(y, self.obs_mask, z_minus_u, rho, x_init=z_minus_u, cg_iters=10)

    def solve_weighted_prox(
        self,
        y: torch.Tensor,
        w_map: torch.Tensor,
        z_minus_u: torch.Tensor,
        rho: float,
        x_init: torch.Tensor | None = None,
        cg_iters: int = 10,
    ) -> torch.Tensor:
        eff_w = self.obs_mask * w_map.float()
        return self.blur_op.solve_weighted_prox(
            y, eff_w, z_minus_u, rho, x_init=(z_minus_u if x_init is None else x_init), cg_iters=cg_iters
        )


def corrupt_image(
    clean: torch.Tensor,
    op: BlurOperator | IdentityOperator | DiagonalGainOperator,
    gaussian_sigma: float = 0.0,
    poisson_peak: float | None = None,
    impulse_prob: float = 0.0,
    impulse_mode: str = "sp",
    seed: int = 42,
) -> torch.Tensor:
    """Applies reproducible physical forward blur + Poisson shot + Gaussian read + Impulse noise."""
    gen = torch.Generator(device=clean.device).manual_seed(seed)
    base = op.forward(clean).clamp(0.0, 1.0)
    noisy = base.clone()

    if poisson_peak is not None and poisson_peak > 0.0:
        lam = (noisy * float(poisson_peak)).clamp(min=0.0)
        # Use CPU generator fallback if needed since torch.poisson ignores CUDA generator in some builds
        lam_cpu = lam.cpu()
        gen_cpu = torch.Generator().manual_seed(seed)
        shot_cpu = torch.poisson(lam_cpu, generator=gen_cpu) / float(poisson_peak)
        noisy = shot_cpu.to(device=clean.device, dtype=clean.dtype)

    if gaussian_sigma > 0.0:
        n_g = torch.randn(noisy.shape, generator=gen, device=clean.device, dtype=clean.dtype)
        noisy = noisy + float(gaussian_sigma) * n_g

    noisy = noisy.clamp(0.0, 1.0)

    if impulse_prob > 0.0:
        p_draw = torch.rand(noisy.shape, generator=gen, device=clean.device, dtype=clean.dtype)
        mask_imp = p_draw < float(impulse_prob)
        if impulse_mode == "sp":
            coin = torch.rand(noisy.shape, generator=gen, device=clean.device, dtype=clean.dtype)
            sp_vals = torch.where(coin < 0.5, torch.zeros_like(noisy), torch.ones_like(noisy))
            noisy = torch.where(mask_imp, sp_vals, noisy)
        else:
            rand_vals = torch.rand(noisy.shape, generator=gen, device=clean.device, dtype=clean.dtype)
            noisy = torch.where(mask_imp, rand_vals, noisy)

    return noisy.clamp(0.0, 1.0)
