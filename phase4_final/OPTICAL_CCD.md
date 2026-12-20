# Andor camera validation and optical envelope

[Current paper](../submission/final/optical_limits.pdf) · [site records](optical_ccd_sites.csv) · [profile fits](optical_ccd_stars.csv) · [counts](optical_ccd.json)

## Reproduction

From the repository root, with Python 3.12, NumPy, SciPy and Pillow, use a fresh data/ccd directory. The [original 482,929,625-byte archive](https://doi.org/10.5281/zenodo.3245296) is by Matthew Craig. The reader verifies the archive MD5 against Zenodo and handles only this archive's unsigned 16-bit primary images. Keep raw data local.

~~~powershell
New-Item -ItemType Directory -Force data/ccd
curl.exe -fL https://zenodo.org/records/3245296/files/example-thermo-electric.tar.bz2 -o data/ccd/example-thermo-electric.tar.bz2
python scripts/optical_unpack.py
python scripts/optical_envelope.py
python scripts/optical_ccd.py
python scripts/optical_ccd_white.py
python scripts/optical_ccd_check.py
~~~

## Interpretation

The [CCD guide](https://www.astropy.org/ccd-reduction-and-photometry-guide/notebooks/08-01-Identifying-hot-pixels.html) motivates 4 electrons/s and gain 1.5. Two disjoint dark groups share a bias estimate. The masks establish persistent excess dark signal. They do not identify digital replacement, nor prove that all scene energy at a defect is spurious. Science inputs are bias corrected only, leaving the defects visible. No flat-field correction or independent wavefront measurement was available in this analysis. Stellar profiles estimate effective blur. A fitted width quantile is a sensitivity assumption.

Both exposures have 4,054 hot coordinates. The all_hot rows are the census. The hot rows repeat a sampled 128 for the more expensive LP. The white_hot rows repeat two coordinates (zero-based y,x 1375,1989 and 3140,3037). The independent full-code scan returned two white sites per frame with zero outside the mask. All other flags concern unsaturated excesses. Each frame's sky_control sample uses a regular grid masked by dark data. These are background proxies. The peaks rows include fitting and test candidates. Their six flags are unresolved. Only star rows are held out from the width estimate. Controls were selected by shape and dark level. None of these groups may be pooled to infer a population false positive rate.

The initial target of 100 fit and 100 test stars per frame exceeded the available sample. After an exploratory C125 fifth percentile of 0.4332925 pixels and an LP residual failure, we required five pixels above half height and split accepted fits approximately in half. The narrow_floor column retains that exploratory stress width on both frames for the continuous test only. The sampled truncated LP uses the original 5 by 5 finite kernel, a poor approximation for broad profiles. Its numerical residual checks passed for the revised calibration. LP columns are blank where skipped. The median5 control compares the central lower limit with the median neighboring upper limit.

## Novelty decision

REVISE. [Rhoads](https://arxiv.org/abs/astro-ph/0002041) already compares sharp events to a PSF. [Gozlan and colleagues](https://arxiv.org/abs/1907.10896) study log-semiconvexity. [Matoušek](https://doi.org/10.1007/BF02570713) treats optimization with violated constraints. The candidate contribution is an attainable optical envelope with arbitrary cap failures, including the single-spot extremizer and minimum excess. Priority remains open. The pair-only ablation loses just 11 detections across two exposures. The next decisive experiment needs a second sensor with adjudicated saturated stars, persistent hot sites and independent PSF calibration. No claim of improved restoration quality follows.
