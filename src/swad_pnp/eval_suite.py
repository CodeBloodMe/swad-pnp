"""Evaluation helpers: LPIPS distance, visual zoom grids, and non-deep TV baseline."""

from __future__ import annotations

from pathlib import Path

import lpips
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import torch


class LPIPSEvaluator:
    """Computes AlexNet LPIPS perceptual distance cleanly on [0, 1] RGB images."""

    def __init__(self, device: torch.device) -> None:
        self.device = device
        self.fn = lpips.LPIPS(net="alex").to(device).eval()
        for p in self.fn.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def __call__(self, pred: torch.Tensor, target: torch.Tensor) -> float:
        p = pred.clamp(0.0, 1.0) * 2.0 - 1.0
        t = target.clamp(0.0, 1.0) * 2.0 - 1.0
        return float(self.fn(p, t).mean().item())


def save_solver_visual_grid(
    rows: list[tuple[str, torch.Tensor, dict[str, tuple[torch.Tensor, float, float]], torch.Tensor]],
    out_path: Path,
    crop_frac: tuple[float, float, float, float] = (0.32, 0.36, 0.26, 0.26),
) -> None:
    """Saves publication-ready full + zoomed ROI visual comparisons across inverse solvers."""
    n_rows = len(rows)
    method_names = list(rows[0][2].keys())
    n_cols = len(method_names) + 2

    fig, axes = plt.subplots(n_rows * 2, n_cols, figsize=(2.25 * n_cols, 3.2 * n_rows), dpi=260)
    if n_rows == 1:
        axes = np.asarray(axes).reshape(2, n_cols)

    for r_idx, (title_tag, degraded, preds_dict, clean) in enumerate(rows):
        _, _, h, w = clean.shape
        y0 = int(h * crop_frac[0])
        x0 = int(w * crop_frac[1])
        ch = max(36, int(h * crop_frac[2]))
        cw = max(36, int(w * crop_frac[3]))
        y1, x1 = min(h, y0 + ch), min(w, x0 + cw)

        panels: list[tuple[str, np.ndarray]] = [
            (f"{title_tag}\n(Degraded)", degraded[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy())
        ]
        for mname in method_names:
            pred_t, ps, ss = preds_dict[mname]
            panels.append((f"{mname}\n{ps:.2f} dB / {ss:.3f}", pred_t[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy()))
        panels.append(("Ground Truth", clean[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy()))

        row_f, row_z = r_idx * 2, r_idx * 2 + 1
        for c_idx, (label, arr) in enumerate(panels):
            ax_f = axes[row_f, c_idx]
            ax_f.imshow(arr)
            ax_f.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, lw=1.2, ec="#e63946", fc="none"))
            ax_f.set_title(label, fontsize=7.5)
            ax_f.axis("off")

            ax_z = axes[row_z, c_idx]
            ax_z.imshow(arr[y0:y1, x0:x1])
            for sp in ax_z.spines.values():
                sp.set_edgecolor("#e63946")
                sp.set_linewidth(1.2)
            ax_z.set_xticks([])
            ax_z.set_yticks([])

    fig.tight_layout(pad=0.55)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=260, bbox_inches="tight")
    plt.close(fig)
