# SWaD-PnP submission readiness

**Target selected for this package:** IEEE ICIP 2027, regular paper track. The call specifies double-anonymous review, up to five technical pages with an optional references-only sixth page, and a 31 March 2027 deadline at 23:59 Anywhere on Earth. [Call for papers](https://2027.ieeeicip.org/call-for-papers/) · [Important dates](https://2027.ieeeicip.org/important-dates/)

## Author review and portal

- The society's published guidance identifies the official `ieeeconf.cls` double-anonymous template for sole-sponsored conferences beginning in 2027. The native ICIP site currently links to a stale submission page for ICASSP 2023. Its portal and date refer to that older event. Confirm the current ICIP paper kit and portal before uploading. [ICIP paper instructions](https://2027.ieeeicip.org/paper-submission-instructions/) · [SPS Organizer Guidelines, section 4.5](https://signalprocessingsociety.org/sites/default/files/uploads/conferences_events/docs/SPS_Conference_Organizer_Guidelines.pdf#page=41) · [Official SPS template](https://www.overleaf.com/latex/templates/ieee-signal-processing-society-conference-and-workshop-template/xdqvgfmfghwj)
- The packaged anonymous PDF uses the installed IEEEtran review layout. The official SPS gallery's template-copy action requires an Overleaf sign-in and the class could not be obtained from a public download. Place the official v1.1 `ieeeconf.cls` from the gallery project beside `swad_pnp.tex`, rebuild, and check the resulting anonymous layout against the current venue instructions before uploading.
- Confirm the author order, affiliations, corresponding author, conflicts and disclosure during submission. The paper itself is anonymous. The supplied disclosure identifies the tool and the text, implementation, figure generation and analysis it assisted. [IEEE AI guidance](https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/)
- Keep the supplement and reproduction ZIP available for internal review. Follow the venue's eventual rules on anonymous supplementary uploads. The package has never been uploaded.

## Scientific scope

- The data-step result is a fixed-parameter majorization identity. The end-to-end PnP iteration has empirical validation under the stated corruption model.
- The benchmark uses processed RGB, known operators and four-call controlled pipelines. Its photograph-level intervals describe these cohort selections. The fixed Cho comparison is the periodic-mask adaptation, with a separate matched-prior path. Shu's WACV 2024 method and the diffusion-prior IRLS method are discussed as prior work. The main study does not use either as a baseline.
- The native-size audit evaluates context on one salt-and-pepper draw per cohort. The real example provided by Cho et al. has no clean reference and shows ringing. A paired RAW experiment remains open. No significance claims are made from the exploratory sensitivity panel or further per-condition comparisons.
- The formulation and its conditional-target test are the novelty claim. The scoped search and attribution appear in the research record. [Novelty matrix](../../NOVELTY_MATRIX.md) · [Simulated peer review](FINAL_PEER_REVIEW.md)

## Evidence for author sign-off

- The four-page anonymous review manuscript and three-page supplement have been compiled on US Letter and inspected page by page. References and figure/table links resolve. [Manuscript PDF](swad_pnp.pdf) · [Supplement PDF](supplement.pdf) · [Verified reproduction ZIP](SWaD-PnP-reproducibility.zip)
- The frozen archive has 864 crop observations, 4,344 method scores and 12 native-size or matched-crop scores. The input preparation recovered the exact twelve selected CBSD68 files and all twelve selected Urban files from public, versioned sources. [Raw crop scores](expanded_raw.csv) · [Native-size scores](native_size_rows.json) · [Input preparation](../../scripts/prepare_final_inputs.py)
- The photograph-paired improvement over matched HQS across the four impulse conditions is +1.21 dB, with a 95% bootstrap interval of +0.87 to +1.63 dB. The measured contrast versus tuned Cho on masked blur is +0.12 dB, with a 95% interval of −0.57 to +0.95 dB. The latter evidence leaves the ordering uncertain. [Frozen estimates](expanded_inference.json)
