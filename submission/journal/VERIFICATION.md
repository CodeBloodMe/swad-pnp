# Journal verification record

## Spatial transfer and photon-noise revision

This revision adds a high-flux minimax theorem, an exponential-moment calculation and a second observing program. The historical page and file counts below refer to the preceding release. See SHA256SUMS.txt for the current deliverables.

| Check | Reproduction evidence under phase4_final/fields |
|---|---|
| Original 200 failures | box_misses.csv and direction_old.csv preserve the profile indices. Restricted directions alone missed 41. The spatial minimum bank without symmetries missed five |
| Calibration directions | direction_train.json records supporting combinations and filters from 552 calibration targets using even nodes only. The earlier all-node calibration filters were excluded from the final method |
| Cross-filter selection | robust_transfer.csv includes the three main ablations and a diagnostic extrapolation when positive. focus_guard.csv shows the post hoc independent-focus variant. The latter protected all 669,240 sampled profiles. Neither test establishes a population guarantee |
| Additional exposures | EXTRA_PROTOCOL.md, extra_screen.csv, extra_frames.csv, extra_hashes.csv, extra_selection.csv and extra_stars.csv. These were new fields on the same Hubble instrument. Exposure information was recorded locally before outcome computation. This was not an external registration |
| Additional LP replay | extra_bounds.csv, extra_proofs.json and extra_recheck.csv. The largest relative gap was below 1.11e-10 for 1,721 queries |
| Noise comparisons | test_noise.csv, extra_noise.csv and the corresponding paired tables. Reported ratios are paired medians on common finite cases. Additional field resampling uses 20,000 replicates, seed 14074. Conditional full-well reference accuracy remains unknown |
| Rate illustration | rate.csv reports five brightnesses for each of two budgets on the same simulated data. The observed scaled excess stabilizes for this rule. The minimax lower bound follows from the proof |

The spatial guard costs 3.89% relative to the original pointwise method on the new unsaturated cases. A separate pooled directional comparison improved bound size by 0.96%. Neither comparison demonstrates a reduction in true reconstruction error. The alternative full-focus guard is exploratory. Recheck the prior-art discussion and the independence assumptions before release.

## Record of the preceding release

## Scope and provenance

* Baseline branch commit d0ae022229983f7a5d3876fe32603644ee94977b retained the original manuscript and evidence. The earlier PDF has SHA-256 a8abf9574ad818b534e62fbcae8425b7d4ffad1dc094d660d2b44bce291a559d. The journal article is a separate revision of that research.
* Commit dd69cc247666a821776fecbf094df032b510beb4 records the [field protocol](../../phase4_final/fields/PROTOCOL.md), exposure assignment and calibration before test scores. This is an internal freeze. The 55-second exposure and the handling of missing predictions are explained in the supplement. The original script stopped at a field below the pre-existing minimum of 15. The revised script records missing predictions, preserving eligible bounds.
* The mathematical priority and objections are in [the review notes](../../phase4_final/PRIOR_ART_OPTICAL.md). New arguments have not received independent peer review. The earlier formal proofs concern other results.

## Claims and evidence

All relative paths in the table start at phase4_final.

| Claim | Files and method |
|---|---|
| Theorems 1 and 2, Proposition 3, Table 1 | optical_response_rational.json for 640 rational programs, optical_active_faces.json for all 16 winning faces, optical_critical.csv for 88 squared thresholds, fields/boundary.csv for 96 adversarial cases and fields/allowance_test.csv for the 12 expanded-corner checks |
| Held-out spatial failures | optical_lp_profiles_wide.csv and optical_lp_equal.csv for the two allowances, fields/transfer.csv for geometric controls |
| Sample flow and overlapping fields | fields/design.csv, old_pointings.csv and nearest_pointings.csv in fields, plus the frame, range-hash and selection files for pilot, calibration and test |
| Saturated example and Figure 1 | fields/test_stars.csv paired by visit and pixel with test_bounds.csv and test_proofs.json. Bars use 100 times one minus the exponential of the unsaturated field median in outcomes.csv |
| Field analysis and Table 2 | fields/cal_stars.csv, test_stars.csv, test_bounds.csv, reference_results.json and outcomes.csv. The 95th percentiles of ratios use linear interpolation. The calibration radius uses the higher rank |
| Restricted estimates | fields/specific.csv, restricted.csv and restricted_proofs.json. Direct comparison is the first complete unsaturated target per field. It is exploratory |
| Calibration and focus sensitivity | fields/injection.csv, strata.csv, state.csv and timings.csv. Memory quoted in the supplement is the matrix allocation only |
| Temporal-mask study | optical_kwon_manifest.json verifies the full archive. The original seven-visit optical_kwon_science.csv and optical_kwon_replay.csv remain separate from the matching filenames under extension. The classical control covers both cohorts in extension/optical_kwon_classical.csv |

## Local release verification

Extracted the 100-member ZIP into a new directory. Verified all 99 listed SHA-256 digests before regeneration. Created a fresh Python 3.12.10 environment from uv.lock using the offline package cache. This check was performed on the same Windows machine. Only the two original F606W focus arrays were supplied for the measured-witness replay. The offline checks passed. Filters were tested against 577,980 responses and the matching primal solutions against the observed caps. The maximum relative gap over 1,127 queries was below 1.11e-10. All 96 restricted programs replayed. The 288,990 odd-node profiles gave 200 and 50 exclusions with zero unresolved cases at the two guard levels.

In the same extracted environment, supplied the previously hashed pilot, calibration and test detector strips and rebuilt the reference tables. Pilot, calibration and test star files, reference_results.json, outcomes.csv, optical_critical.csv and optical_active_faces.json matched the original bytes. Rebuilding optical_response_rational.json reproduced identical parsed values and text after line-ending normalization. The original uses LF and Windows emitted CRLF. The temporal-mask check on the extraction used released counts. The complete raw archive had already been verified and processed in the main environment. It was not downloaded twice.

The main manuscript uses SIAM review formatting. The local class was obtained from matching mirrors when publisher download was unavailable. Its Git blob ID is 92829a9952c0ee598ca8bc09003c435bf59cc35b. The class is excluded from redistribution. The article, supplement and letter contain 11, 4 and 1 pages, respectively. The main PDF is well below 5 MB. The final TeX logs were checked for overfull boxes, missing characters, unresolved references and duplicate labels. Pages were rendered and inspected. PDF font descriptors were checked for embedded font files.

## Limits on the release decision

The held-out improvement relative to the geometric bound met the descriptive size target. With zero contradictions the field resampling distribution for that endpoint is degenerate. The study did not establish rare-event safety, joint cap validity or power for the one-percentage-point safety margin. The 35 full-well cases yielded 33 uncertain reference predictions and one bound inside the proxy interval. The post-service common-focus check was small. No external instrument or independent human reviewer has validated the new conclusions. The journal package therefore supports a narrow paper on limits, pending author review. It is not a record of submission or acceptance.
