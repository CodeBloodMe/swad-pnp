"""SWaD-PnP: Training-Free Variable-Splitting Plug-and-Play Restoration Package."""

from swad_pnp.degradations import (
    BlurOperator,
    DiagonalGainOperator,
    IdentityOperator,
    MaskedBlurOperator,
    corrupt_image,
    gaussian_kernel_2d,
    motion_kernel_2d,
)
from swad_pnp.drunet import DRUNet, GSDRUNetPrior, load_frozen_drunet, load_frozen_gsdrunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise
from swad_pnp.eval_suite import LPIPSEvaluator, save_solver_visual_grid
from swad_pnp.homogenizer import fft_spectral_homogenize, wavelet_spectral_homogenize
from swad_pnp.metrics import compute_hf_error_ratio, compute_psnr, compute_ssim
from swad_pnp.solvers import PnPConfig, run_pnp_solver
from swad_pnp.wavelet import HaarWavelet2D

__all__ = [
    "BlurOperator",
    "DRUNet",
    "DiagonalGainOperator",
    "GSDRUNetPrior",
    "HaarWavelet2D",
    "IdentityOperator",
    "LPIPSEvaluator",
    "MaskedBlurOperator",
    "PnPConfig",
    "compute_hf_error_ratio",
    "compute_psnr",
    "compute_ssim",
    "corrupt_image",
    "detect_impulse_outliers",
    "estimate_poisson_gaussian_noise",
    "fft_spectral_homogenize",
    "gaussian_kernel_2d",
    "load_frozen_drunet",
    "load_frozen_gsdrunet",
    "motion_kernel_2d",
    "run_pnp_solver",
    "save_solver_visual_grid",
    "wavelet_spectral_homogenize",
]
