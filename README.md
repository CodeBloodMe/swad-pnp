# When Can a White Pixel Be Ruled Out as an Optical Highlight?

[Read the paper](submission/final/optical_limits.pdf) · [LaTeX source](submission/final/optical_limits.tex) · [Research status](RESEARCH_PROGRESS.md)

All commands run from the project root with Python 3.12. Use the local virtual environment or run `uv sync --frozen` to install the locked dependencies. The anonymous six-page manuscript uses the IEEEtran two-column journal class. Rebuild it with Tectonic from the manuscript directory. The first build may download the class and TeX Gyre Termes fonts.

~~~powershell
Set-Location submission/final
tectonic optical_limits.tex
~~~

## Reproducing the experiments

The scripts use the existing data and phase4_final paths. Keep the manuscript inputs together. The data directory holds the local camera files and image sets, which are excluded from Git.

1. For the controlled cases, use the 24 Kodak PNGs in data/Kodak24 and 68 CBSD68 PNGs in data/CBSD68/CBSD68/0. Run scripts/optical_intervals.py, scripts/optical_audit.py and scripts/optical_width.py in order. The shared Gaussian design and witness are in scripts/psf_patch_study.py.
2. Follow the [SIDD-CC instructions](phase4_final/OPTICAL_CAMERA.md) for captured smartphone patches and the width enclosure.
3. Follow the [Andor instructions](phase4_final/OPTICAL_CCD.md) for dark-frame labels and measured stellar profiles. The original archive and the extracted frames used in the paper are present locally.
4. Follow the [M45 instructions](phase4_final/OPTICAL_M45.md) for Bayer saturation, stellar controls and cross-field checks.
5. Follow the [high-contrast protocol and results](phase4_final/OPTICAL_HIGH.md) for the additional fields and mathematical checks.

## Checking the saved results

~~~powershell
uv run --frozen python scripts/optical_ccd_check.py
uv run --frozen python scripts/optical_m45_check.py
uv run --frozen python scripts/optical_high_check.py
~~~
