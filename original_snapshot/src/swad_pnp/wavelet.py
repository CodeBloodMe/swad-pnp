"""Exact orthonormal 2D Haar discrete wavelet transform modules."""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def pad_to_multiple(x: torch.Tensor, multiple: int = 2) -> tuple[torch.Tensor, tuple[int, int]]:
    """Reflect-pads spatial dimensions so both H and W are divisible by `multiple`."""
    _, _, h, w = x.shape
    pad_h = (multiple - h % multiple) % multiple
    pad_w = (multiple - w % multiple) % multiple
    if pad_h == 0 and pad_w == 0:
        return x, (h, w)
    mode = "reflect" if (h > pad_h and w > pad_w) else "replicate"
    return F.pad(x, (0, pad_w, 0, pad_h), mode=mode), (h, w)


class HaarWavelet2D(nn.Module):
    """Lossless orthonormal 2D Haar discrete wavelet transform and inverse.

    Decomposes a tensor ``[B, C, H, W]`` into ``(LL, LH, HL, HH)`` each of shape
    ``[B, C, ceil(H/2), ceil(W/2)]`` with exact inverse reconstruction.
    """

    def __init__(self) -> None:
        super().__init__()
        ll = torch.tensor([[0.5, 0.5], [0.5, 0.5]], dtype=torch.float32)
        lh = torch.tensor([[-0.5, -0.5], [0.5, 0.5]], dtype=torch.float32)
        hl = torch.tensor([[-0.5, 0.5], [-0.5, 0.5]], dtype=torch.float32)
        hh = torch.tensor([[0.5, -0.5], [-0.5, 0.5]], dtype=torch.float32)
        kernels = torch.stack([ll, lh, hl, hh], dim=0).unsqueeze(1)
        self.register_buffer("kernels", kernels, persistent=False)

    def forward(
        self, x: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, tuple[int, int]]:
        """Decomposes ``x`` into ``(ll, lh, hl, hh, original_hw)``."""
        x_pad, orig_hw = pad_to_multiple(x, multiple=2)
        b, c, _, _ = x_pad.shape
        weight = self.kernels.to(dtype=x.dtype, device=x.device).repeat(c, 1, 1, 1)
        subbands = F.conv2d(x_pad, weight, stride=2, groups=c)
        subbands = subbands.view(b, c, 4, subbands.shape[-2], subbands.shape[-1])
        ll, lh, hl, hh = subbands.unbind(dim=2)
        return ll, lh, hl, hh, orig_hw

    def inverse(
        self,
        ll: torch.Tensor,
        lh: torch.Tensor,
        hl: torch.Tensor,
        hh: torch.Tensor,
        orig_hw: tuple[int, int] | None = None,
    ) -> torch.Tensor:
        """Reconstructs spatial map cleanly from the four Haar subbands."""
        b, c, h_sub, w_sub = ll.shape
        stacked = torch.stack([ll, lh, hl, hh], dim=2).reshape(b, 4 * c, h_sub, w_sub)
        weight = self.kernels.to(dtype=ll.dtype, device=ll.device).repeat(c, 1, 1, 1)
        out = F.conv_transpose2d(stacked, weight, stride=2, groups=c)
        if orig_hw is not None:
            out = out[..., : orig_hw[0], : orig_hw[1]]
        return out
