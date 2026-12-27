# Sharp Optical Bounds for Missing and Saturated Pixels with Unreliable Neighbors

Krish

[Download the complete paper package](submission/final/optical_limits_package.zip) with both PDFs, editable sources, the evidence archive and checksums.

[Two-column manuscript](submission/final/optical_limits.pdf) · [Supplement](submission/final/optical_supplement.pdf) · [Standalone source](submission/final/optical_limits.tex) · [Evidence](submission/final/optical_evidence.zip) · [Verification](submission/combined/README.md)

Run `python scripts/optical_pixel.py --example` from the project root for a worked example using a missing stellar core. The utility reports a conditional upper limit and the neighboring measurements it used. It requires NumPy and the supplied ACS/WFC F606W calibration.

The [full-grid check](phase4_final/fields/grid_summary.csv) compares a fixed bank and unrestricted optimization under the same guard on 336,310 measured response profiles. The [extension preserving the original bank](phase4_final/fields/extension_grid.csv) is a middle option. On six planned WFC3 bands the unrestricted program missed 29 profiles, the extension and fixed bank one each, and the geometric control none. Four additional bands were exploratory. The results do not establish universal physical coverage.

Under identical caps, the extension reduced the geometric bound by 4.89% and 5.35% at the median in two Hubble observing programs. The common deletion rule improved on both separate rules at two of 1,434 comparable Las Cumbres peaks. See [the field results](phase4_final/paper_check.json) and [the proof examples and camera counts](phase4_final/combined_check.json).

The [SIAM edition](submission/journal/article.pdf), [its supplement](submission/journal/supplement.pdf) and [earlier reproduction package](submission/journal/reproduction.zip) cover the finite-library study. The new comparisons and restored proofs are in the combined manuscript.

Keep `submission/final/optical_limits.pdf` in IEEE two-column format. Build it from `submission/final/optical_limits.tex` with Tectonic. After editing the SIAM sources, run `python scripts/optical_twocolumn.py` from the repository root to generate a fresh standalone source in `data/columns`. Compile and inspect the two-column output before replacing the matching TeX and PDF in `submission/final`.

The article asks when the number of unreliable neighboring measurements changes the tightest protective brightness bound. It gives a two-budget criterion, computes the transition under response uncertainty and tests measured Hubble exposures from two programs. Absolute calibration of saturated charge and general detector performance remain open.

[Research status](RESEARCH_PROGRESS.md) · [Prior art and proof checks](phase4_final/PRIOR_ART_OPTICAL.md) · [Frozen study](phase4_final/fields/PROTOCOL.md) · [Reproduction](submission/journal/REPRODUCTION.md) · [Task record](phase4_final/SUBMISSION_TRACKER.csv)

## Preserved two-column working version and earlier studies

[Earlier working manuscript](submission/final/archive/optical_limits.pdf) · [Earlier source](submission/final/archive/optical_limits.tex) · [Earlier audit](phase4_final/MANUSCRIPT_AUDIT.md)

The [main study](phase4_final/OPTICAL_SITE_STUDY.md) determines when knowing a fault budget improves a conservative brightness bound. It gives exact certificates for the measured Hubble response grids, checks individual decisions on science images and tests how reliable lower limits change the error rate. [Rational certificates](phase4_final/optical_response_rational.json) and the [table audit](phase4_final/optical_manuscript_check.json) accompany the paper.

The [earlier minimax study](phase4_final/OPTICAL_MINIMAX.md) treats the separate sparse-reference calculation in the appendices.

The [adaptive calibration study](phase4_final/OPTICAL_ADAPTIVE.md) adds 480 ACS tiles, finite-population warning control, a response uncertainty guard and common-width comparisons. The field-specific gain requires reference masks for the calibration sample.

The [Lean 4 supplement](formal/README.md) checks the earlier real-valued paired estimate through three faults and the finite counting steps for the new site rule. For that rule the paper proves linear order through four faults, two-thirds order at five and six, and a nonvanishing worst case from seven. These rates require accurate caps near a two-source reference.

The [independent ACS study](phase4_final/OPTICAL_ACS.md) covers 16 Hubble exposures. At the transferred width the four-deletion rule flagged 4,374 of 8,760 labelled peaks, one fewer than upper limits alone. Performance depended strongly on the assumed width.

The [fault-tolerance study](phase4_final/OPTICAL_REDUNDANCY.md) compares two ways of using faulty lower limits. Seven disjoint lower pairs retain linear precision through three faults. The new eight-frame check recovered 137 more labelled transient peaks than the three-deletion fragment rule, with 38 more repeated-source warnings. Upper limits alone flagged more labelled peaks than either rule.

The [stability study](phase4_final/OPTICAL_STABILITY.md) proves a change in the worst-case error rate for a two-source optical ceiling under interval uncertainty. It covers finite pixel integration, uncertain blur and shot plus read noise. The larger window is better conditioned in this model, but it lost 297 labelled transient detections through abstention at the reported frame-wide setting. The [earlier comparison](phase4_final/OPTICAL_EXTERNAL.md) used different noise allowances.

All commands run from the project root with Python 3.12. Use the local virtual environment or run `uv sync --frozen` to install the locked dependencies. The anonymous manuscript uses the IEEEtran two-column journal class. Rebuild it with Tectonic from the manuscript directory. The first build may download the class and TeX Gyre Termes fonts.

~~~powershell
Set-Location submission/final
tectonic optical_limits.tex
~~~

## Reproducing the experiments

Start with the [main study and run order](phase4_final/OPTICAL_SITE_STUDY.md). The older studies below support the appendices.

The scripts use the existing data and phase4_final paths. Keep the manuscript inputs together. The data directory holds the local camera files and image sets, which are excluded from Git.

1. For the controlled cases, use the 24 Kodak PNGs in data/Kodak24 and 68 CBSD68 PNGs in data/CBSD68/CBSD68/0. Run scripts/optical_intervals.py, scripts/optical_audit.py and scripts/optical_width.py in order. The shared Gaussian design and witness are in scripts/psf_patch_study.py.
2. Follow the [SIDD-CC instructions](phase4_final/OPTICAL_CAMERA.md) for captured smartphone patches and the width enclosure.
3. Follow the [Andor instructions](phase4_final/OPTICAL_CCD.md) for dark-frame labels and measured stellar profiles. The original archive and the extracted frames used in the paper are present locally.
4. Follow the [M45 instructions](phase4_final/OPTICAL_M45.md) for Bayer saturation, stellar controls and cross-field checks.
5. Follow the [high-contrast protocol and results](phase4_final/OPTICAL_HIGH.md) for the additional fields and mathematical checks.
6. Run the [lower-limit and full-frame experiments](phase4_final/OPTICAL_LOWER.md) for the two-source construction, noise and contamination tests, camera comparisons and inspection budgets.
7. Follow the [external LCO and fixed-width instructions](phase4_final/OPTICAL_EXTERNAL.md) for the independent camera test, paired checks and sharp loss calculation.
8. Follow the [stability instructions](phase4_final/OPTICAL_STABILITY.md) for the sharp rate example, integrated spot and noise tests, camera sensitivity grid and consistency checks.
9. Follow the [new camera and paired-bound instructions](phase4_final/OPTICAL_REDUNDANCY.md) for the four 1 m sites, empirical Hubble response grid, adversarial examples and paired comparisons.

10. Follow the [ACS instructions](phase4_final/OPTICAL_ACS.md) for the independent archive, four-fault scaling study and count verification.
11. Run the [formal verification](formal/README.md) with Lean 4.19.0 and the pinned mathlib revision.

## Checking the saved results

~~~powershell
uv run --frozen python scripts/optical_ccd_check.py
uv run --frozen python scripts/optical_m45_check.py
uv run --frozen python scripts/optical_high_check.py
uv run --frozen python scripts/optical_lco_check.py
uv run --frozen python scripts/optical_stability_check.py
uv run --frozen python scripts/optical_external_check.py
uv run --frozen python scripts/optical_acs_check.py
uv run --frozen python scripts/optical_manuscript_check.py
~~~

## Directional robustness

Run `python scripts/optical_direction.py` from the repository root. It checks the directional thresholds in the directional-robustness appendix, the simultaneous positive shifts and the exposure-level comparison using the archived ACS counts. See [evidence and scope](phase4_final/OPTICAL_REDUNDANCY.md).
