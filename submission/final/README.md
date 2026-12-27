# Sharp Optical Bounds for Missing and Saturated Pixels with Unreliable Neighbors

Krish

## Files for review

- Open **optical_limits.pdf** for the complete two-column article.
- **optical_supplement.pdf** gives the numerical checks, exposure protocol, temporal-mask comparison and full-grid calibration results.
- Both PDFs have standalone TeX sources. Compile each with Tectonic and IEEEtran with the TeX Gyre Termes fonts. The class is used for typography. This edition has no selected venue.
- Extract **optical_evidence.zip** to a separate directory. Its README explains the numerical studies, original data sources, and how to verify the results. The archive includes the derived measurements and analysis scripts. The original telescope files remain at their public sources.

## Evaluate a missing core

From the unpacked evidence root, with Python and NumPy installed, run `python scripts/optical_pixel.py --example`. The example uses the six available upper limits surrounding a saturated star. The routine reports the filter that supports the conditional ceiling. This is an ACS/WFC F606W calibration. Raw digital codes and other cameras need their own measurement and optical bounds.

## Interpretation

The paper studies upper limits on a single optical sample. The sharper procedures can miss profiles outside the calibrated set. A tighter ceiling does not establish more accurate restoration or measured coverage of saturated charge. The six planned WFC3 bands and four additional bands are reported separately. The extension of a prior decision rule was developed after viewing initial transfer results. See Sections VII and XIV of the article and Section IV of the supplement.

## Revision record

* Made the two-budget minimax argument explicit, established measurability of the noisy rule and specified the normalized assumptions for integrated pixels. Corrected the asymmetric pair cost in the triangle example. The extension retains all previous acceptances and can reverse rejections.
* Added Lean 4 checks of common-cap elimination and the order-statistic cutoff. The proofs of the full minimax and unequal-budget rate results remain analytic.
* Rechecked unrestricted and extension grid classifications on the rounded input matrices using exact rational arithmetic. Added field-specific reductions and endpoint checks on numerical comparisons using the same camera targets. No new observations were collected.
