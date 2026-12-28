# Sharp Optical Bounds for Missing and Saturated Pixels with Unreliable Neighbors

**Krish** · [Read the paper (PDF)](submission/final/optical_limits.pdf) · [Supplement (PDF)](submission/final/optical_supplement.pdf) · [Download the complete package (ZIP)](submission/final/optical_limits_package.zip)

How bright could a missing or saturated pixel have been before clipping? A nearby pixel inflated by a transient event can still provide a valid upper limit, even when its value tells us little about the underlying signal. This paper asks how much such unreliable neighbors weaken the best possible upper bound.

## What the paper establishes

- **Calibrated optical responses.** Two order statistics give the exact worst-case ratio between the reported upper bound and the true center. The analysis separates how many neighbors are unreliable in the scene from how many the rule must tolerate. It also gives the transition under response uncertainty and the high-flux limit under photon and read noise.
- **Changes in calibration.** When new response profiles are added, the paper derives the smallest bound that preserves prior acceptances under monotonicity, positive homogeneity and superadditivity. A previous rejection can become an acceptance.
- **A known lower bound on blur.** On a 5 × 5 neighborhood, using one common set of discarded lower limits gives linear stability through four faults near two-source scenes, provided the upper limits remain accurate.

## Try the stellar-core example

From the repository root, with Python and NumPy installed, run

```sh
python scripts/optical_pixel.py --example
```

For the star in NGC 6569, six neighboring upper limits support 26 filters. The spatially guarded Hubble ACS/WFC F606W bank returns an upper bound of **156,406 electrons**. The paper’s 154,565-electron result uses a different optical set, unrestricted optimization and unrounded inputs.

This is a conditional ceiling. The true pre-clipping charge remains unknown. The supplied calibration is specific to ACS/WFC F606W. See the [input format and assumptions](submission/combined/README.md#try-a-missing-pixel) before using custom limits.

## Evidence and limitations

The following counts show how often each method returned a bound below the known unit center of a calibration profile. All three methods use the same spatial guard.

| Calibration study | Profiles | Unrestricted optimization | Bank extension | Rescaled bank |
| --- | ---: | ---: | ---: | ---: |
| ACS F606W, development | 288,990 | 9 | 1 | 0 |
| WFC3/UVIS, six planned bands | 28,392 | 29 | 1 | 1 |
| WFC3/UVIS, four exploratory bands | 18,928 | 32 | 3 | 1 |

The extension was evaluated retrospectively. The ordering of the miss counts follows from the nesting of the bounds. A geometric control had zero misses on these grids. Related offsets within a calibration library do not count as independent camera observations.

On **2,246 unsaturated targets**, the extension reduced the median paired ceiling relative to the rescaled bank by 1.09% in GO-14074 and 1.14% in GO-10775. The corresponding reductions against the geometric control were 4.89% and 5.35%. These comparisons measure tightness. They cannot establish coverage of unobserved saturated charge.

On Las Cumbres Observatory data, a common deletion set tightened the better of the two separate bounds on only **2 of 1,434** peaks where all three methods returned finite results.

[Grid results](phase4_final/fields/grid_summary.csv) · [Extension results](phase4_final/fields/extension_grid.csv) · [Field comparisons](phase4_final/paper_check.json) · [Camera and proof checks](phase4_final/combined_check.json)

## Reproduce the results

The [verification guide](submission/combined/README.md) covers offline checks, original telescope data and source regeneration. With Python 3.12 and the dependencies in [uv.lock](uv.lock), run these checks from the repository root with assertions enabled.

```sh
python -B scripts/optical_journal_check.py
python -B scripts/optical_combined_check.py
python -B scripts/optical_guard_cost.py --offline
python -B scripts/optical_paper_check.py
```

The [Lean 4 checks](formal/README.md) cover selected proof steps, including common-cap elimination, the order-statistic cutoff and finite geometry. The full minimax and unequal-budget rate arguments are written proofs in the paper.

## Publication files

| Material | Files |
| --- | --- |
| Two-column manuscript, 21 pages | [PDF](submission/final/optical_limits.pdf) · [LaTeX](submission/final/optical_limits.tex) |
| Supplementary material, 3 pages | [PDF](submission/final/optical_supplement.pdf) · [LaTeX](submission/final/optical_supplement.tex) |
| Derived data, scripts and proof files | [Evidence archive](submission/final/optical_evidence.zip) · [SHA-256 checksums](submission/final/SHA256SUMS.txt) |

Both standalone LaTeX sources compile with Tectonic, IEEEtran and TeX Gyre Termes. The [research record](RESEARCH_PROGRESS.md) links to earlier studies and supporting analyses.
