# High-contrast evaluation and novelty review

[Manuscript](../submission/final/optical_limits.pdf) · [Protocol](HIGH_CONTRAST_PROTOCOL.md) · [Individual exposures](optical_high.csv) · [Aggregate results](optical_high_summary.json) · [Source files and CRCs](optical_high_sources.json)

## What the trial establishes

The protocol was saved locally before retrieving the new study frames. There was no external preregistration. The three pointings were new to this study, with the same Stellina detector as [M45](OPTICAL_M45.md). These are additional fields, not three new cameras. For the Andor camera we stratified existing observations retrospectively. The conditional shortcut was developed after the field comparison. The quantitative limits apply to the untruncated, continuous, zero-deletion model.

Every fixed coordinate from M45 exceeded 5000 in each new frame. The 71-column shifted control yielded one such observation in total. Eleven of 8754 fixed-site observations had contrast above the theorem threshold with finite axial caps. All four rules detected those 11. This sample cannot establish a sensitivity difference.

| Finite high-contrast comparison | Total | Full tighter than all two-point bounds | Extra flags |
|---|---:|---:|---:|
| Andor, dark-confirmed sites | 8097 | 2408 | 9 |
| Stellina, mapped sites | 11 | 0 | 0 |
| Stellina, other native centers | 44939 | 2 | 0 |

High contrast uses the maximum axial cap divided by the minimum of all finite neighbor caps, on a log scale. It reflects optical edges, noise and neighboring defects. Without the four axial caps we use a separate missing group. The native scene group excludes mapped defects in the same 5 by 5 phase patch. It has no independent clean reference. Of 44903 high-contrast unsaturated centers overwritten to their phase maximum, every method detected 44585. Of 493 overwrites with missing axial caps all methods detected 108. These hypothetical changes use real neighborhoods. They are separate from naturally bright sites. The original Andor results were reconciled against both historical symmetric-pair and full counts.

In the CSV, each prefix denotes a method. The suffix tighter counts sites where the full envelope is strictly tighter than that method. Flags refer to the observed lower edge. Overwrite counts use the simulated maximum. The skip counts are for native defects or simulated scene overwrites and use the uniform or conditional bounds. The log tolerance is 1e-8. Numerical comparisons use double precision for the hull calculations. A float32 mismatch in the initial Andor shortcut check was corrected before recording results.

## Prior-art and falsification review

The search covered Gaussian heat-flow curvature, log-semiconvexity, sampled convex envelopes, weighted Delaunay lifting, lattice convex extension, discrete midpoint convexity, optimization with violations, PSF filtering and hot-pixel rejection. The review compared definitions and theorems. Absence of a retrieved match cannot establish priority.

| Closest work | Overlap and consequence |
|---|---|
| [Zhang, Crooks and Orlando, Eq. 1.1 and the infinite extension of sampled data](https://arxiv.org/pdf/1609.09015) | With log caps at samples and infinity elsewhere, their lower compensated convex transform at the origin equals our log envelope. The operator is established. |
| [Mirebeau, Definition 1.3 and Theorem 1.4](https://arxiv.org/pdf/1402.1561) | Lattice segment and triangle inequalities already characterize convex extension on the stated grids. The axial-plus-diagonal witness is an instance of that geometry. Here only upper limits are given, and independent caps need not themselves be convex. |
| [Moriguchi et al., Section 2](https://arxiv.org/pdf/1708.04579) | Pairwise midpoint inequalities and distinctions between local and global convexity are established. A general claim to discovering when pairs suffice would be too broad. |
| [Gozlan et al.](https://arxiv.org/abs/1907.10896) and [Matoušek](https://doi.org/10.1007/BF02570713) | Log-semiconvexity and optimization with violations are prior tools. The single-Gaussian realization is a direct consequence of the affine dual. |
| [Rhoads](https://arxiv.org/abs/astro-ph/0002041) and [van Dokkum](https://doi.org/10.1086/323894) | Rejecting events sharper than an optical PSF is established. The [second-camera tests](OPTICAL_M45.md) rule out a blanket performance claim. |

The narrow candidate result is the exact maximum axial-to-full log gap at prescribed cap contrast, with two transitions and attaining configurations. The four-axial-cap conditional lower endpoint is also sharp. Both have short elementary proofs. The sources above do not establish these specific formulas in the versions inspected. An equivalent result may still exist under convex interpolation or computational geometry terminology. This is a scoped review, not a claim of first publication.

The worst-case bound concerns the two immediate axial pairs. It is not an exact worst-case expression for arbitrary two-point supports. The numerical tests optimize across all 380 basic supports at 12 contrast settings and compare 512 independently solved affine LPs with the conditional expression. They check implementation and do not establish priority. A direct computational consequence is that 8032 of 8097 high-contrast Andor decisions and 44623 of 44903 high-contrast Stellina overwrite decisions are determined without a full hull search. These are verified skip counts, with no runtime claim.

**Verdict — REVISE.** Retain the quantitative results as the central candidate. The data falsify a practical need for full enumeration on the new high-contrast overwrite panel. The extra nine dark-confirmed detections occurred in one previously studied exposure. Restoration accuracy and broad superiority are unsupported.

## Reproduction

Follow [Andor](OPTICAL_CCD.md) and [M45](OPTICAL_M45.md) setup. Use the original [MILAN November data](https://zenodo.org/records/7399412) under the archive terms. No source images are redistributed. Run from the repository root.

~~~powershell
python scripts/optical_high_fetch.py
python scripts/optical_conditional.py
python scripts/optical_gap_check.py
python scripts/optical_high.py
python scripts/optical_high_check.py
python scripts/optical_m45_check.py
Set-Location submission/final
tectonic --keep-logs optical_limits.tex
~~~
