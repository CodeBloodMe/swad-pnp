# Submission plan for sharp optical bounds

**Current decision — author and external review.** The [journal article](submission/journal/article.pdf) and [execution record](RESEARCH_PROGRESS.md) supersede the planning status below. The primary field reduction passed its descriptive target. Joint coverage and rare-event safety were not established. The scope is the narrower limits article. Use the [remaining checklist](submission/journal/README.md) before release.

## Original planning record

**Decision today — REVISE.** Prepare one full research article on the limits of optical brightness inference under unreliable upper measurements. The [working paper](submission/final/optical_limits.pdf) and [results](phase4_final/OPTICAL_SITE_STUDY.md) remain the baseline. This document plans new work. It records no new experimental outcomes and is not an external preregistration.

**Question for a reviewer.** Given valid upper limits on neighboring pixels, how much can an optical source at a missing pixel still emit? When does knowing how many limits are loose actually help, and does the predicted benefit survive calibrated camera uncertainty?

The best candidate contribution is the sharp distinction between the number of loose caps used to assess precision and the number allowed in a competing explanation. The pointwise mixture program turns that distinction into a test with auditable witnesses. Use cosmic-ray masks as a secondary application. Keep the accurate-cap Gaussian lower-site result as a bounded extension only if it clarifies the same question. Archive unrelated restoration, older sensitivity studies and unused drafts with their evidence outside the submission bundle. Preserve all original files.

[Work queue with dependencies and deliverables](phase4_final/SUBMISSION_TRACKER.csv) · [Current status](RESEARCH_PROGRESS.md) · [Earlier audit](phase4_final/MANUSCRIPT_AUDIT.md)

## What already exists

| Evidence | What it supports | Limit on interpretation |
|---|---|---|
| 510 nonnegative and 130 signed programs checked with [rational witnesses](phase4_final/optical_response_rational.json) | Exact optima on the two F606W grids at unit allowance | Finite sampled responses. Rounding checks say nothing about optical mismatch |
| [F606W](phase4_final/optical_full_controls.csv), 480 tiles on 16 previously used frames | 901 additional marked peaks over per-support calibration, one unmarked warning per rule | Exploratory, shared exposures. The earlier split excluded 200 of 288,990 held-out expanded profiles |
| [F435W and F814W](phase4_final/optical_kwon_science.csv), 600 tiles, 20 frames, seven visits | 2,468 more marked peaks and 15 additional unmarked warnings. A label-tuned scalar beat the program by 79 on F814W | Incomplete archive. Masks do not measure brightness. The prior selection discarded neighborhoods at or above 70,000 |
| [LCO](phase4_final/optical_site_lco.csv), 33 exposures | No extra labelled detections from the improved four-fault rule. It skipped 143 labelled peaks | Accurate-cap stability and detection are different claims |
| [Current checks](phase4_final/MANUSCRIPT_AUDIT.md) | 18 tables, 406 values and 43 ordered references. The site supplement checks finite counting in Lean | This is the working version. Full continuous proofs, physical coverage and priority need their own reviews |

Do not rerun these studies for a larger headline total. Reuse the saved records for diagnostics. Only repeat an old calculation to investigate a specific discrepancy, test a new hypothesis or reproduce the retained paper from a clean environment.

## Order of work

These are working estimates for one researcher with local compute, assuming timely archive access. Days are working days, and the ranges overlap. Adjust after the pilot.

| When | Work | Exit decision |
|---|---|---|
| Days 1–2 | R0 preserve the current version, list candidate observations and start K1 archive recovery | Frozen baseline and a list of unseen fields |
| Days 2–6 | T1–T3 prior art, adversarial proof review and allowance threshold. D1 inspect pilot data | Keep, narrow or stop the central claim before expanding the study |
| Days 5–10 | D2–D3 build independent reference intervals and calibrate on separate fields. Freeze analysis | Can we measure the claimed quantity with useful precision? |
| Days 11–16 | E1–E4 perform blind brightness, fault, optical-state and detector checks. Complete K1 and E5 profiling | Report each effect, cost, failure and uncertainty by field |
| Days 17–20 | P1–P3 rewrite, reconcile results, rebuild in a clean environment and obtain outside review | Choose submission, narrower theory paper or another revision |

Allow an extra week for missing data, proof objections or independent review. A deadline is never a reason to open the test split early.

## R0. Preserve and separate the evidence

The local checkout reported no commits and no configured remote. On inspection, [main](https://github.com/CodeBloodMe/swad-pnp/blob/main/submission/final/optical_limits.tex) and [optical-stability](https://github.com/CodeBloodMe/swad-pnp/blob/optical-stability/submission/final/optical_limits.tex) displayed the older title. Capture a file manifest with hashes before editing. Preserve the audited PDF hash in [the prior audit](phase4_final/MANUSCRIPT_AUDIT.md). Recover remote history in a separate checkout and reconcile by path on a dedicated research branch. Review the diff before publishing. Exclude raw archives, cookies, credentials, local paths, build caches and machine-specific environments. Keep all raw material locally or in approved storage.

Keep each finished run immutable and separate the legacy, pilot, calibration and test directories. Each should record program, visit, field, exposure, detector, filter, file hash, units, software versions, configuration, seed, timing and reason for every omission. Keep raw measurements separate from derived masks and predictions. Existing Kwon scripts reuse output names. Isolate the full run before executing them.

## T1–T3. Make the mathematical contribution defensible

1. **Challenge priority.** Build a claim-by-claim comparison with original statements, theorem numbers, assumptions, losses and the reduction needed to imply our result. Start with [Stark on conservative inference](https://www.stat.berkeley.edu/~stark/Preprints/resolution07.pdf), [Cai and Low on adaptation](https://arxiv.org/abs/math/0503662), [Etzion on asymmetric errors](https://etzion.net.technion.ac.il/files/2016/02/P18.pdf), [Fawzi et al. on sparse faults](https://arxiv.org/abs/1205.5073) and [Bernstein and Fernandez-Granda on point sources](https://arxiv.org/abs/1707.00808). Follow citations in both directions. Search positive-cone optimal recovery, multiplicative set membership, one-sided contamination, order statistics, moment inequalities, PSF-based rejection and saturation photometry. Record negative findings and search dates. Duality, interval intersection and directed error counts are established ideas. If an earlier theorem directly implies the threshold, credit it and reassess the remaining application before targeting a theory journal.
2. **Adversarial proof review.** Have a reader derive Theorems 1 and 2 independently. Check positivity, compactness, attainment, ties, empty complements, one neighbor, zero and maximal fault budgets, the distinction between known and universal protection, and unequal budgets. Check the sign restrictions on the dual filters and the scope of the independent ratio perturbation result. State explicitly whether sharpness is uniform in the allowance or demonstrated at one. Check missing and saturated caps by projecting onto valid sites and re-establishing the applicable budget. A patch without usable neighbors has no finite bound. Limit conclusions to physically defensible response sets. Distinguish the abstract two-profile witness from a realizable telescope configuration.
3. **Test the missing link between the theorem and the camera.** The existing main table takes γ = 1. For measured γ > 1 implement the known-budget pointwise estimator below and compare it with unrestricted protection on the same pixels. Check a direct two-scene LP against the order-statistic formula on small positive rational examples, boundary ties and held-out library subsets. Construct paired scenes with the same caps that realize or approach the predicted ambiguity. Store both explanations and an independent feasibility check.

For column dictionary V, cap vector h, unit-mass normalization per column and protection budget ℓ, use

\[
 U_{\ell,\gamma}(h)=\max_{|F|\le\ell,\;\lambda\ge0}
 \{\mathbf1^\top\lambda : V\lambda\le h,\quad
 (V\lambda)_{F^c}\ge h_{F^c}/\gamma\}.
\]

The lower inequality encodes the promise that a cap outside F is close to the optical value. A failed promise can create an unsafe upper estimate even when the program is feasible. Report infeasibility, unbounded cases, abstention, and failed coverage separately. Use the universal rule for primary protection. Evaluate the restricted rule only under a declared promise. Never infer that the log guard of 0.025 is a calibrated γ.

**Specific analytic test.** In Theorem 2 write \(a_{(j)}\) for the ordered ratios \(x_i/y_i\), \(a_{(0)}=0\), and \(M_k=\max_{x,y\in\mathcal V}a_{(k+1)}\), with \(\mathcal V\) the convex hull. For a fixed library, the proposed threshold for the second budget to admit an unrestricted maximizer is

\[
 \gamma_{\rm crit}=\max\left(1,\sqrt{\min_{\{x,y\in\mathcal V:\,a_{(k+1)}=M_k\}}
                           a_{(d-\ell)}/M_k}\right).
\]

This follows by testing whether **any** unrestricted maximizer meets the second inequality. Audit the corollary and compute a certified bracket by feasibility at the unrestricted optimum, enumerating supports on the eight-neighbor grid. One maximizing witness gives only an upper bound on this threshold. For k = ℓ = 0,1 compare both sides of the transition with calibrated cap slack. For k = ℓ ≥ 2 the existing two F606W grids already admit equality at γ = 1, providing a regression check. If uncertainty removes the worst-case benefit, report that limit and check separately whether any pointwise benefit remains. Do not equate worst-case equality with identical per-patch decisions.

**Scope limit.** Resolving universal five-fault optimality, verifying the entire analysis in Lean, training a network and adding unrelated image restoration benchmarks are optional research. They do not block submission of the finite-library result. Retain the Gaussian extension only with its separate assumptions, negative LCO result and clear formal scope.

## D1–D3. Build a defensible reference before measuring performance

### Data and split

* **Pilot only.** Search [MAST](https://mast.stsci.edu/) for GO-10424, NGC 6397. The [original reduction paper](https://arxiv.org/pdf/0803.0740) reports long F606W and F814W integrations and two short exposures at each of 1, 5 and 40 seconds per filter. It also documents charge-transfer errors. Check time gaps, overlap, focus, background and independent usable stars. These are separate exposures. Do not assume identical optics or simultaneous scenes.
* **Calibration and confirmation.** Inventory the [Cohen et al. bulge sample](https://doi.org/10.3847/1538-3881/aac889) for its short and dithered long F606W exposures. For replication consider unused fields from the [ACS globular cluster survey](https://doi.org/10.1088/0004-6256/135/6/2055), including F814W. GO-10775 has already appeared in earlier work. Mark new fields from that program as within-program transfer. Confirm program IDs, public access, exposure products, saturation and overlap from headers before promising a sample size. These are acquisition candidates.
* **Independence.** Cross-match sky footprints, exposure root names and star IDs against all previous ACS studies, including the two deepCR archives. Exclude prior sky fields from confirmation, including 10775 visits 07 and 08 and any uncertain duplicates. Keep all filters, overlapping exposures and repeats of each field together. Use the pilot to design a field-level precision calculation. Start with a planning target of at least four calibration and twelve unseen test fields across programs, subject to eligibility. More stars in one cluster cannot substitute for additional fields. If the available fields cannot support meaningful inference, report descriptive results and limit the transfer claim.
* **Freeze.** Create a sorted eligibility list using metadata and reference quality only. Stratify by program, crowding and filter, assign complete fields deterministically with an archived seed, and hash the split, method settings and analysis script before seeing test predictions. Use disjoint local PSF calibration stars and evaluation stars. Set aside a test-only failure log. Any substantive change after opening the test split makes that analysis exploratory.

### What to measure

Define the target as the expected optical signal before clipping in a particular native long-exposure detector pixel, in electrons with a consistent sky convention. A short-exposure total flux is a different observable. Estimate position and flux from unsaturated short images, propagate them through the independently estimated long-exposure effective PSF, pixel aperture, exposure scale, subpixel shift, distortion, charge transfer, color and background. Fit the PSF on other stars. Withhold the target pixel and its evaluation neighbors from the reference fit. Test a second reference construction on a subset to expose circularity. Keep temporal variability, unresolved blends and registration failures visible as separate strata.

1. Validate cross-exposure predictions on stars unsaturated at both exposure times. Mask the target center before computing its bound. Compare the independent prediction with the withheld noisy reading, propagating the latter's noise. Check bias and interval reliability versus phase, brightness, distance from readout, spatial position and crowding. Report interval width. A very wide interval can conceal errors.
2. Only after that check, evaluate genuinely saturated centers selected by short exposures and instrument metadata. Use [ACS quality flags](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions) to distinguish full well (256) from digitizer saturation (2048). Track bleeding, sink pixels, missing sites, bad columns and unreliable neighbors separately. Avoid resampled or cosmic-ray-cleaned products for the primary pixel test. Do not assign a saturated neighbor a finite cap merely from its recorded code. Remove an unusable coordinate, record the reduced geometry, or abstain.
3. Calibrate cap validity separately from cap tightness. Propagate shot noise, read noise, gain, quantization, background and shared calibration error. For a reference neighbor interval [l,u], h ≥ u supports validity and h < l contradicts it. On positive l, h/l is a conservative slack estimate. Handle near-zero signals separately. Calibrate the joint patch event across retained neighbors and the allowed exception count, preserving correlations. Use disjoint reference measurements or separate calibration stars. Quantify uncertainty in the response library independently of measurement noise. Keep the old five-unit boxes and log guard only as sensitivity controls.
4. Check whether the library covers uniform sky, off-grid source phases, distant wings and broader scenes. Compare its predictions on untouched stars with the [instrument response grids](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/psf). Declare restrictions on the scene model and fit any enlargement solely during calibration. A finite grid check cannot establish uniform continuous optical coverage.

## Remaining experiments

| ID | Comparison and data | Measurement and decision |
|---|---|---|
| E1, primary | Masked unsaturated stars and genuinely saturated stars, analyzed separately. Compare universal pointwise LP, simultaneous bank, calibrated per-support geometric rule, Gaussian and normalized sums on identical valid neighbors. Add the known-budget rule when its promise can be assessed | Report interval contradictions, tightness, abstention and missingness by field. A model that misses brighter sources loses its practical safety claim |
| E2, fault mechanism | On clean measured patches add controlled one-sided cap inflation at 0, 1, 2, 3, 4 and 7 of eight sites. Enumerate all supports on a fixed subset, include clustered and random patterns plus near-worst witnesses. Vary inflation from small through effectively absent caps. Separately stress a depressed cap, clipping and bloom | Check the predicted ratios, shared-cap feasibility, budget misspecification, and transition with γ. Label injected corruptions explicitly. Never count them as native defects |
| E3, optical uncertainty | Compare pooled responses with a shared calibrated focus and detector region, with and without a calibrated mismatch allowance. On a small subset compare dense phase interpolation, field-edge profiles, off-axis wings and sky terms | For a union of allowed optical states maximize the within-state LP over all plausible states. A single best fit can falsely exclude a star. Report coverage cost, useful tightening and guard sensitivity on held-out fields |
| E4, practical competition | Use a validation-chosen scalar, geometric bound, normalized PSF filter, L.A.Cosmic and a public deepCR checkpoint where inputs and training provenance are compatible. Fit scalar thresholds on calibration fields only. Include a wing-fit photometric estimate with a calibrated upper interval for E1 | Keep brightness bounds separate from detection scores. Evaluate full-frame methods on native frames or valid-context tiles and report common candidate masks, edge loss, unmarked warnings, marked recall and abstentions. Reserve full-frame precision–recall for complete labels. Record overlap and unusable checkpoints. Preserve the hindsight scalar as an oracle |
| E5, numerical cost | Time the filter bank, uncached LP, certificate reuse, known-budget enumeration and simple baselines on the same hardware and image list | Record preprocessing, response load, per-frame time, median and 95th-percentile time, peak memory, cache size, solver failures and near-boundary disagreements. Replay decisions with an independent checker and investigate every mismatch |
| K1, completeness | Resume the [Kwon archive](https://doi.org/10.5281/zenodo.4295902) under the [existing protocol](phase4_final/KWON_PROTOCOL.md) in isolated paths. Verify all 33 ranges, assembled 2,174,736,880 bytes, publisher checksum and gzip trailer. Compare the existing 19 range hashes | Preserve the first seven visits as frozen evidence. Add all eligible remaining F435W and F814W visits, still excluding F606W. Score previously unseen frames separately and report combined counts without double counting. A failed integrity check blocks a complete-archive claim. A verified subset can support a narrower paper if the limitation remains explicit |

For actual defect claims, require independent dark frames or contemporaneous quality evidence and verify persistence in detector coordinates across dithered images. Use the earlier Andor or Stellina archives only if their own response models and comparable references can be justified. Otherwise limit the study to optical compatibility. Do not pool fixed defects, particle hits and clipped stars into one binary target.

## Frozen analysis and decision rules

* For independent reference interval [L,H] and reported upper bound U, count U < L as a contradiction conditional on reference validity, L ≤ U < H as unresolved and U ≥ H as covering the interval. Report all three, abstentions, unbounded outputs and reference exclusions. These are diagnostics. A reference interval also has uncertainty. With L > 0 the true inflation ratio lies in [U/H,U/L] if the interval holds.
* Compare methods on all eligible cases and on common finite outputs. For tightness use paired log ratios of positive upper bounds and report reference-relative excess separately. Publish absolute numerators, denominators, median and upper tail, stratified by saturation, brightness, crowding and valid site count. Report detector outcomes per field with both equal-field and pooled summaries. Repeated stars and frames stay together.
* **Proposed planning margins.** Before confirmation, set one primary comparison against the calibrated geometric rule. A practical advantage would require at least 5% lower typical finite bounds without more than one percentage point increase in contradictions or abstentions. These are design choices, not established safety levels. Justify or revise them on pilot data using reference uncertainty and application costs, then freeze them. Define a separate absolute contradiction tolerance and reference-width limit with the same justification. If both methods remain too loose for the intended decision, limit the claim to relative tightening.
* For each field use the median paired log ratio and the two differences in rates. Average fields equally. Use paired resampling of entire fields within program for one-sided 95% limits if the pilot confirms reliable coverage. Require the upper limits for all three endpoints to fall below log(0.95), 0.01 and 0.01 respectively if those margins are retained. Check sensitivity by removing one field at a time. Estimate necessary field counts by pilot simulation before the freeze. Do not bootstrap individual pixels or interpret all-zero events as zero risk. With sparse independent fields or degenerate intervals, report the observed field outcomes and decline a population claim. Treat all other comparisons as secondary and avoid selecting a winning operating point on the test fields.
* Record the full denominator flow from archived exposures to fields, stars, neighborhoods, eligible references, finite answers and flags. If the physics or calibration fails, keep the counterexamples and revise the application claim. If the theorem holds but practical gains vanish, a limits paper remains possible. If earlier work subsumes the theorem and reliable gains also vanish, stop and redirect.

## Submission package

**Proposed venue — [SIAM Journal on Imaging Sciences](https://epubs.siam.org/journal/siims/about), full article.** The combination of an inverse problem, a sharp mathematical result and calibrated camera evidence fits its scope. This is a recommendation. A venue change needs a fresh format check. Preserve the existing two-column PDF as a working copy. Reformat a separate submission source using the [journal instructions](https://epubs.siam.org/journal/siims/instructions-for-authors). The current 25 IEEE-style pages are not a SIAM page count.

### P1. Single narrative and figures

1. Open with one measured saturated star, the withheld pixel, the available caps and two competing optical explanations. State what the camera can and cannot resolve. Explain the loss, response class and one-sided failures in physical units.
2. Put the minimax threshold, proof, sharp witness, known-budget computation and relation to the pointwise bound in the core paper. Separate established statistics from the specific result. Include a plot of cost versus budget and allowance with the measured range, and show the practical consequence of exceeding it.
3. Show the frozen data split and exclusion flow, reference validation, per-field coverage versus tightness, ablations, compute cost, and matched detection comparisons. Include one clear failure, one unresolved case and one successful decision selected by a stated rule. Keep extra derivations, certificate formats and full diagnostics in one supplement. Remove appendix material with no role in the primary argument from the submission only.
4. Reconcile every number and claim with a run ID. Verify each citation against the original source, including the closest competing result. Restrict the abstract and conclusion to the actual populations and assumptions.

### P2. Independent reproduction

Prepare a versioned source bundle, locked environment, small legal-to-share numerical fixture, raw-data acquisition manifest, frozen configs, result tables, exact certificates, figure generators, license inventory, and commands for a quick check and a full retained study. Run from a fresh clone without the development caches. Document Windows-specific tools, disk and time requirements. Make checks fail on missing or mixed cohorts. Verify hashes, decision counts, numerical tolerances, citation links, theorem numbering and the PDF on a second machine or environment. Have a reader outside development review both proofs and the physical calibration protocol. Record each objection and resolution.

### P3. Author and portal checklist

Follow the [author instructions](https://epubs.siam.org/journal/siims/instructions-for-authors), [editorial policy](https://epubs.siam.org/journal/siims/editorial-policy) and [tool-use policy](https://epubs.siam.org/artificial-intelligence) in effect on submission day.

- [ ] Obtain author approval of order, affiliations, corresponding contact, contributions, funding, conflicts, acknowledgments and any prior dissemination. Confirm originality, exclusive submission and responsibility for proofs, data and code. Include the required truthful disclosure of tool assistance and responsibility statement.
- [ ] Prepare manuscript PDF with inline figures within 5 MB, title and running title within the journal's respective conventions, a single-paragraph abstract up to 250 words, keywords and MSC classifications. Target under 30 pages in SIAM format for the core. Longer papers receive extra scrutiny.
- [ ] Prepare a PDF cover letter explaining the exact distinction from prior work, significance, scope, evidence and any preliminary versions. Include TeX sources and bibliography in the retained production folder.
- [ ] Prepare one supplemental text-and-figures PDF and one reproducibility ZIP where appropriate. Include the journal's supplementary index with description and justification per item. Confirm redistribution permissions, archive acknowledgments and data/code availability. Provide retrieval instructions for restricted images.
- [ ] Inspect grayscale figures, font embedding, cross-references, file sizes and submission preview. Confirm author sign-off before uploading or submitting. Archive the final version, manifest, repository revision and receipt.

## Final decision

**Submit the application claim** when the priority review supports a distinct result, the proof survives adversarial review, the independent brightness reference is credible, the prespecified practical criteria pass and the package reproduces.

**Submit a narrower limits paper** only if the mathematical advance stands independently and the measured failures or small effects are informative. Explicitly remove deployment, calibrated safety or detector-superiority claims that failed testing.

**Hold** if the core theorem is subsumed without another contribution, any proof or data leakage issue remains unresolved, or the evidence cannot be reproduced. Start with R0, then run T1 and D1 in parallel before scoring additional images.
