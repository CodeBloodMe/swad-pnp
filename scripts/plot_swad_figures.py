"""Generates publication-quality IEEE figures from saved SWaD-PnP benchmark JSON files."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main() -> None:
    plt.rcParams.update({"font.family": "serif", "font.size": 8.5})
    res_dir = Path("results/swad_pnp")
    fig_dir = Path("paper/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)

    urban_p = res_dir / "suite_urban_tasks.json"
    if urban_p.exists():
        u = json.loads(urban_p.read_text(encoding="utf-8"))
        tasks = list(u["tasks"].keys())
        short_names = [
            "Clean\nGauss",
            "Clean\nMotion",
            "Gauss+\nPG+SP5%",
            "Motion+\nPG+SP5%",
            "Masked+\nPG+SP5%",
            "Mixed\nPG+SP10%",
            "Mixed\nRand10%",
            "Pure\nShot+Read",
        ]
        methods = [
            ("median_tv", "#7f8c8d", "ROAD+TV"),
            ("direct", "#d35400", "Direct DRUNet"),
            ("hqs", "#2980b9", "HQS (DPIR)"),
            ("dcpnpdp_fft", "#8e44ad", "DC-PnPDP (ICML'26)"),
            ("swad_pnp", "#117a65", "SWaD-PnP (Ours)"),
        ]
        fig, ax = plt.subplots(figsize=(8.6, 3.0), dpi=300)
        x = np.arange(len(tasks))
        width = 0.16
        for i, (m, col, label) in enumerate(methods):
            vals = [u["tasks"][t][m]["psnr"] for t in tasks]
            off = (i - (len(methods) - 1) / 2.0) * width
            bars = ax.bar(x + off, vals, width=width, color=col, label=label)
            if m == "swad_pnp":
                for b, v in zip(bars, vals):
                    ax.text(b.get_x() + b.get_width() / 2, v + 0.35, f"{v:.1f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color="#0e6251")
        ax.set_xticks(x)
        ax.set_xticklabels(short_names, fontsize=7.6)
        ax.set_ylabel("Restoration PSNR (dB $\\uparrow$)")
        ax.set_title("Zero-Shot Restoration Across 8 Physical Degradations (Urban100-20 + Set3c)", fontsize=9.2)
        ax.set_ylim(10, 32.5)
        ax.grid(True, axis="y", ls=":", alpha=0.45)
        ax.legend(ncol=5, fontsize=7.0, loc="upper center", bbox_to_anchor=(0.5, 1.01), frameon=True)
        fig.tight_layout()
        fig.savefig(fig_dir / "cross_task_bars.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("Saved cross_task_bars.png")

        # 2. Mean PSNR vs Worst-Case PSNR Gap trade-off plot (Top-Left = Optimal!)
        fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=300)
        all_m = [
            ("median_tv", "#7f8c8d", "s", "ROAD+TV (Classic)"),
            ("direct", "#d35400", "^", "Direct DRUNet"),
            ("hqs", "#2980b9", "o", "HQS (DPIR)"),
            ("admm", "#c0392b", "v", "PnP-ADMM"),
            ("dcpnpdp_fft", "#8e44ad", "D", "DC-PnPDP FFT-SH (ICML'26)"),
            ("swad_pnp", "#117a65", "*", "SWaD-PnP (Ours)"),
        ]
        offsets = {
            "swad_pnp": (0.45, -0.05, "left"),
            "hqs": (0.45, 0.12, "left"),
            "median_tv": (0.45, 0.10, "left"),
            "direct": (0.45, 0.10, "left"),
            "admm": (-0.35, 0.35, "right"),
            "dcpnpdp_fft": (-0.45, 0.35, "right"),
        }
        for m, col, mk, lbl in all_m:
            gap = u["worst_case_gap"][m]
            mean_p = u["mean_psnr"][m]
            sz = 180 if m == "swad_pnp" else 70
            ax.scatter([gap], [mean_p], color=col, marker=mk, s=sz, zorder=5, edgecolors="black", linewidths=0.5, label=lbl)
            dx, dy, ha = offsets[m]
            ax.annotate(lbl.split(" (")[0], (gap, mean_p), xytext=(gap + dx, mean_p + dy), fontsize=7.2, fontweight=("bold" if m == "swad_pnp" else "normal"), ha=ha, color=("#0e6251" if m == "swad_pnp" else "#222"))
        ax.set_xlabel("Worst-Case PSNR Gap Across All 8 Regimes (dB $\\downarrow$)")
        ax.set_ylabel("Mean PSNR Across All 8 Regimes (dB $\\uparrow$)")
        ax.set_title("Multi-Corruption Reliability Trade-Off (Top-Left = Optimal)", fontsize=8.8)
        ax.set_xlim(-0.8, 14.3)
        ax.set_ylim(16.6, 24.4)
        ax.grid(True, ls=":", alpha=0.45)
        fig.tight_layout()
        fig.savefig(fig_dir / "worst_case_robustness.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("Saved worst_case_robustness.png")

    abl_p = res_dir / "suite_ablations_and_crossprior.json"
    if abl_p.exists():
        ab = json.loads(abl_p.read_text(encoding="utf-8"))["ablations"]
        fig, ax = plt.subplots(figsize=(5.0, 2.9), dpi=300)
        keys = ["A1_HQS_Baseline", "A2_IRLS_Only_NoSplit_NoSpat", "A3_IRLS_Plus_ExactSplit", "A4_Full_SWaD_PnP", "A6_With_ValleyNoise_Abl"]
        labels = ["HQS\n(Base)", "+IRLS\nMask", "+Exact\ns=Hx Split", "Full\nSWaD-PnP", "+Valley\nNoise"]
        x = np.arange(len(keys))
        t_clean = [ab["Clean_MotionBlur"][k]["psnr"] for k in keys]
        t_blur_mix = [ab["MotionBlur_PG_SP5"][k]["psnr"] for k in keys]
        t_noise = [ab["Mixed_PG25_G15_SP10"][k]["psnr"] for k in keys]
        ax.plot(x, t_clean, marker="o", lw=1.6, color="#2980b9", label="Clean MotionBlur")
        ax.plot(x, t_blur_mix, marker="s", lw=1.6, color="#117a65", label="MotionBlur+PG+Imp5%")
        ax.plot(x, t_noise, marker="^", lw=1.6, color="#d35400", label="MixedNoise PG+Imp10%")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=7.2)
        ax.set_ylabel("PSNR (dB $\\uparrow$)")
        ax.set_ylim(16.6, 28.8)
        ax.set_title("Single-Variable Ablation Across Regimes", fontsize=9.0)
        ax.grid(True, ls=":", alpha=0.45)
        # Place legend cleanly in wide empty middle band between 22.5 and 26 dB (x=1..3)
        ax.legend(fontsize=6.9, frameon=True, loc="center", bbox_to_anchor=(0.56, 0.56))
        fig.tight_layout()
        fig.savefig(fig_dir / "ablation_progression.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("Saved ablation_progression.png")


if __name__ == "__main__":
    main()
