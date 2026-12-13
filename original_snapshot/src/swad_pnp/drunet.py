"""Frozen pre-trained DRUNet Gaussian denoiser prior (DPIR / DeepInv compatible, BSD-3-Clause)."""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from huggingface_hub import hf_hub_download


class _ResBlock(nn.Module):
    """Bias-free pre-activation/post-add residual block matching DPIR/DRUNet checkpoint keys."""

    def __init__(self, channels: int) -> None:
        super().__init__()
        self.res = nn.Sequential(
            nn.Conv2d(channels, channels, kernel_size=3, padding=1, bias=False),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, kernel_size=3, padding=1, bias=False),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.res(x)


class DRUNet(nn.Module):
    """4-scale bias-free U-Net residual denoiser conditioned on noise level map."""

    def __init__(self, in_nc: int = 4, out_nc: int = 3, nc: tuple[int, ...] = (64, 128, 256, 512), nb: int = 4) -> None:
        super().__init__()
        self.m_head = nn.Conv2d(in_nc, nc[0], kernel_size=3, padding=1, bias=False)
        self.m_down1 = nn.Sequential(
            *[_ResBlock(nc[0]) for _ in range(nb)],
            nn.Conv2d(nc[0], nc[1], kernel_size=2, stride=2, bias=False),
        )
        self.m_down2 = nn.Sequential(
            *[_ResBlock(nc[1]) for _ in range(nb)],
            nn.Conv2d(nc[1], nc[2], kernel_size=2, stride=2, bias=False),
        )
        self.m_down3 = nn.Sequential(
            *[_ResBlock(nc[2]) for _ in range(nb)],
            nn.Conv2d(nc[2], nc[3], kernel_size=2, stride=2, bias=False),
        )
        self.m_body = nn.Sequential(*[_ResBlock(nc[3]) for _ in range(nb)])
        self.m_up3 = nn.Sequential(
            nn.ConvTranspose2d(nc[3], nc[2], kernel_size=2, stride=2, bias=False),
            *[_ResBlock(nc[2]) for _ in range(nb)],
        )
        self.m_up2 = nn.Sequential(
            nn.ConvTranspose2d(nc[2], nc[1], kernel_size=2, stride=2, bias=False),
            *[_ResBlock(nc[1]) for _ in range(nb)],
        )
        self.m_up1 = nn.Sequential(
            nn.ConvTranspose2d(nc[1], nc[0], kernel_size=2, stride=2, bias=False),
            *[_ResBlock(nc[0]) for _ in range(nb)],
        )
        self.m_tail = nn.Conv2d(nc[0], out_nc, kernel_size=3, padding=1, bias=False)

    def forward_raw(self, x_with_noise: torch.Tensor) -> torch.Tensor:
        x1 = self.m_head(x_with_noise)
        x2 = self.m_down1(x1)
        x3 = self.m_down2(x2)
        x4 = self.m_down3(x3)
        x = self.m_body(x4)
        x = self.m_up3[1:](self.m_up3[0](x + x4))
        x = self.m_up2[1:](self.m_up2[0](x + x3))
        x = self.m_up1[1:](self.m_up1[0](x + x2))
        return self.m_tail(x + x1)

    @torch.no_grad()
    def denoise(self, img: torch.Tensor, sigma: float | torch.Tensor) -> torch.Tensor:
        """Denoises ``img`` in ``[0, 1]`` conditioned on noise std ``sigma`` (``[0, 1]`` scale)."""
        b, _, h, w = img.shape
        pad_h = (8 - h % 8) % 8
        pad_w = (8 - w % 8) % 8
        x = F.pad(img, (0, pad_w, 0, pad_h), mode="reflect") if (pad_h or pad_w) else img
        _, _, hp, wp = x.shape

        if isinstance(sigma, torch.Tensor):
            s_map = sigma.to(device=img.device, dtype=img.dtype)
            if s_map.ndim == 0:
                s_map = s_map.view(1, 1, 1, 1).expand(b, 1, hp, wp)
            else:
                if s_map.shape[1] > 1:
                    s_map = s_map.mean(dim=1, keepdim=True)
                if pad_h or pad_w:
                    s_map = F.pad(s_map, (0, pad_w, 0, pad_h), mode="reflect")
        else:
            s_map = img.new_full((b, 1, hp, wp), float(sigma))

        out = self.forward_raw(torch.cat([x, s_map], dim=1))
        if pad_h or pad_w:
            out = out[..., :h, :w]
        return out


def load_frozen_drunet(device: torch.device, filename: str = "drunet_color.pth") -> DRUNet:
    """Loads official BSD-3-Clause DRUNet checkpoint cleanly with ``strict=True``."""
    ckpt_path = hf_hub_download("deepinv/drunet", filename, repo_type="model")
    model = DRUNet(in_nc=4, out_nc=3, nc=(64, 128, 256, 512), nb=4)
    state = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return model


class GSDRUNetPrior(nn.Module):
    """Conservative Gradient-Step DRUNet prior (Hurault et al., ICLR 2022) sharing .denoise API."""

    def __init__(self, backbone: DRUNet) -> None:
        super().__init__()
        self.backbone = backbone

    def denoise(self, img: torch.Tensor, sigma: float | torch.Tensor) -> torch.Tensor:
        """Applies conservative score step ``x - grad_x 0.5 ||x - N(x, sigma)||^2``."""
        with torch.enable_grad():
            xr = img.detach().clone().requires_grad_(True)
            b, _, h, w = xr.shape
            pad_h = (8 - h % 8) % 8
            pad_w = (8 - w % 8) % 8
            xp = F.pad(xr, (0, pad_w, 0, pad_h), mode="reflect") if (pad_h or pad_w) else xr
            _, _, hp, wp = xp.shape

            if isinstance(sigma, torch.Tensor):
                s_map = sigma.detach().to(device=xr.device, dtype=xr.dtype)
                if s_map.ndim == 0:
                    s_map = s_map.view(1, 1, 1, 1).expand(b, 1, hp, wp)
                else:
                    if s_map.shape[1] > 1:
                        s_map = s_map.mean(dim=1, keepdim=True)
                    if pad_h or pad_w:
                        s_map = F.pad(s_map, (0, pad_w, 0, pad_h), mode="reflect")
            else:
                s_map = xr.new_full((b, 1, hp, wp), float(sigma))

            nout = self.backbone.forward_raw(torch.cat([xp, s_map], dim=1))[..., :h, :w]
            pot = 0.5 * (xr - nout).pow(2).sum()
            grad = torch.autograd.grad(pot, xr)[0]
            return (xr - grad).detach()


def load_frozen_gsdrunet(device: torch.device) -> GSDRUNetPrior:
    """Loads official Gradient-Step DRUNet (ELU, nb=2) checkpoint with ``strict=True``."""
    ckpt_path = hf_hub_download("deepinv/gradientstep", "GSDRUNet_torch.ckpt", repo_type="model")
    raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    sd = {k.removeprefix("student_grad.model."): v for k, v in raw.items()}
    backbone = DRUNet(in_nc=4, out_nc=3, nc=(64, 128, 256, 512), nb=2)
    backbone.load_state_dict(sd, strict=True)
    for mod in backbone.modules():
        if hasattr(mod, "res"):
            mod.res[1] = nn.ELU()
    backbone.to(device).eval()
    for p in backbone.parameters():
        p.requires_grad_(False)
    return GSDRUNetPrior(backbone).to(device).eval()
