"""Spectral Homogenization modules comparing ICML 2026 FFT-SH against Two-Sided Wavelet-SH."""

from __future__ import annotations

import torch
import torch.nn.functional as F

from swad_pnp.wavelet import HaarWavelet2D


def fft_spectral_homogenize(
    v: torch.Tensor,
    z_prev: torch.Tensor,
    sigma_target: float,
    eps: float = 1e-8,
    kernel_size: int = 5,
) -> torch.Tensor:
    """Faithful PyTorch implementation of DC-PnPDP Spectral Homogenization (ICML 2026, Eqs. 11-15).

    Modulates structured ADMM dual residuals via global FFT deficit estimation:
      r = v - z_prev
      S_r(w) = smooth(|F(r)(w)|^2)
      DeltaS(w) = max(eps, sigma_target^2 * H * W - S_r(w))
      xi = F^-1(sqrt(DeltaS(w)) * exp(i * angle(F(n))))
      return v + xi
    """
    _, _, h, w = v.shape
    r = (v - z_prev).float()
    fft_r = torch.fft.fft2(r)
    psd = fft_r.real.pow(2) + fft_r.imag.pow(2)

    # Localized spectral smoothing kernel K_delta in frequency plane (circular pad)
    pad = kernel_size // 2
    psd_smooth = F.avg_pool2d(
        F.pad(psd, (pad, pad, pad, pad), mode="circular"),
        kernel_size=kernel_size,
        stride=1,
    )
    target_psd = (sigma_target * sigma_target) * float(h * w)
    delta_s = (target_psd - psd_smooth).clamp(min=eps)

    noise = torch.randn_like(r)
    fft_n = torch.fft.fft2(noise)
    unit_phase = fft_n / (fft_n.abs().clamp(min=1e-8))
    xi = torch.fft.ifft2(torch.sqrt(delta_s) * unit_phase).real
    return (v.float() + xi).to(dtype=v.dtype)


def _local_subband_energy(
    band: torch.Tensor, kernel_hw: tuple[int, int]
) -> torch.Tensor:
    """Estimates spatially local second-moment residual power along subband orientation."""
    kh, kw = kernel_hw
    pad = (kw // 2, kw // 2, kh // 2, kh // 2)
    sq = band * band
    return F.avg_pool2d(F.pad(sq, pad, mode="reflect"), kernel_size=(kh, kw), stride=1)


def wavelet_spectral_homogenize(
    v: torch.Tensor,
    z_prev: torch.Tensor,
    sigma_target: float,
    sigma_map: torch.Tensor | None = None,
    two_sided: bool = True,
    band_asymmetric: bool = True,
    damping_strength: float = 0.65,
    valley_noise_scale: float = 0.0,
    eps: float = 1e-8,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Spatially-Adaptive Two-Sided Wavelet-Band Homogenization & Conditioning (SWaD-PnP).

    Unlike DC-PnPDP (ICML 2026) which injects stochastic FFT noise assuming diffusion
    posterior sampling, deterministic MAP denoisers (DRUNet) degrade when uncalibrated
    white noise is dumped onto clean iterates. Instead, SWaD-PnP:
      1. Decomposes dual residual ``r = v - z_prev`` into orthonormal Haar bands ``{LL, LH, HL, HH}``.
      2. **Suppresses colored high-frequency ringing surpluses** via orientation-aware local
         Wiener damping (preserving sharp semantic edges via robust MAD separation).
      3. **Computes an empirical spatially adaptive noise map** ``cond_map`` blending the
         physical Poisson-Gaussian estimate ``sigma_map`` with empirical dual-residual
         dispersion so DRUNet adapts smoothly across bright, dark, and ringing regions.

    Returns:
        v_homog: Wavelet-homogenized iterate ``[B, C, H, W]``.
        cond_map: Spatially adaptive conditioning noise std ``[B, 1, H, W]`` for DRUNet.
    """
    haar = HaarWavelet2D().to(device=v.device, dtype=torch.float32)
    v_f = v.float()
    r = (v - z_prev).float()

    r_ll, r_lh, r_hl, r_hh, orig_hw = haar(r)
    target_var = sigma_target * sigma_target

    if sigma_map is not None:
        s_pad = F.pad(
            sigma_map.float().pow(2),
            (0, sigma_map.shape[-1] % 2, 0, sigma_map.shape[-2] % 2),
            mode="replicate",
        )
        loc_var = F.avg_pool2d(s_pad, kernel_size=2, stride=2)
        target_map = torch.maximum(loc_var, torch.full_like(loc_var, target_var * 0.35))
    else:
        target_map = r_hh.new_full(r_hh.shape, target_var)

    k_lh = (3, 7) if band_asymmetric else (5, 5)
    k_hl = (7, 3) if band_asymmetric else (5, 5)
    k_hh = (5, 5)

    def _homogenize_hf_band(band: torch.Tensor, k_hw: tuple[int, int]) -> tuple[torch.Tensor, torch.Tensor]:
        local_var = _local_subband_energy(band, k_hw)
        band_med = band.median(dim=-1, keepdim=True).values.median(dim=-2, keepdim=True).values
        band_mad = (
            1.4826
            * (band - band_med)
            .abs()
            .median(dim=-1, keepdim=True)
            .values.median(dim=-2, keepdim=True)
            .values
        )
        diffuse_floor = band_mad * band_mad

        eff_band = band
        if two_sided and damping_strength > 0.0:
            surplus_ratio = torch.sqrt((target_map + eps) / torch.maximum(local_var, target_map + eps))
            wiener_scale = (1.0 - damping_strength) + damping_strength * surplus_ratio
            edge_protect = (local_var > 6.0 * (diffuse_floor + target_var)).to(band.dtype)
            scale = wiener_scale * (1.0 - edge_protect) + (0.6 + 0.4 * wiener_scale) * edge_protect
            eff_band = band * scale
            local_var = local_var * scale * scale

        if valley_noise_scale > 0.0:
            deficit = (target_map - local_var).clamp(min=0.0)
            eff_band = eff_band + (valley_noise_scale * torch.sqrt(deficit)) * torch.randn_like(band)
        return eff_band, local_var

    h_lh, e_lh = _homogenize_hf_band(r_lh, k_lh)
    h_hl, e_hl = _homogenize_hf_band(r_hl, k_hl)
    h_hh, e_hh = _homogenize_hf_band(r_hh, k_hh)
    h_ll = r_ll

    r_homog = haar.inverse(h_ll, h_lh, h_hl, h_hh, orig_hw=orig_hw)
    v_out = (v_f + (r_homog - r)).to(dtype=v.dtype)

    # Upsample empirical HF residual dispersion + combine with prior sigma_map cleanly for DRUNet channel 4
    hf_disp_sub = ((e_lh + e_hl + e_hh) / 3.0).mean(dim=1, keepdim=True)
    hf_disp = F.interpolate(hf_disp_sub, size=v.shape[-2:], mode="bilinear", align_corners=False)
    if sigma_map is not None:
        base_var = sigma_map.float().pow(2).mean(dim=1, keepdim=True)
        cond_var = 0.65 * base_var + 0.35 * torch.maximum(hf_disp, torch.full_like(hf_disp, target_var * 0.25))
        cond_map = torch.sqrt(cond_var.clamp(min=(0.35 * sigma_target) ** 2, max=(2.5 * sigma_target) ** 2))
    else:
        cond_var = 0.7 * target_var + 0.3 * hf_disp
        cond_map = torch.sqrt(cond_var.clamp(min=(0.5 * sigma_target) ** 2, max=(2.2 * sigma_target) ** 2))

    return v_out, cond_map.to(dtype=v.dtype)
