"""Draws a clean IEEE-ready architecture diagram for SWaD-PnP with non-overlapping routing."""

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt


def _box(ax, x, y, w, h, text, fc="#eef4fb", ec="#1b4f72", lw=1.4, fontsize=8.0, bold_title=None):
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.008,rounding_size=0.016",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
    )
    ax.add_patch(box)
    if bold_title:
        ax.text(x + w / 2, y + h * 0.73, bold_title, ha="center", va="center", fontsize=fontsize + 0.5, fontweight="bold", color="#111111")
        ax.text(x + w / 2, y + h * 0.31, text, ha="center", va="center", fontsize=fontsize - 0.3, color="#222222")
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, color="#111111")


def _arrow(ax, x0, y0, x1, y1, color="#2c3e50", lw=1.4, label=None, lx=None, ly=None, ls="-", rad=0.0):
    style = f"arc3,rad={rad}" if rad != 0.0 else "arc3,rad=0.0"
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.22,head_length=0.35",
            color=color,
            lw=lw,
            linestyle=ls,
            connectionstyle=style,
        ),
    )
    if label:
        tx = (x0 + x1) / 2 if lx is None else lx
        ty = (y0 + y1) / 2 + 0.025 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=7.2, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))


def main() -> None:
    plt.rcParams.update({"font.family": "serif"})
    fig, ax = plt.subplots(figsize=(11.2, 3.8), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Input observation
    _box(ax, 0.012, 0.37, 0.135, 0.28, r"$y = M \odot (Hx + \eta(Hx))$" + "\n+ Sparse Impulses", fc="#fdf2e9", ec="#b03a2e", bold_title="Degraded Input $y$")

    # Stage 1: Blind Noise & Outlier Diagnostics
    _box(ax, 0.190, 0.62, 0.220, 0.27, r"$\mathrm{ROAD}_4$ + Kurtosis Gate $\kappa_r > 4.2$" + "\n" + r"IRLS Mask $M_k = \mathbb{I}(|y - Hz_k| \leq c\hat{\sigma})$", fc="#fef9e7", ec="#b7950b", bold_title="Blind Outlier Estimator")
    _box(ax, 0.190, 0.14, 0.220, 0.27, r"8-Bin $HH_1$ MAD Fit: $\hat{\sigma}^2(I)=\hat{a}I+\hat{b}$" + "\n" + r"Precision Weights $W = M_k / \hat{\sigma}_{\mathrm{map}}^2$", fc="#eafaf1", ec="#117a65", bold_title="2D Haar Noise Estimator")

    # Arrows from Input to Stage 1
    _arrow(ax, 0.155, 0.56, 0.184, 0.74, color="#b7950b")
    _arrow(ax, 0.155, 0.45, 0.184, 0.28, color="#117a65")

    # Stage 2: Exact Convex s = Hx Variable Splitting Block (Dashed Outer Group)
    grp = patches.FancyBboxPatch((0.455, 0.12), 0.290, 0.80, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#f4f8fc", edgecolor="#2874a6", linewidth=1.3, linestyle="--")
    ax.add_patch(grp)
    ax.text(0.600, 0.885, r"Exact Convex Splitting ($s = Hx$, Zero CG Lag)", ha="center", va="center", fontsize=8.1, fontweight="bold", color="#1b4f72")

    _box(ax, 0.475, 0.57, 0.245, 0.24, r"Elementwise Closed-Form ($M_k=0$ Exact):" + "\n" + r"$s \leftarrow \frac{W\tilde{y} + \beta(Hx + d)}{W + \beta}$", fc="#ffffff", ec="#2874a6", bold_title="Spatial Pixel Step ($s$)")
    _box(ax, 0.475, 0.17, 0.245, 0.24, r"Exact 2D FFT Circular Deconvolution:" + "\n" + r"$x \leftarrow \mathcal{F}^{-1}\!\left(\frac{\beta \bar{H}\mathcal{F}(s-d) + \rho\mathcal{F}(z)}{\beta |H|^2 + \rho}\right)$", fc="#ffffff", ec="#2874a6", bold_title="Frequency Step ($x$)")

    _arrow(ax, 0.418, 0.75, 0.467, 0.71, color="#7d6608", label=r"$M_k$", lx=0.440, ly=0.76)
    _arrow(ax, 0.418, 0.30, 0.467, 0.64, color="#117a65", label=r"$W$", lx=0.436, ly=0.47)
    _arrow(ax, 0.597, 0.56, 0.597, 0.42, color="#2874a6", label=r"$s - d$", lx=0.555, ly=0.49)
    _arrow(ax, 0.645, 0.42, 0.645, 0.56, color="#2874a6", ls=":", label=r"$d \leftarrow d + Hx - s$", lx=0.692, ly=0.49)

    # Stage 3: Frozen Spatially-Conditioned Prior & Output
    _box(ax, 0.785, 0.36, 0.132, 0.29, "Frozen DRUNet /\nGS-DRUNet\n" + r"$z = D_{\hat{\sigma}_{\mathrm{cond}}}(x)$", fc="#f5eef8", ec="#6c3483", fontsize=7.6, bold_title="Spatial Prior")
    _box(ax, 0.945, 0.40, 0.043, 0.21, r"$\hat{x}$", fc="#e8f8f5", ec="#117a65", bold_title="Out")

    _arrow(ax, 0.728, 0.29, 0.778, 0.50, color="#1b4f72", label=r"$x^{(k)}$", lx=0.752, ly=0.43)
    _arrow(ax, 0.851, 0.35, 0.728, 0.22, color="#6c3483", rad=-0.16, label=r"$z^{(k)}$ (IRLS & Prior)", lx=0.825, ly=0.23)
    _arrow(ax, 0.924, 0.505, 0.939, 0.505, color="#117a65")

    # Route Haar conditioning noise map cleanly under the outer boxes along bottom channel (no crossings!)
    ax.plot([0.300, 0.300, 0.880, 0.880], [0.132, 0.052, 0.052, 0.345], color="#117a65", lw=1.4, linestyle="-.")
    ax.annotate("", xy=(0.880, 0.352), xytext=(0.880, 0.320), arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color="#117a65", lw=1.4))
    ax.text(0.590, 0.052, r"Haar Spatial Conditioning Noise Map $\hat{\sigma}_{\mathrm{cond}}(x,y)$", ha="center", va="center", fontsize=7.3, fontweight="bold", color="#117a65",
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#117a65", lw=0.7))

    fig.tight_layout(pad=0.25)
    out = Path("paper/figures/swad_architecture.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved clean diagram -> {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
