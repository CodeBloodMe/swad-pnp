# Current research status

## Journal version prepared for author and external review

[Article](submission/journal/article.pdf) · [Supplement](submission/journal/supplement.pdf) · [Verification and evidence map](submission/journal/VERIFICATION.md) · [Open items](submission/journal/README.md) · [Tracker](phase4_final/SUBMISSION_TRACKER.csv)

**Decision — keep one theory-led limits paper and hold submission for review.** The two-column baseline is preserved at d0ae022. The field design and analysis rules were committed at dd69cc2 before test scoring. This is a project record, without external registration.

* T1–T3. The [priority review](phase4_final/PRIOR_ART_OPTICAL.md) separates earlier directed counts from the continuous-scale result. The new active-face computation establishes [88 thresholds](phase4_final/optical_critical.csv) over both grids. Independent multiplicative response error changes effective slack to γ exp(2ε). A three-column tie shows how examining one maximizer can overstate the threshold. All 96 sharpness checks and 12 explicit uncertainty tests passed. Independent expert review remains open.
* D1–E1. A pilot and 16 separate GO-14074 field pairs yielded 552 calibration and 575 test targets. At the 12 test pointings, all 540 unsaturated targets contributed to the primary comparison. The geometric mean of field median ratios was 0.9413 with a one-sided bootstrap percentile of 0.9442. Exposure transfer agreed inside the empirical interval for 514 of 532 available unsaturated references. Only 33 of 35 saturated targets had a proxy. FSR-1735 failed the minimum transfer-star rule. The [full table](phase4_final/fields/outcomes.csv) retains this failure. Zero contradictions do not establish the safety margins or joint coverage.
* E2–E5. All 2,295 controlled inflations protected their generating centers. On 12 real complete stencils, restricting to one loose site gave median ratio 0.9985. Forcing common focus gave median 0.9982 on 22 targets. On omitted response nodes, the pointwise rule missed 200 expanded profiles and both geometric controls missed zero. These results limit the application claim. The [stored decision replay](phase4_final/fields/replay.csv) spans all 1,127 calibration and test targets.
* K1. Completed the [Kwon archive](phase4_final/optical_kwon_manifest.json), verified the publisher checksum and original prefix, and isolated [four additional frames](phase4_final/extension/optical_kwon_science.csv). The two cohorts now total 496,540 selected peaks. The classical control is at a different operating point. No claim about learned detector superiority is retained.
* P1–P3. SIAM review layout, source, supplement, draft letter, index and reproduction archive are in [submission/journal](submission/journal). An isolated local environment replayed the certificates. The next work requires an outside reader and author-provided declarations. No submission has been sent.

## Earlier two-column baseline, retained for traceability

[Earlier manuscript](submission/final/optical_limits.pdf) · [Earlier run order](phase4_final/OPTICAL_SITE_STUDY.md) · [Earlier verification](phase4_final/MANUSCRIPT_AUDIT.md)

The following notes describe the earlier snapshot. The later journal results above supersede its status and archive limitations.

**Recommendation — revise as a theory-led imaging paper.** The strongest claim is an exact threshold for when knowing the number of loose neighboring upper limits can improve a protective brightness estimate. Linear programming duality, directed fault counts and two-explanation lower bounds have precedents. Priority for this precise multiplicative result is open. The experiments concern optical consistency of selected peaks. They cannot establish general cosmic-ray detection superiority.

## Completed in the current revision

* Derived the common-cap criterion and the sharp threshold k+ℓ≥d−1 with separate evaluation and protection budgets. For a known budget this becomes 2k≥d−1. Certified all 640 finite-grid programs with [rational witnesses and matching filters](phase4_final/optical_response_rational.json). On both F606W grids the known-budget and unrestricted-protection optima already agree from k=2 through k=7. At k=0 the core factor falls from 2.241 to 1.541 when the budget is known.
* Capped mixtures using the complete F606W response set. On 480 additional tiles, the pointwise program flagged 12,337 labelled peaks versus 11,436 for per-support calibration, with one unmarked warning each. Earlier exposures were reused. On the spatial split the program excluded 200 of 288,990 held-out expanded responses before the full library was supplied.
* Extended the comparison to [two more filters](phase4_final/KWON_PROTOCOL.md) with no F606W images. The first 19 complete archive ranges contained seven complete visits. All 20 frames had the required tiles. The [600-tile test](phase4_final/optical_kwon_science.csv) found 2,468 more marked and 15 more unmarked flags than the geometric rule. The [replay](phase4_final/optical_kwon_replay.csv) resolved all 479,565 peaks at both settings. The mask-tuned scalar beat the program by 79 marked peaks on F814W and excluded 1,056 library profiles. Whole-archive coverage and checksum verification remain incomplete after network interruptions.
* Resolved the earlier four-fault question for accurate caps near a bounded two-source reference. Individual lower-site erasure preserves linear precision while protecting every admissible positive Gaussian mixture. Sharp order for this rule is two thirds at five and six faults and constant from seven. [Lean](formal/site_checked.json) verifies the new counting steps. The analytic proofs and rational optimization checks are separate. The [new 33-exposure LCO test](phase4_final/optical_site_lco.csv) showed no extra marked flags from this mathematical improvement.

## Next research priorities

1. Test simultaneous short- and long-exposure observations with a measured local response, independent saturation and defect information, and uncertainty fixed on different images. Quantify brightness undercoverage and its cost. Compare one shared optical state with mixing across states.
2. Complete the remaining Kwon ranges and check the published checksum in a separate run. Preserve the pre-scoring prefix cohort as its own result. Do not retune thresholds on the same masks.
3. Test the sharp threshold against prior results for positive cones with asymmetric contamination. Establish or refute a universal five-fault lower bound for the continuous model.

## Earlier minimax recovery and measured centers

The [axial proof and prior-art assessment](phase4_final/OPTICAL_MINIMAX.md) distinguishes full-window minimax order from a sharp axial constant. The older sparse estimator underestimated 813 of 814 smartphone references at width 0.8 and half-width 0.015. See the appendices for the 12 matched geometries, 336 constructed WFC3 sums and 448 individual profiles. Older section, table and page numbers below refer to the revisions in which the experiments ran.

## Adaptive optical precision

The [adaptive study](phase4_final/OPTICAL_ADAPTIVE.md) tests an optical perturbation guard and randomized warning control. Pages 16 and 17 contain the audit guarantee and Table X. On 480 additional tiles from the same 16 ACS exposures, exposure calibration returned six silent settings. The exploratory field rule recovered 8,866/12,850 labelled peaks at 781/92,247 unmarked warnings. The best single width meeting the same four empirical limits in hindsight reached 7,398 at 65 warnings. One of 100 additional field splits breached a limit. Equal warning counts and transfer to a new instrument are unproven. Paired testing lost two detections at the exposure setting. The new proofs are analytic.

Next freeze the field rule for a genuinely independent dataset with a separate audit sample and measured response range. Previous milestones below refer to the original tile set.

## Directional precision and camera sensitivity

- [Proposition 14](submission/final/optical_direction.tex) separates deletion allowance k from the number s of severely depressed lower endpoints. Linear precision holds for k+s at most six, consistency for 2k+s at most thirteen. Both boundaries are sharp for this specific rule under accurate caps. Four simultaneous positive shifts of both endpoints defeat consistency without cap accuracy. Lean verifies the counting steps. The directional analytic estimates are written proofs.
- [Numerical replication](scripts/optical_direction.py) checks two solvers on 32 configurations, reconstructs minimum-cost masks and checks the loose-cap example. See [results](phase4_final/optical_direction.csv) and [stress test](phase4_final/optical_loose_caps.csv).
- [Within-exposure analysis](phase4_final/optical_acs_sensitivity.csv) uses the existing 16 ACS exposures. The median change from width 0.5 to 0.8 is +63.70 percentage points in labelled flags. At width 0.66688 the paired rule with four deletions lost one labelled flag in total versus upper limits alone. There is no new independent camera sample.
- Next test the cap-accuracy assumption using independently calibrated local response intervals, with width fixed before label evaluation. Measure abstention, labelled gains and unmarked warnings per exposure. Priority and empirical advantage remain open.

## Real stability, sharpness and independent testing

- [Lean 4 and mathlib](formal/README.md) now prove the real exponential identity, bounds, protection and supremum estimate on the punctured window through budget three. The [eleven checked results](formal/checked.json) include a matching lower example. The uniform upper constant is 6 exp(4K).
- [Section VI](submission/final/optical_redundancy.tex) proves the sharp two-thirds exponent at budget four by matching the secant upper estimate. At budget five consistency can fail. The analytic four- and five-budget arguments are written proofs. The [numerical slopes](phase4_final/optical_acs_check.json) were 0.99990 and 0.67000 at budgets three and four.
- [Hubble ACS/WFC](phase4_final/OPTICAL_ACS.md) adds 160 selected stamps from 16 exposures, scored on 8,760 labelled and 62,362 unmarked peaks. At the transferred width B4 recovered ten labelled peaks over B3 and fell one short of caps alone. Changing the width had a much larger effect. The archive visit identifiers differ from those marked as test cases in the original preprint.
- Independent review of the matching lower construction and same-camera blur calibration remain priorities. There is no demonstrated overall detector advantage.

## Fault tolerance and independent camera checks

- [Proofs](submission/final/optical_redundancy.tex) establish the single-site rate change from linear to a two-thirds power and the linear rate recovered by the paired rule. All upper limits must remain accurate for the precision claim.
- [Evidence and priority review](phase4_final/OPTICAL_REDUNDANCY.md) include the [frozen protocol](phase4_final/REDUNDANCY_PROTOCOL.md), Hubble calibration split, four additional LCO sequences and separate exploratory paired comparison. All 448 held-out response stamps met the trained inequalities.
- The paired rule flagged 2,093 of 2,212 labelled peaks, 137 more than the matched three-deletion rule and 87 fewer than caps alone. Repeated-source flags rose from 147 to 185. Two of four sequences required header fallback. No repeated source reached the header saturation threshold. Simple scores remain competitive.
- The next independent test needs same-camera optical responses, bracketed close sources and dark-confirmed defects. Current proxies cannot establish superiority or physical fault attribution.

## Manuscript consistency review

- The [audit](phase4_final/MANUSCRIPT_AUDIT.md) identifies the corrected 173 repeat-source flags at the frame-wide 80% setting in Table VII, formerly Table IX. The 199 count belongs to the 100% setting.
- The main argument treats the continuous Gaussian family. Appendix A keeps the finite-kernel model, synthetic textures and smartphone correction comparisons separate.
- All [270 numerical table entries](phase4_final/optical_manuscript_check.json) match the saved measurements at printed precision. The original measurements were preserved. The mathematical priority and empirical limitations above remain open.

## Stability under measurement uncertainty

- [Theory, validation and priority assessment](phase4_final/OPTICAL_STABILITY.md) cover shot and read noise, clipping, square pixel integration, uncertain blur and the conditions for simultaneous coverage. The [proof](submission/final/optical_stability.tex) includes a counterexample to interpreting the result as a universal limitation of small windows.
- The deterministic test produced log-log slopes 0.66734 and 1.00056. Integrated simulations included 24,576 noisy patches. Real camera sensitivity tests reused all 23 Andor and LCO exposures. The [paired checks](scripts/optical_stability_check.py) passed on 2,680 rows.
- At the frame-wide 80% aperture-adjusted floor the 5 by 5 Gram rule detected 1,436 of 2,910 labelled LCO peaks versus 1,733 for upper limits alone. It lost 297 through abstention. There were no additional Andor hits. The camera settings are sensitivity scenarios.
- Next, establish what precision is possible if a lower limit is actually wrong and its identity is unknown. Test on new close pairs with an independently measured optical response, bracketed exposures and dark frames. The current camera panels have already been examined.

## Independent camera validation and fixed-width analysis

- The [research report](phase4_final/OPTICAL_EXTERNAL.md) links the frozen protocol, primary literature, measurements and reproduction commands. The [paired totals](phase4_final/optical_lco_summary.json) cover all 21 exposures in seven selected sequences.
- Of 2,910 labelled transient peaks, upper limits detected 2,153 and one deletion detected 1,701. All 452 lost peaks had multiple neighboring cosmic-ray labels. The test has only three saturated repeat-source peaks. It does not replace a new independent hot-pixel and clipping study.
- The fixed-width theorem was checked on 210 extremal cases and 4,401 retained random scenes. Only one exact random scene allowed white under upper limits. The theorem is specific to point samples and two generating spots at the assumed width floor.
- The stability extension is complete under the assumptions above. Avoid using the LCO labels to tune thresholds.

## Previous analyses
- [Lower limits and full-frame tests](phase4_final/OPTICAL_LOWER.md) cover 1,352 witness checks, 112 separation cases, noise and neighbor corruption simulations, and eight frames with 70,387,712 interior readings.
- Allowing one unreliable lower limit gained eight detections in 44,903 injected trials on captured neighborhoods and none at mapped defects. At 1,000 inspections per frame, a simple axial mean ratio recovered more reference hits than the full upper bound on both cameras.
- The next test needs independent, calibrated observations of overlapping sources with dithered short and long exposures and separate dark frames. Freeze the width and noise allowances before scoring. Retain the theoretical scope if the new bound adds no confirmed detections at matched optical rejection rates.

## Earlier evidence

- [Controlled simulation](phase4_final/optical_intervals.json) and [width uncertainty](phase4_final/optical_width_refined.json) quantify the loss of guaranteed detections.
- [Smartphone RAW](phase4_final/OPTICAL_CAMERA.md) uses native proxies and injected defects.
- [Andor CCD](phase4_final/OPTICAL_CCD.md) identifies 4,054 persistent dark-current sites.
- [Stellina](phase4_final/OPTICAL_M45.md) covers 25 star tracks and 1,459 fixed bright sites. The phase-specific analysis supersedes the initial global saturation cutoff.
- [High-contrast evaluation](phase4_final/OPTICAL_HIGH.md) found nine additional detections over two-point supports on one previously studied Andor exposure. No decision advantage appeared on the three new fields. The gap and conditional endpoint passed 4,560 and 512 LP checks respectively.

The evidence supports conditional mathematical bounds. Broad superiority and restoration accuracy remain unproven.
