# SWaD-PnP research progress

## 15 December 2026 · Captured RAW restoration falsification

The follow-up first-step check on all 29 upper-saturated blocks found a mean upper-endpoint inlier posterior of 0.977 and mean conditional target excess of 0.034. The conditional target trailed the observed-target control by 0.394 dB on upper-sample MSE after bounding the first data update and by 0.250 dB after one denoiser call. This locates the sign of the failure before the denoiser. The [novelty strategy](SWAD_PNP_NOVELTY_STRATEGY.md) ranks a representation-correct code likelihood, operator-dependent endpoint value, and a paired real clipping/defect benchmark; its current verdict is REVISE. No main-algorithm change was made.

An exploratory full-continuation partition on the same 29 saturated RAW blocks found −0.032 dB for an upper-only target and −0.037 dB for a lower-only target versus the shared-weight observed-target control; the two-sided target was −0.069 dB. Upper-only correction won on zero blocks. A public eight-image deconvolution dataset was screened but excluded because its nonlinear response, post-response noise and quantization differ from the current forward model. The archive was removed after inspection. [Partition results](ia_pnp/target_partition_summary.json) · [Dataset screen](SWAD_PNP_NOVELTY_STRATEGY.md)

A bounded posterior-mean measurement update under an explicit Gaussian split prior was tested as a nonheuristic alternative. It scored 34.261 dB after one denoiser versus 36.003 dB for the same-weight observed-target control on the 29 already explored saturated RAW blocks. Locally centered 48- and 96-node quadrature scores differed by at most 0.0048 dB. Rejected this candidate without modifying the main algorithm or claiming novelty. [Derivation, limits and rows](ia_pnp/BOUNDED_POSTERIOR_PILOT.md)

Ran a fixed 87-block SIDD-CC paired RAW diagnostic across 29 benchmark instances, using three Bayer-plane position choices per instance and matched HQS, SWaD-PnP and same-weight observed-target controls. SWaD-PnP gained +0.587 dB over HQS (entry-bootstrap interval [+0.251,+0.880]) but lost 0.090 dB to the observed-target control (interval [−0.192,−0.013]). With 5% endpoint and 10% uniform replacements injected into captured noise, its margins were +0.307 dB versus HQS and −0.028 dB versus the same-weight control. Scanned all 928 available blocks for captured upper saturation; the 29 blocks meeting a 1% threshold came from only four instances. In that subset, the target control led by 0.069 dB whole-block and had lower error at saturated samples. Native noisy values below zero averaged 5.99% of the fixed 87-block panel and were clamped for the existing likelihood, a documented representation mismatch. These findings do not support a real-sensor benefit from the conditional target. [Full report and reproduction](ia_pnp/REAL_RAW_VALIDATION.md) · [Captured-noise summary](ia_pnp/real_raw_summary.json) · [Injected-fault summary](ia_pnp/real_raw_injected_summary.json) · [Saturation summary](ia_pnp/real_raw_saturated_summary.json)

The 29 previously evaluated position-0 blocks reproduced all 87 input, HQS and SWaD-PnP PSNR values exactly. The journal manuscript now includes the scoped real RAW diagnostic and cites SIDD-CC and the original SIDD release. It rebuilt as four US Letter pages with no undefined references or overfull boxes. The active [journal plan](SWAD_PNP_JOURNAL_PLAN.md) requires real mechanism validation and a faithful close-method comparison before a broad journal claim. The former calibration-based plans were preserved in `ia_pnp/real_calibration/manuscript_archive/`; calibration is outside the active paper.

## 15 December 2026 · Journal scope

Removed the reference-allocation study from the journal draft and refocused the title, abstract and limitations on the treatment of clipping and replacement in restoration. The calibration records below document completed experiments. [Current journal source](submission/final/swad_pnp_journal.tex)

## Measured white-reference repeatability and SWaD-PnP transfer

Measured native white and dark TIFFs from distinct 550 nm LOROS units in the same lab. The two held-out 400-pixel ROI means shifted by at most 0.0652% and 0.0532%. Raw contiguous 16-pixel tiles deviated by about 2.8% RMS. A two-frame flat-field fit reduced this to 0.244% and 0.272%. Short-session DN repeatability cannot certify absolute electron yield. The equal-budget risk bounds separated for camera 3 under the measured shift proxy and overlapped for camera 6 at matched band. The six-photo synthetic SWaD-PnP check found that 2 reference sites per 64 improved mean MSE in the shot/read control while 8 and 16 worsened it versus all-scene nominal. Simple post-reconstruction gain correction matched or beat reference gain in the data step in the listed comparisons. This acquisition analysis is preserved outside the active journal paper. Independent-lab absolute reference validation remains open. [Results, code and reproduction](ia_pnp/real_calibration/reference_budget/README.md)

On held-out real SCT5 and SCT99 captures, all 64 scene measurements with a premeasured white response gave lower relative-radiance MSE than allocating 2, 8 or 16 sites to fresh white-reference codes. The flat-target result supports reporting absolute and relative acquisition decisions separately. [Real relative-radiance results](ia_pnp/real_calibration/reference_budget/real_relative_results.json)

## Finite-sample calibration risk

The independent LOROS audit reproduced 24 ambiguity witnesses, 24 finite-family upper radii with a 0.00001-electron allowance, and 153 continuous-envelope checks. At the same 64-pixel budget, all-scene absolute electron estimation with unknown calibration has a worst-case MSE lower bound of 5,979 electrons². An explicit 48-scene/16-reference estimator has an upper bound of 3,176 electrons² when the reference yield is known within ±0.2%. The bounds overlap with ±0.5% yield uncertainty. These comparisons use the native 12-bit LOROS model and apply to a declared absolute electron-exposure target. The next validation is to check whether the reference accuracy assumed in the model is physically available on an independent sensor and whether the predicted benefit carries into full-image SWaD-PnP. [Risk analysis](ia_pnp/real_calibration/MINIMAX_RISK_ANALYSIS.md) · [Saved figure](ia_pnp/real_calibration/risk_comparison.pdf) · [Independent dataset screen](ia_pnp/real_calibration/CALIBRATION_PRIOR_ART.md)

## Journal direction

This historical direction proposed combining sensor calibration and restoration. It was superseded by the 15 December journal scope above. The original [calibration roadmap](ia_pnp/real_calibration/manuscript_archive/SWAD_PNP_JOURNAL_PLAN_calibration.md) and [proof plan](ia_pnp/real_calibration/manuscript_archive/SWAD_PNP_PROOF_AND_VALIDATION_PLAN_calibration.md) are preserved outside the active manuscript.

## 14 December 2026 · Measured calibration uncertainty

Completed the known-versus-unknown sensor comparison using four measured LOROS calibration runs at native 12-bit depth and two coarser code depths. At a signal of 8,192 electrons and 64 pixels, unknown sensor calibration added about 159 electrons of ambiguity across measured fits. A continuous calibration envelope bounded the increase between about 149 and 159 electrons. With a fixed white-reference response most of the relative radiance ambiguity from conversion gain cancels. The report records the sensitivity to refitting the reference response, the full numerical bounds, and the dataset provenance. [Calibration report](ia_pnp/real_calibration/README.md)

## 13 December 2026 · IA-PnP exploratory branch

**REVISE.** Completed the primary-literature comparison, identifiability and risk analysis, exact photon-model feasibility check, and four isolated executable probes. An exact three-code alias changes the recoverable intensity. At eight bits the tested unknown-channel pairs yielded only modest KL changes relative to the known-channel controls. A fixed-budget calibration design favored reference pixels at three codes and all-scene sampling at 256 codes. A direct scalar comparison using the frozen SWaD likelihood found no uniform benefit from averaging over sensor uncertainty. The results do not justify a manuscript or full-algorithm revision.

[Ranked contributions and decision](ia_pnp/NOVELTY_FRONTIER.md) · [Run protocol and saved outputs](ia_pnp/IDENTIFIABILITY_EXPERIMENT_PLAN.md) · [Falsification report](ia_pnp/FALSIFICATION_REPORT.md)

**Next research task.** Test the equal-budget reference design under the measured sensor model and repeat the absolute and relative radiance comparisons on an independent camera. The frozen submission archive SHA-256 is f3d551c517f07c50c458c762296a754dabbcaf3785a79b898d45a9a4b8d20c15.

## 12 December 2026 · Phase 1

| Item | Status and evidence |
|---|---|
| Preservation and provenance | Verified 131 archive members against their original bytes. No historical Git commit exists. [Manifest](phase1_evidence/manifest.csv) · [local snapshot](phase1_evidence/original_swad.zip). |
| Audit | Completed repository, manuscript, figure, dataset and checkpoint inventory. All 222 metric cells reconcile with archived group means. Historical per-image/per-seed evidence is unavailable. [Audit](AUDIT_REPORT.md) · [trace](phase1_evidence/table_trace.csv). |
| Negative findings | Gate removal has the same archived PSNR means on all three ablation tasks. Inner x-clipping violates the fixed-weight derivation. Identity performance conflates repair, prior conditioning and call count. |
| Executed diagnostics | Original smoke completed with both cached priors. Independent dense FFT diagnostic executed four kernels. These checks are separate from the publication benchmark. [Smoke output](phase1_evidence/legacy_smoke.log) · [probe measurements](phase1_evidence/legacy_fft.json). |
| Literature | Closest IRLS diffusion, mixed-fidelity, adjustable denoiser, Poisson splitting and blind parameter-estimation studies identified. Source links and publication status recorded. [Novelty matrix](NOVELTY_MATRIX.md) · [bibliography](phase1_evidence/verified_references.bib). |
| Readiness | Quadro T1000 and both pretrained priors available. Native full Urban100, Kodak24, an independent development/validation split and suitable real-noise evaluation pairs still require verified acquisition. No method/configuration freeze or held-out publication run has occurred. |
| Next milestone | Correct and test the internal linear solve and valid-support statistics against the preserved implementation. Then establish scene-disjoint splits before comparing alternative weights, estimators and activation mechanisms. [Plan](RESEARCH_PLAN.md). |

## Replaying Phase 1 diagnostics

From the original project root with the existing environment and cached weights, run the commands below in PowerShell. The table script recreates its audit CSV from archived means; the CPU probe prints the measured JSON. The smoke test uses a legacy benchmark image. No command here launches the publication benchmark.

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe phase1_evidence/trace_tables.py
.\.venv\Scripts\python.exe phase1_evidence/probe_legacy_fft.py
.\.venv\Scripts\python.exe tests/test_swad_pnp.py
```

## 12 December 2026 · Phase 2 and initial Phase 3 screening

| Item | Status and evidence |
|---|---|
| Corrected operators and statistics | Implemented the unclipped FFT x-step, fixed-weight ADMM, matching CG option, valid-support estimators and conditional HQS path. Eight synthetic checks and the pretrained integration smoke passed. |
| Fixed-weight solver trade-off | On 18 small quadratics, three PCG steps were closer to the dense solution than three ADMM steps in median L2 error. Larger-scale restoration and timing remain pending. |
| Statistical pilot | Recorded 375 rows with synthetic shot/read truth, impulse labels and smooth/texture strata. ROAD alone showed substantial missed detections, particularly for random-valued impulses and missing data. |
| Development evidence | Acquired official McMaster and hashed its 18 RGB images. Executed a matched four-call identity restoration comparison on eight development crops. ROAD + HQS led both mixed cases, while ordinary HQS led Gaussian. The scope is exploratory. |
| Pending | Continued Phase 3 work on calibrated activation, texture-aware estimation and mixed deblurring. Full independent validation, baseline verification, locked configurations, held-out runs and the manuscript rewrite are still pending. No conference performance claim has been made from these measurements. |

[Phase 2 methods, commands and evidence](phase2_evidence/README.md) · [Changes](CHANGELOG.md).

## 12 December 2026 · Activation validation and blur transfer

- Reconstructed parent-source groups from the McMaster authors' figures and interrupted the provisional crop split before validation. The completed split uses five source photographs for threshold selection and three disjoint photographs for validation.
- Froze a Pearson kurtosis threshold of 5.0 on locally standardized residuals. On all 135 reserved draws, it selected the intended branch according to planted impulse presence. It preserved the Gaussian HQS output and the mixed-regime PSNR gains of the fixed repair branch. It missed an observed gain from repair on the impulse-free shot/read condition.
- Tested the unchanged gate on unmasked and masked motion blur. It gained 3.02 and 2.36 dB versus matched HQS in the two mixed conditions. Three-step ADMM and PCG exchanged small PSNR differences and all ADMM subproblems hit the cap. Solver selection and generalization remain pending.
- Verified complete paired grids and recorded scene IDs, seeds, input and checkpoint hashes, activation decisions, scores and timing. [Activation report](phase3_activation/README.md).

## Experimental repair-benefit selector

Implemented an observation-only selector, live restoration command and paired replay benchmark. Verified 234 McMaster observation hashes, held-out input invariance and two end-to-end restorations. On previously examined McMaster validation the selector gained 0.0455 dB over the frozen gate. On 48 fresh CBSD68 draws it lost 0.0303 dB. Retain the implementation as an experimental ablation. General improvement and a publication-level novelty claim remain unestablished. [Results and commands](phase3_activation/REPAIR_BENEFIT.md).

## Censored replacement likelihood and frozen Kodak evaluation

- Implemented and tested the quadratic data majorizer and the single-image inference entry point. The method distinguishes clipped inliers from two signal-independent replacement components and estimates rates and a variance map from a common pilot.
- Evaluated five development McMaster photographs and froze the candidate, matches, Kodak protocol and primary contrast before Kodak scoring. Acquired and verified the 24 Kodak source file hashes and cached DRUNet SHA-256.
- Completed all 1,176 paired method evaluations on Kodak. The mean difference over the four impulse tasks was +0.504 dB against gated ROAD. The paired 95% interval was +0.337 to +0.717 dB. The difference was positive on 23 of 24 photographs. Scope is synthetic corruption of central RGB crops.
- Assembled the anonymous IEEE ICIP 2027 manuscript, CSV records, generated tables, uncertainty plot, internal review and submission checklist. [Submission package and reproduction](submission/README.md).

## P0 · Mathematical verification of the censored likelihood

| Status | Task and evidence |
|---|---|
| VERIFIED | Completed the missing Phase 1 derivation and checks for likelihood normalization, conditional moments, quantization, EM calibration, gradient tangency and the censored weighted system. The largest normalization and gradient discrepancies were 1.18e-13 and 1.81e-8. Three blur PCG steps reduced the augmented surrogate from 11.22725 to 1.38446. The dense minimum was 0.80223. |
| VERIFIED | Reproduced a wrong-sign float32 clipping correction in the frozen formula at standardized distance 231, on CPU and CUDA. Implemented a stable endpoint calculation and compared it with independent quadrature. The largest float32 relative excess error was 3.20e-6 across the two devices. The benchmark snapshot and source hashes remain valid. |
| FAILED, resolved | The first verification attempt failed the normalization assertion. Its quadrature passed a float32 mean into the float64 reference, rounding the upper-bound subtraction. With the fixture corrected to use float64 throughout, the checks passed. |
| PENDING | Complete Phase 2's focused prior-art review of censored regression, clipping-aware deconvolution, and robust EM restoration, extending the existing novelty matrix without repeating earlier PnP searches. Then implement Phase 3's endpoint-only discrimination benchmark using corruption-order-aware labels. Register the stable endpoint implementation explicitly for future restoration runs. Its effect on reconstruction remains unmeasured. |

Changed `src/swad_pnp/censored_numerics.py`, `tests/verify_censored_math.py`, `MATHEMATICAL_VERIFICATION.md`, `phase2_evidence/censored_math_verification.json`, and this progress log. No checkpoint or dataset is needed for this check. No active execution blocker remains. The focused prior-art review requires publication access and no GPU.

Executed from the repository root:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
.\.venv\Scripts\python.exe tests/verify_censored_math.py phase2_evidence/censored_math_verification.json
```

Next action: search original papers for robust Tobit contamination models and clipped-image reconstruction with explicit replacement components, then compare their likelihood and reconstruction updates directly against the equations in the verification report. [Derivations and verification](MATHEMATICAL_VERIFICATION.md) · [Raw measurements](phase2_evidence/censored_math_verification.json)

## P0 · Focused prior-art review and endpoint-score identity

| Status | Task and evidence |
|---|---|
| VERIFIED | Reviewed prior papers on mixture Tobit, posterior-weighted robust deconvolution, and saturation-aware deblurring. Cho et al. (ICCV 2011) already use inlier posteriors as weights. Shu et al. (WACV 2024) already couple clipping-aware target adjustment with a PnP prior and test pretrained DRUNet. Frame SWaD-PnP as a specific extension of the joint imaging likelihood and data update. |
| VERIFIED | Derived and executed a check of endpoint ranking equivalence. At a common prediction and scale, the endpoint posterior log odds is strictly increasing in the standardized residual. Identical ordering on 13,240 simulated endpoint samples gave AUROC 0.90083 and average precision 0.90166 for each score. On 52,296 interior samples the matched Cho et al. and SWaD-PnP weights agreed within 2.22e-16. These are known-parameter numerical checks. |
| PENDING | Implement Phase 3's endpoint image experiment. Add an evaluation-only final component label after missingness and replacement, then calibrate thresholds on scene-disjoint development data. Test matched-prediction ranking, probability calibration and reconstruction error on genuinely clipped samples and replacements. |
| PENDING | Revise the manuscript citations and benchmark the closest published methods. The existing compiled manuscript predates the review. The public Cho archive describes MATLAB code. An executable author release for Shu et al. was not verified. |

Changed `LITERATURE_REVIEW.md`, `NOVELTY_MATRIX.md`, `scripts/check_endpoint_ranking.py`, `phase3_activation/endpoint_ranking_identity.json`, and this progress log. The CPU diagnostic needs no checkpoint, dataset, or GPU. It completed successfully. No experimental blocker arose. The first attempt to write the literature report failed because a literal backtick conflicted with the tool's JavaScript string. The corrected write succeeded.

Executed from the repository root:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
.\.venv\Scripts\python.exe scripts/check_endpoint_ranking.py phase3_activation/endpoint_ranking_identity.json
```

Next action: derive evaluation labels from the existing simulator's pre-clipping, impulse and observation masks. Unit-test that an impulse replacing an already clipped value is labeled as a replacement and that missingness overrides both events. Use a development-only smoke test before launching the image evaluation. [Focused review](LITERATURE_REVIEW.md) · [Measured diagnostic](phase3_activation/endpoint_ranking_identity.json)

## P0 · Direct clipping and replacement experiment

| Status | Task and evidence |
|---|---|
| VERIFIED | Implemented final evaluation labels without changing the frozen simulator. The regression test checks labels on overlapping clipping, replacement and missingness, and validates the pre-clipping measurements and variance. Smoke-tested one McMaster image. Fitted and froze thresholds and residual calibration on five McMaster parent photographs with two draws per condition. |
| VERIFIED | Completed the new Kodak grid of 24 photographs, three fresh draws and five conditions. Validated 360 distinct observation hashes, 4,320 classification records and 10,800 reconstruction records. The Kodak photographs were previously evaluated on aggregate restoration, so this is a new diagnostic on known scenes with independent corruption seeds. |
| VERIFIED | On exact endpoints, the shared-prediction posterior and residual reached the same within-photo AUROC. The posterior reduced salt-and-pepper denoising Brier score by 0.01879, paired 95% interval 0.01471–0.02206 lower. Motion salt-and-pepper improvement was 0.01307 and the paired interval included zero. |
| VERIFIED | Conditional target correction reduced genuinely clipped measurement MSE by 0.89–2.06 dB across condition means after one identical prior call. Whole-image gains under masked motion were 0.025–0.045 dB. Individual blur regressions are retained in the records and a single case was replayed to illustrate this limitation. |
| VERIFIED | The archived regression replay matched its source hash and image MSEs. Generated both the least-improved salt-and-pepper denoising panel and the actual masked-motion regression panel. |

Changed `src/swad_pnp/corruption_truth.py`, `tests/test_corruption_truth.py`, `scripts/endpoint_analysis.py`, `scripts/run_endpoint_validation.py`, `scripts/summarize_endpoint_validation.py`, `scripts/replay_endpoint_case.py`, `scripts/plot_endpoint_validation.py`, the endpoint report and results directories, and this progress log. The GPU run used the cached DRUNet and Kodak files. Allow several minutes for reproduction on the Quadro T1000. No full benchmark rerun or remaining execution blocker.

Executed with project Python, `PYTHONPATH=src` and `HF_HUB_OFFLINE=1`:

```powershell
.\.venv\Scripts\python.exe tests/test_corruption_truth.py
.\.venv\Scripts\python.exe scripts/run_endpoint_validation.py smoke phase3_activation/endpoint_smoke
.\.venv\Scripts\python.exe scripts/run_endpoint_validation.py development phase3_activation/endpoint_development
.\.venv\Scripts\python.exe scripts/run_endpoint_validation.py kodak phase3_activation/endpoint_kodak --calibration phase3_activation/endpoint_development/calibration.json
.\.venv\Scripts\python.exe scripts/summarize_endpoint_validation.py phase3_activation/endpoint_kodak
.\.venv\Scripts\python.exe scripts/replay_endpoint_case.py phase3_activation/endpoint_kodak 12 motion_salt 910429
.\.venv\Scripts\python.exe scripts/plot_endpoint_validation.py phase3_activation/endpoint_kodak
```

Next action: build a paired development runner that varies only the denoiser-input clipping bound and the weighted normal-equation solve. Use the existing callable operators and keep each shared pilot fixed for all variants. [Direct-validation report](phase3_activation/ENDPOINT_VALIDATION.md)

## P1 · Matched clipping and solver-budget development check

| Status | Task and evidence |
|---|---|
| VERIFIED | Ran a 32-row smoke test followed by 320 paired rows across five McMaster development photographs and two fresh draws per condition. The branches share one pilot, identical targets within each solver comparison, and one additional prior call. |
| VERIFIED | At matched bounds, uniform FFT and three-step PCG agreed to reported PSNR precision. The extended bounds changed PSNR by +0.020 dB with uniform FFT on Gaussian motion blur and by −0.080/−0.071 dB with three-step posterior PCG under masked salt-and-pepper/uniform replacements. |
| VERIFIED | For weighted masked blur, three PCG steps were within 0.011 dB on mean PSNR of the 100-step reference. Median relative residuals were 7.19e-4 and 6.19e-4. The raw files record 1, 3, 5, 10, 20 and 100 caps, relative residual, objective, PSNR, SSIM, synchronized solver/prior timing and allocated GPU memory. |
| VERIFIED | With all other inputs matched, uniform mask weights lost 0.747 and 0.549 dB versus posterior precision under the two mixed blur tasks at extended bounds. |
| FAILED, resolved | The first final plotting command encountered an indentation error. The subsequent execution request encountered an automatic approval usage limit. Corrected the parser error and retried after the service's stated time. Rendering and the GPU experiments completed. No execution blocker remains. |
| PENDING | Validate the full continuation under matched bounds and audit denoising level and continuation schedule independently. Then freeze the fairness-corrected configuration before expanded held-out evaluation and comparisons with Cho et al. and Shu et al. |

Changed `scripts/run_solver_fairness.py`, `scripts/summarize_solver_fairness.py`, `phase3_activation/SOLVER_FAIRNESS.md`, smoke/development raw CSVs and their summaries, and this progress log. This check runs on the T1000 in roughly a minute with locally cached weights. A full-continuation test will require three additional evaluations per configuration and should use a small development pilot.

Executed from the project root with project Python, `PYTHONPATH=src` and `HF_HUB_OFFLINE=1` for GPU runs:

```powershell
.\.venv\Scripts\python.exe scripts/run_solver_fairness.py phase3_activation/solver_fairness_smoke.csv --smoke
.\.venv\Scripts\python.exe scripts/run_solver_fairness.py phase3_activation/solver_fairness_development.csv
python scripts/summarize_solver_fairness.py phase3_activation/solver_fairness_smoke.csv phase3_activation/solver_fairness_smoke_summary.csv --expected 1
python scripts/summarize_solver_fairness.py phase3_activation/solver_fairness_development.csv phase3_activation/solver_fairness_summary.csv
```

Next action: keep the same 30 paired development observations and test three complete continuation steps using matched display or extended bounds on quadratic HQS and SWaD-PnP. Record full-image PSNR and the isolated effect of the clipping policy before testing schedule changes. [Solver fairness report](phase3_activation/SOLVER_FAIRNESS.md)

## 13 December 2026 · P1 full-continuation fairness

| Status | Task and evidence |
|---|---|
| VERIFIED | Tested HQS and SWaD-PnP with both clipping policies for all three continuation steps. All 120 four-call paths were present. Verified all 30 observation hashes and 60 archived first-update PSNRs. The largest reproduction discrepancy was 0 dB. |
| VERIFIED | With shared [0,1] bounds, SWaD-PnP gained 0.069 dB on Gaussian motion blur, 1.265 dB on masked salt-and-pepper, and 1.122 dB on masked uniform replacement versus HQS. With shared extended bounds the gains were 0.066, 1.342 and 1.129 dB. The mixed-policy control gave 0.061, 1.089 and 0.946 dB. |
| VERIFIED | Moving SWaD-PnP alone to extended bounds cost about 0.18 dB on both masked conditions. Matched bounds preserved its advantage on these development observations. Use [0,1] as the provisional common continuation bound. |
| PENDING | Isolate the effects of denoiser conditioning and the continuation schedule on development. Freeze the fairness-corrected configuration afterward. Expanded held-out evaluation and stronger published comparisons remain open. |

Changed `scripts/run_continuation_fairness.py`, `scripts/summarize_continuation_fairness.py`, `phase3_activation/CONTINUATION_FAIRNESS.md`, the raw and summary CSVs, and this progress log. The run used 390 DRUNet evaluations including shared pilots and local cached files. There were no failed runs or execution blockers in this step.

Executed with project Python, `PYTHONPATH=src` and `HF_HUB_OFFLINE=1` for GPU inference:

```powershell
.\.venv\Scripts\python.exe scripts/run_continuation_fairness.py phase3_activation/solver_fairness_development.csv phase3_activation/continuation_fairness_development.csv
python scripts/summarize_continuation_fairness.py phase3_activation/continuation_fairness_development.csv phase3_activation/continuation_fairness_summary.csv
```

Next action: with a common [0,1] bound and the same paired development observations, vary denoiser conditioning independently of the data-step penalty schedule. Record PSNR by continuation step and freeze the configuration only after that check. [Full-continuation report](phase3_activation/CONTINUATION_FAIRNESS.md)

## 13 December 2026 · P1 independent continuation schedules

| Status | Task and evidence |
|---|---|
| VERIFIED | Crossed annealed or flat denoiser conditioning with annealed or flat data penalties for HQS and SWaD-PnP. Used the same 30 McMaster development draws, shared [0,1] bounds and four prior calls per path. Verified all observation hashes and six annealed anchors against the archived scores. |
| VERIFIED | The 240-path grid includes 180 new controls, six measured anchors and 54 archived reference paths. Equal-cell PSNR changes were −0.137 dB for flat denoising, −0.015 dB for flat penalties and −0.166 dB for flattening both. Flat denoising alone cost SWaD-PnP 0.208 and 0.192 dB in the two masked conditions. |
| VERIFIED | The recorded selection rule kept annealed levels and penalties for both methods. Froze the known-motion blur protocol with matched [0,1] bounds, four DRUNet evaluations and three PCG steps on weighted paths. Code, checkpoint and development evidence hashes are recorded. |
| PENDING | Evaluate a close published baseline and define the scene-disjoint expanded evaluation. The current freeze covers the common blur schedule and solver settings. The baseline-specific configuration, datasets and primary contrasts remain to be locked before held-out scoring. |

Changed `src/swad_pnp/continuation.py`, `scripts/run_schedule_sensitivity.py`, `scripts/summarize_schedule_sensitivity.py`, the protocol and its hashes, both result CSVs, the blur schedule freeze, the sensitivity report and this progress log. Inference used 588 DRUNet evaluations on the Quadro T1000 and the cached checkpoint. There were no failed runs or execution blockers.

Executed with project Python, `PYTHONPATH=src` and `HF_HUB_OFFLINE=1` for inference:

```powershell
.\.venv\Scripts\python.exe scripts/run_schedule_sensitivity.py phase3_activation/continuation_fairness_development.csv phase3_activation/schedule_sensitivity_development.csv
python scripts/summarize_schedule_sensitivity.py phase3_activation/schedule_sensitivity_development.csv phase3_activation/schedule_development_protocol.json phase3_activation/schedule_sensitivity_summary.csv phase3_activation/blur_schedule_freeze.json
```

Next action: inspect the published Cho et al. implementation and determine whether its published solver can run in this environment. Prepare a faithful development comparison and distinguish it from any four-call matched-prior adaptation. [Schedule study](phase3_activation/SCHEDULE_SENSITIVITY.md) · [Blur freeze](phase3_activation/blur_schedule_freeze.json)

## 13 December 2026 · P1 Cho et al. published baseline

| Status | Task and evidence |
|---|---|
| VERIFIED | Acquired the public MATLAB source and author examples, and verified the portable GNU Octave archive against its detached signature. The release ran all 15 iterations on the authors' supplied example. It scored 25.415 dB against the supplied reference, versus 25.521 dB for the shipped PNG. About 94.0% of output channel values agreed within one 8-bit code. |
| VERIFIED | Exported 30 development observations with all hashes matched to the archived continuation grid. The extension generated from the author source supplies the known missingness mask and periodic domain. The released solver is evaluated only on fully observed cases with its native boundary extension. |
| VERIFIED | All 40 development paths finished and the exported inputs reverified against the paired archive. With the demo coefficient 0.003 and a shared blind noise estimate, released Gaussian-motion Cho averaged 10.738 dB. The periodic-mask variant averaged 10.576, 7.439 and 6.953 dB across Gaussian, salt-and-pepper and uniform tasks. This is diagnostic evidence of poor preset transfer and requires a tuning check before extracting a comparison claim. |
| VERIFIED | A 12-path regularization probe on development photograph 04 checked the periodic forward prediction against the project operator. Maximum absolute discrepancy was 4.77e-7. At coefficient 0.10 the periodic-mask Cho variant scored 17.217 and 16.991 dB on the two masked impulse draws, ahead of SWaD-PnP by 1.568 and 0.708 dB. These are selected same-image settings on one photograph and seed. They establish sensitivity and a possible ranking reversal. |
| PENDING | Tune the Cho regularizer and inlier-noise scale on the parent-disjoint development split. Freeze the chosen policies before held-out scoring. A broader strength-tuned comparison remains open. |

Changed `.gitignore`, `scripts/export_cho_cases.py`, `scripts/run_cho_example.m`, `scripts/run_cho_development.m`, `scripts/run_cho_strength_probe.m`, `scripts/score_cho_baseline.py`, `phase3_activation/CHO_BASELINE.md`, measured JSON/CSVs, and this progress log. The workspace-local portable runtime and research caches are ignored by Git. Exact commands and runtime settings are in the report. The first signature check failed because the Git-hosted verifier rejected a Windows absolute keyring path. Verification with a relative keyring succeeded. The author example required 339 seconds. The four-worker development run produced all 40 outputs. The strength probe used six workers and produced all 12 outputs. No execution blocker remains.

Next action: use the established development photograph split to compare the 0.03 and 0.10 regularization region, with a small prespecified sweep of inlier-scale factors. Preserve the 0.003 diagnostic and the rank reversal. [Protocol and results](phase3_activation/CHO_BASELINE.md)

## 13 December 2026 · Frozen expanded evaluation and conference package

| Priority and status | Evidence |
|---|---|
| P1 VERIFIED · Published baseline calibration | Three periodic-mask GPU outputs reproduced adapted Octave with a maximum mean absolute error of 3.272e-6 and maximum PSNR difference of 1.907e-6 dB. Nine settings over 15 development draws produced 135 tuning rows. The chosen unmasked setting was λ 0.03 and scale ×1.25, with development PSNR 22.123 dB. The masked setting was λ 0.10 and scale ×1.00, with development PSNR 20.844 dB. The older default and rank-reversal probe remain recorded. [Tuning](phase4_final/cho_calibration/cho_tuning.csv) · [Parity fixtures](phase4_final/cho_calibration/octave_parity.json) |
| P1 VERIFIED · Frozen repeated-seed benchmark | The development smoke, the 864-observation crop panel and the three full-size cases completed on the Quadro T1000. The crop summary validated 4,344 method rows, the frozen case memberships, shared observation hashes and finite metrics. The audit has 12 full or same-draw crop rows. This is transfer to 36 scenes disjoint from McMaster, with earlier project exposure to the source cohorts. [Freeze](phase4_final/expanded_freeze.json) · [Raw scores](submission/final/expanded_raw.csv) · [Native-size scores](submission/final/native_size_rows.json) |
| P1 VERIFIED · Paired inference | With photographs as the resampling unit and three draws per condition, SWaD-PnP gained +1.209 dB over matched HQS across the four standard impulse conditions, interval +0.870 to +1.628 dB, winning on 34 of 36. The cohort gains were +1.123 CBSD68, +1.230 Kodak and +1.272 Urban20 dB. The 12-photo masked-motion contrast versus tuned Cho was +0.121 dB, interval −0.572 to +0.951. The salt-and-pepper blur mean favored tuned Cho by 0.074 dB. The both-replacements stress gain versus HQS was +0.89 dB. [Paired contrasts](submission/final/expanded_pairwise.csv) · [Main estimates](submission/final/expanded_inference.json) |
| P1 VERIFIED · Ablation and calibration | The 12-photo panel contributed 672 ablation paths. The observed-target contrast was +0.259 dB. Oracle variance and labels improved SWaD-PnP by 0.276 and 0.231 dB. The clipped-inlier-only path gained 0.052 dB on Gaussian and 0.099 dB on impulse-free shot/read denoising. A separate nine-draw McMaster study measured 90 calibration paths. Changing EM settings or scale bounds shifted mean one-update PSNR by at most 0.022 dB. The raw calibration prediction lost 0.072 dB. [Ablations](submission/final/expanded_inference.json) · [Calibration sensitivity](phase4_final/calibration_sensitivity.csv) |
| P2 VERIFIED · Reproduction and deployment | The single-image CLI produced a PNG on CPU. Public dataset preparation recreated all 24 selected CBSD68 and Urban100 files at the byte level. Urban100 image 020 required its original 512-pixel-wide central crop and all 12 Urban PNGs required default OpenCV encoding. The exact public sources and the pinned model revision appear in the release. [Input script](scripts/prepare_final_inputs.py) · [Runtime](submission/final/ENVIRONMENT.md) |
| P2 VERIFIED · Real qualitative probe | The Cho-author parking-lot archive example ran through both four-call paths. Both outputs show directional ringing. The archive provides an observed image and PSF with no clean reference. The comparison is outside the frozen synthetic metrics. [Panel](phase4_final/real_qualitative/parking_lot.png) · [Metadata](phase4_final/real_qualitative/parking_lot.json) |
| P2 BLOCKED · Venue and author sign-off | The anonymous source builds with IEEEtran and opts into `ieeeconf.cls` when supplied. The new SPS class is behind the Overleaf template-copy sign-in. The current ICIP submission page points to a stale 2023 ICASSP portal. Author approval, metadata, final class verification and external submission remain open. [Readiness](submission/final/SUBMISSION_READINESS.md) |
| P2 PENDING · Scientific extensions | A paired real RAW or scene-radiance experiment requires suitable matched measurements. Shu's saturation-aware method lacks a verified runnable author implementation here. Full-dataset, full-resolution, LPIPS and matched cross-prior diffusion comparisons remain beyond the measured release. No such result is claimed. [Simulated reviews](submission/final/FINAL_PEER_REVIEW.md) |

Commands run from the workspace root using the existing environment and checksum-verified checkpoint:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe scripts/tune_cho.py literature/cho2011/cases literature/cho2011/strength phase4_final/cho_calibration
.venv\Scripts\python.exe scripts/final_protocol.py phase4_final/cho_calibration/cho_selected.json phase4_final/expanded_freeze.json
.venv\Scripts\python.exe scripts/run_final_evaluation.py smoke phase4_final/expanded_freeze.json phase4_final/smoke
.venv\Scripts\python.exe scripts/run_final_evaluation.py crop phase4_final/expanded_freeze.json phase4_final/crop
.venv\Scripts\python.exe scripts/run_final_evaluation.py full phase4_final/expanded_freeze.json phase4_final/full
.venv\Scripts\python.exe scripts/check_calibration_sensitivity.py phase4_final/calibration_sensitivity.csv
.venv\Scripts\python.exe scripts/real_qualitative.py literature/cho2011/source.zip phase4_final/real_qualitative
.venv\Scripts\python.exe scripts/prepare_final_inputs.py phase4_final/expanded_freeze.json --root phase4_final/public_replay
.venv\Scripts\python.exe scripts/summarize_final.py phase4_final/crop phase4_final/expanded_freeze.json submission/final
.venv\Scripts\python.exe scripts/export_final_manuscript.py submission/final phase4_final/full
.venv\Scripts\python.exe scripts/export_submission_diagnostics.py submission/final
```

The first and last crop writes were 31 minutes 11 seconds apart. The native-size panel finished within another minute. Reported continuation allocation was about 170 MiB for crops and at most 843 MiB for a full-image path. The first supplementary exporter used the wrong historical method key and stopped before writing results. It was corrected to `latent_target` and reran against the saved observations. The public Urban100 partial revision covered the first directory only. Fetching the pinned full revision and reconstructing the original encoding recovered all requested inputs.

Added `src/swad_pnp/cho_baseline.py` and `scripts/{tune_cho,final_protocol,final_methods,run_final_evaluation,summarize_final,export_final_manuscript,check_calibration_sensitivity,real_qualitative,restore_final,export_submission_diagnostics,prepare_final_inputs,package_final}.py`. The measured artifacts are under `phase4_final/` and `submission/final/`. Prior original, math and draft evidence stays in its existing directories. The root `README.md` points to the current experiment package.

**P2 VERIFIED · Compiled review documents.** TeX Live built a four-page anonymous paper and a three-page supplement on US Letter. The final logs contain no overfull boxes or undefined references. All rendered pages were visually checked, including the tables, majorizer, figures and reference block. Reproduction starts from the offline-checked dependency lock. The release packaging script checks the expected experiment counts, frozen source hashes, archive CRCs and each included file's SHA-256. [Manuscript](submission/final/swad_pnp.pdf) · [Supplement](submission/final/supplement.pdf) · [Reproduction instructions](submission/final/README.md) · [Archive](submission/final/SWaD-PnP-reproducibility.zip)

Build commands from `submission/final` with TeX Live on `PATH`: `latexmk -pdf -no-shell-escape -interaction=nonstopmode -halt-on-error swad_pnp.tex supplement.tex`. Package from the workspace root with `python scripts/package_final.py`. The next publication action is to place the official SPS class in `submission/final`, rebuild and verify the correct ICIP review portal and authorship information. That formatting handoff requires no repetition of the frozen experiments.

## 15 December 2026 · Focused journal manuscript

The journal draft now centers on competing genuine clipping and endpoint replacement, the likelihood-derived data update, and the restoration experiments. The separate sensor-reference calibration section was removed previously; its unused journal fragments were moved to `ia_pnp/real_calibration/manuscript_archive/` to preserve the research record outside the submission folder. Condensed the introduction, related work, endpoint checks, protocol description and measured-effects text without changing numerical results. Limitations and conclusion are unnumbered so the manuscript has no Section VII. Rebuilt `submission/final/swad_pnp_journal.pdf` with Tectonic: three US Letter pages, no undefined references or overfull boxes; a pre-existing underfull equation line and font substitutions remain. No new experiment was run for this editorial revision.

## 15 December 2026 · Journal falsification and captured-data transfer

| Status | New evidence and decision |
|---|---|
| VERIFIED · paired rendered sRGB | Downloaded the public SIDD-CC noisy/reference sRGB test matrices, fixed positions 0, 15 and 31 in each of 29 benchmark instances, and evaluated all 87 blocks with the frozen RGB DRUNet. SWaD-PnP scored 34.765 dB, the observed-target continuation 34.771 dB (difference −0.005 dB; benchmark-entry bootstrap interval −0.021 to +0.009), HQS 27.887 dB. Only nine blocks from five instances contained upper code 255. Source hashes and per-block metrics are saved in [sRGB results](ia_pnp/real_srgb_validation.json) and [summary](ia_pnp/real_srgb_summary.json). These rendered codes are not labeled physical sensor clips. |
| VERIFIED · simple controls | On the 29 previously selected upper-saturated RAW blocks, endpoint deletion scored 30.719 dB and prior-only 34.262 dB, versus 31.163 dB for SWaD-PnP. On the 87 sRGB blocks, endpoint deletion scored 28.966 dB and prior-only 35.288 dB, versus 34.765 dB for SWaD-PnP. Prior-only shares the HQS pilot, levels, bounds and four denoiser calls but omits the three later data attachments. These post hoc controls reverse the apparent captured-data advantage over HQS. [Control analysis](ia_pnp/PRIOR_ONLY_FALSIFICATION.md) |
| VERIFIED · frozen synthetic prior-only replay | Regenerated the **exact 432 archived primary impulse observations** from the frozen protocol and verified every observation/support SHA-256 against its saved method scores. SWaD-PnP exceeded prior-only on all 432 observations: +4.673 dB salt-and-pepper, +4.615 dB uniform, +1.222 dB masked-motion salt-and-pepper, +1.438 dB masked-motion uniform; pooled photograph-paired mean +2.987 dB, descriptive 95% photograph interval +2.815 to +3.165 dB. The data update clearly matters under its own simulation. [Per-observation scores](ia_pnp/prior_only_frozen_synthetic.json) · [Summary](ia_pnp/prior_only_frozen_synthetic_summary.json) |
| VERIFIED · manuscript revision | Corrected the full-path comparator description: arms share a weighting rule, not identical weights after their iterates diverge. Added the elementary target-risk identity without presenting it as a new theorem. Added the matched prior-only synthetic result, a captured-data comparison table, and explicit real-transfer limits. Rebuilt and visually checked the [four-page journal PDF](submission/final/swad_pnp_journal.pdf): no undefined references or overfull boxes; two underfull lines remain. The prior conference manuscript and frozen artifacts were not rewritten. |
| DECISION · REVISE | The one-paper draft is complete as an evidence-faithful research draft but is **not journal-submission ready**. The method's synthetic gain is real under the specified generator; the captured-data diagnostics favor a simpler prior-only continuation. A representation-correct real capture with genuine clipping and replacement labels, radiometric reference, and close published-method comparison remains the scientific gate. Do not describe the captured runs as positive likelihood or conditional-target validation. |

The sRGB input files remain untracked under `data/SIDD-CC/`. The saved JSONs contain hashes and derived scores but do not redistribute dataset arrays. Reproduction commands and interpretation are in [PRIOR_ONLY_FALSIFICATION.md](ia_pnp/PRIOR_ONLY_FALSIFICATION.md), [REAL_RAW_VALIDATION.md](ia_pnp/REAL_RAW_VALIDATION.md) and [REAL_SRGB_VALIDATION.md](ia_pnp/REAL_SRGB_VALIDATION.md). The source `ia_pnp/journal_checks.py` gained two control modes without changing the frozen benchmark code.

## 16 December 2026 · One-question research reset

Paused journal submission. The [active plan](SWAD_PNP_RESEARCH_RESET.md) asks when unsaturated neighbors under known blur can rule out genuine optical saturation, and whether using that decision reduces ringing. Rhoads' PSF filter is a direct novelty challenge. On the existing 12-photo masked-motion salt-and-pepper attribution subset, the true-label arm gained 0.054 dB over SWaD and SWaD gained 0.090 dB over the observed-target arm. [Matched rows](phase4_final/psf_reset_attribution.csv)

Ran five small one-dimensional feasibility cases. Two-tap blur ruled out a white center with neighbor bounds of 0.15 and 0.20. Removing one neighbor made the bound unbounded. Each finite numerical answer matched the analytic case and its dual. This is a development calculation. Image-level value, originality and robustness to real capture errors remain open. First pending task: test the two-dimensional bound against the fixed spatial bound and Rhoads' optical filter on labeled development patches before changing SWaD. [Code](scripts/probe_psf_endpoint.py) · [Results](phase4_final/psf_endpoint_probe.json)

## Optical consistency study after the research reset

Completed the [2D pilot](phase4_final/psf_patch_study.csv), followed by a two-sided intensity interval study on 544 simulated candidates from 68 CBSD68 backgrounds with thresholds developed on Kodak24. The [new focused draft](submission/final/optical_consistency.md) includes the derivation, measurements, limitations and replay commands. At exact blur, both interval edges detect 173/272 overwrites with 0/272 optical rejections. Local ridge reconstruction reduces surrounding MSE by 0.804% against a directional rule. Across widths 0.80–1.10, adaptive subdivision resolves 113 exclusions, finds 59 competing explanations among nominal exclusions and leaves one unresolved. The refined file supersedes the preliminary 21-exclusion relaxation. The scope is a simulation study. Journal verdict remains REVISE. Real measured PSFs and independent sharp references remain outstanding.

## Optical limits manuscript and captured RAW challenge

The [current optical draft](submission/final/optical_limits.pdf) derives the actionable tolerance interval, a uniform shared-width relaxation error bound and a semigroup limiting case. All 96 nested-interval implementation checks passed. The four-page PDF built without undefined references, missing characters or overfull boxes. Targeted prior art established substantial overlap with PSF rejection, imperfect-operator inequalities and fault detection. Priority for the specialized error bound remains open.

On 247 native white proxies and 247 injected sites from 52 SIDD-CC blocks across six capture instances, widths 0.8–1.1 and tolerance 0.015 produced 59 injected flags and zero native flags. The center-free screen abstained on 66 injected sites and one further case remained unresolved. At width 0.5 and tolerance 0.05 all injected patches were feasible. The directional control flagged 114 injected and seven native sites with capture-held-out thresholds. A retrospective threshold gave 65 and zero. Decision REVISE. Independent optical calibration and naturally labeled faults remain open. [Reproduction and novelty assessment](phase4_final/OPTICAL_CAMERA.md)

## Optical envelope and natural CCD defects

[Camera validation and reproduction](phase4_final/OPTICAL_CCD.md). The 380-support implementation passed 64 exhaustive LP comparisons. Separate dark frames identified 4054 persistent sites on one Andor detector. Measured stellar-width settings yielded 4049 and 3979 envelope flags, compared with 4049 and 3968 for opposite pairs. All four white observations were the same two physical sites. No other full-code sites were available. The previous truncated LP flagged 123 and 33 of 128 sampled hot sites. REVISE pending independent saturated optical controls and calibration. See the seven-page optical_limits draft.

## Second detector and sharp pair condition

[Protocol, results and limitations](phase4_final/OPTICAL_M45.md). [Nine-page research draft](submission/final/optical_limits.pdf). MILAN Stellina Sony IMX178, 12 M45 and four cross-field raw captures. All 22 reference-saturated coordinates were also saturated in both NGC1342 and both M77 exposures after Bayer orientation alignment. These are fixed bright defects without a thermal diagnosis. An initial red/blue-only cutoff missed green saturation. Superseding analyses use phase plateaus 65534 and 65528. The preliminary unrotated cross-field counts are superseded by optical_m45_orientation.json.

On six M45 evaluation frames the optical envelope and opposite pairs flagged 131/132 currently saturated persistent-site readings, 7390/8754 persistent-site readings overall and 0/5894 stellar samples. Astro-SCRAPPY median mode flagged 130, 8743 and 39 respectively. A calibrated axial mean ratio beat calibrated optical precision. All 14648 site rows matched independent count checks. The sharp contrast threshold for pair sufficiency passed 760 LP checks and certifies equality on 8742 persistent-site rows. REVISE. Future evaluation should preselect high-contrast scenes beyond the pair regime. No restoration superiority claim.

## High-contrast validation and prior-art revision

[Results and priority review](phase4_final/OPTICAL_HIGH.md). Six previously unused exposures from NGC7209, NGC7293 and NGC7640 supplied 44939 high-contrast patches outside the sufficient regime, plus 11 high-contrast mapped defect observations. No added decisions over all two-point supports. On 8097 retrospective Andor high-contrast defect readings the full hull added nine detections. The compensated convex transform and basic triangle geometry are prior art. The ten-page optical_limits draft gives the exact worst-case axial log gap and conditional lower endpoint. The gap passed 4560 LP checks and the endpoint passed 512. REVISE. Claim neither generic operator novelty nor broad detection superiority.
