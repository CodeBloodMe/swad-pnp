# Manuscript consistency review

## Current verification

The [current PDF](../submission/final/optical_limits.pdf) has six main pages and 25 pages including appendices and references. SHA-256 of the inspected copy is `a8abf9574ad818b534e62fbcae8425b7d4ffad1dc094d660d2b44bce291a559d`. The [audit](optical_manuscript_check.json) checks 406 numerical table cells across 18 tables, bar lengths for the seven visits, and first-use order for 43 references. Citation order does not verify every bibliographic claim. All pages rendered, the main results and references were visually inspected, and an extracted-text check found no unresolved markers. The cached build has font substitutions and one loose appendix line but no overfull boxes or unresolved references.

The [exact arithmetic check](../scripts/optical_response_exact.py) verifies the 640 programs at unit allowance against the stored F606W samples. The [new camera check](optical_kwon_replay.csv) replays 479,565 peaks at two allowances, with zero unresolved decisions. This covers seven complete visits from an incomplete archive. See [scope, negative results and replication instructions](OPTICAL_SITE_STUDY.md). The [new formal results](../formal/site_checked.json) verify finite counting. Theoretical claims about continuous rates use written proofs.

## Historical records

All manuscript lengths, section numbers and audit counts below refer to prior versions.

Review baseline [a1fc5b2](https://github.com/CodeBloodMe/swad-pnp/commit/a1fc5b2b07b8c531c6c50eb269f1ae9ee94785f6). That paper contained 20 pages including the appendix. The original records are unchanged. The [follow-up study](OPTICAL_REDUNDANCY.md) adds Sections VI and XIII and Table VIII.

## Earlier minimax verification

The [minimax investigation](OPTICAL_MINIMAX.md) adds Proposition 15 and Table XI. Appendix tables are XII and XIII. The 20-page revision has 295 checked table values in 13 tables and 38 citation keys in order. The PDF rendered with no unresolved references or overfull boxes. The abstract, theory, camera comparison and bibliography pages were inspected. New proofs are analytic and the narrow priority claim remains open. Earlier audit counts below refer to prior revisions.

The [formal supplement](../formal/README.md) records the real-valued proof through three faults and its scope. Section VI also gives the matching four-fault lower construction. The new [ACS measurements](OPTICAL_ACS.md) appear in Table IX. Earlier camera counts are unchanged.

## Confirmed numerical error

The original Table IX, now Table VII on page 12, mixed two settings. For the frame-wide family, the 5 by 5 rule at 80% of the aperture-adjusted reference flagged **173** repeated-source proxies. The original value of 199 belongs to the full aperture-adjusted width. The [per-exposure CSV](optical_stability_camera.csv) and [summary](optical_stability_totals.csv) agree. The correction also applies to the [stability report](OPTICAL_STABILITY.md). No labelled hit counts changed.

## Reconciled comparisons

| Apparent conflict | Explanation and revision |
|---|---|
| White-code attribution versus bright peaks | The test is a conditional exclusion bound at a withheld center. The title and opening now cover interior bright values. A flag alone cannot identify a physical fault. An optical pass under a relaxation may be inconclusive. |
| Uncertain finite convolution versus continuous Gaussian spots | The truncated model with a finite halo has a different feasible set. Its LP derivations, texture experiments and smartphone correction study now form Appendix A. The Andor subset comparing the models explicitly identifies the different error treatments. |
| Two uses of deletion | One test permits a missing upper cap. The later rule discards a lower limit while preserving all upper caps. Exactness and error rates use originally valid intervals. Protection alone survives one genuinely bad lower limit, under the stated assumptions. |
| 8,108 versus 8,097 Andor readings | Seven were in the guaranteed pair regime and four lacked a finite axial cap. The remaining 8,097 were the high-contrast subset. |
| Eleven versus nine extra Andor flags | C125 gave 3,968 hits using the 12 symmetric pairs, 3,970 with all 20 two-point supports, and 3,979 with the full envelope. The nine are a subset of the eleven. They do not measure an improvement from lower limits. |
| Two M45 groups of 132 | One group uses 22 reference-selected sites over six frames. The other uses actual plateau readings from 23 sites. They overlap in 131 readings. Noise scales were estimated again per test frame and phase. |
| Different LCO hit counts on the same peaks | The original five-noise-unit analysis in Table VI used 80% of the effective width. Table VII uses inverted shot/read intervals and 80% of the aperture-adjusted width. The patch and frame rows allocate uncertainty differently. |
| 298 abstentions versus 297 lost hits | Of 298 abstained CR peaks, 297 were upper-only detections. One was already unflagged. The fallback restores the 297 and adds 12 repeat-source warnings. |
| 173 fixed-width exclusions versus 113, 59 and one | Only the 173 nominal exclusions underwent the expanded width analysis. The other 99 of 272 overwrites had passed the nominal test. |
| Surrounding reconstruction error versus center MSE | The photographic simulation scored unsaturated neighbors after a ridge solve. The smartphone experiment scored the center after a median replacement. Neither estimates full-image restoration quality. |

## Checks and residual limitations

The [table checker](../scripts/optical_manuscript_check.py) expands the LaTeX inputs and checks 270 numerical body entries in twelve tables against saved rows to printed precision. It checks several denominators and subset identities and records first-citation order for 32 bibliography keys. Run from the project root with Python 3.12 and assertions enabled.

~~~powershell
uv run --frozen python scripts/optical_manuscript_check.py
~~~

See the [machine-readable check](optical_manuscript_check.json). The earlier 16-page version was inspected throughout. The 18-page revision adds Proposition 14 and paired ACS sensitivity. The revised PDF was rendered and the new proof and final pages were inspected. Table VII retains the correction from the earlier review. The TeX log had no unresolved cross-references or overfull boxes. IEEEtran requested fallback font shapes and reported loose paragraph and vertical spacing.

This is an internal consistency review. It does not independently reproduce the raw science exposures, prove bibliographic priority or certify every argument. The real-camera evidence is exploratory and its masks are incomplete. The three-fault precision result requires close, valid upper endpoints even at faulty lower sites. The fixed-width worst case can occur rarely. A larger window does not establish better practical detection.


## Adaptive revision

The 18-page PDF includes Table X for adaptive calibration. Appendix tables are XI and XII. The updated verifier checks 270 values across 12 tables, 33 citation keys in order, profile coverage and repeated-split summaries. The final build had no overfull boxes or unresolved references. The new analytical results have no Lean verification.
