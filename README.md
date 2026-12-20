# SWaD-PnP

Current investigation on this branch — [optical feasibility draft](submission/final/optical_limits.pdf) and [Andor hot-pixel measurements](phase4_final/OPTICAL_CCD.md) and [smartphone evidence](phase4_final/OPTICAL_CAMERA.md). Earlier restoration results follow.

Plug-and-play image restoration with a censored likelihood that models clipping and replacement at the same recorded endpoints.

The fixed evaluation has 864 corrupted observations and 4,344 method scores. On four standard replacement conditions, SWaD-PnP gained 1.21 dB over matched HQS. The paired difference against tuned Cho on the masked blur panel was +0.12 dB, with a 95% interval of -0.57 to +0.95 dB.

- [Review manuscript](submission/final/swad_pnp.pdf)
- [Supplement](submission/final/supplement.pdf)
- [Reproduction instructions](submission/final/README.md)
- [Reproducibility ZIP](submission/final/SWaD-PnP-reproducibility.zip)
- [Raw results](submission/final/expanded_raw.csv)
- [Research progress](RESEARCH_PROGRESS.md)
- [Submission readiness](submission/final/SUBMISSION_READINESS.md)

This private repository holds an anonymous-review package. Obtain the datasets and frozen denoiser checkpoint from the sources listed in the reproduction instructions.


