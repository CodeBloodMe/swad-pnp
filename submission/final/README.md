# SWaD-PnP submission and reproduction

The active research draft is [optical_limits.pdf](optical_limits.pdf) ([source](optical_limits.tex)). See the [high-contrast results and novelty review](../../phase4_final/OPTICAL_HIGH.md). The earlier journal draft is [swad_pnp_journal.pdf](swad_pnp_journal.pdf) ([LaTeX source](swad_pnp_journal.tex)). It incorporates the [matched prior-only falsification check](../../ia_pnp/PRIOR_ONLY_FALSIFICATION.md) and paired RAW/sRGB diagnostics. Its current scientific verdict is **revise before journal submission**: the update wins on the frozen synthetic primary panel but loses to prior-only on the captured-data diagnostics. The conference manuscript and package described below are preserved as the frozen earlier release.

The manuscript evaluates a censored imaging likelihood with competing replacement events. The method and tests operate on synthetic corruption of RGB imagery with a known blur or identity operator. The supplied real parking-lot example is a qualitative illustration with no clean reference.

## Included evidence

- The frozen protocol fixes the image identities, three corruption seeds, source hashes, checkpoint, two primary-effect definitions and baseline calibration. [Expanded freeze](../../phase4_final/expanded_freeze.json)
- The expanded benchmark uses 12 fixed photographs each from Kodak24, CBSD68 and the available 20-image Urban100 collection. McMaster photographs are used for development. The expanded scenes are disjoint from development, while several were used in earlier project studies. The frozen dataset hashes identify the exact local images. [Environment and checkpoint](ENVIRONMENT.md)
- The primary result compares SWaD-PnP with matched HQS across four standard impulse conditions. The compatible tuned Cho solver and the explicitly named Cho-PnP adaptation are evaluated on the fixed 12-photo blur panel. The original Cho demonstration and parameter sensitivity are documented separately. [Baseline verification](../../phase3_activation/CHO_BASELINE.md)
- Direct clipping and replacement evidence includes endpoint-only calibration, identical rank under shared predictors, and an intervention on the reconstruction target. [Direct experiment](../../phase3_activation/ENDPOINT_VALIDATION.md)
- The raw expanded table contains PSNR, SSIM, elapsed time, measured peak allocated GPU bytes, observation hashes and clipping fractions. The statistics resample photographs within cohorts and keep repeated draws together. The per-condition intervals and oracle comparisons are descriptive.

## Reproduction on Windows

Use the project environment and the exact dataset PNGs listed in the frozen manifest. The preparation script downloads the clean CBSD68 and Urban100 files from pinned sources and checks each byte hash. The Urban input uses the prior PNG encoding and the checked central 512-pixel width of image 020. Default encoding under OpenCV 5.1.0 reproduced all twelve Urban files byte for byte. The Kodak downloader supplies the Kodak cohort. Place `McMaster_official.zip` from the author dataset page under `data/` for the development smoke test. Obtain the pinned checkpoint from the DeepInv DRUNet model repository before setting offline mode. Full datasets, checkpoint and the Octave installer are obtained from their sources. [CBSD68 revision](https://huggingface.co/datasets/deepinv/CBSD68/tree/6b07c98054171f0d21684369335a286256c789ac) · [Urban100 revision](https://huggingface.co/datasets/Voxel51/Urban100/tree/10a33ba11fe1e35fd41eaa1a841516c2b301a0d3) · [McMaster development source](https://www4.comp.polyu.edu.hk/~cslzhang/CDM_Dataset.htm)

```powershell
uv sync --locked --no-install-project
$env:PYTHONPATH=(Resolve-Path src).Path
.venv\Scripts\python.exe scripts/fetch_kodak.py
.venv\Scripts\python.exe scripts/prepare_final_inputs.py phase4_final/expanded_freeze.json
$env:HF_HUB_CACHE=Join-Path (Get-Location) 'checkpoints/swad_hub'
$env:HF_HUB_OFFLINE='0'
@'
import hashlib
from pathlib import Path
from huggingface_hub import hf_hub_download

revision = "7e079a6800958ae777b48e41fc1202a2ee21ecbe"
expected = "479abe3c5327dfd10ff54a80ec7d4098ca80752a5c9492cdff31cee430bec4b4"
model = Path(hf_hub_download("deepinv/drunet", "drunet_color.pth", revision=revision))
with model.open("rb") as f:
    if hashlib.file_digest(f, "sha256").hexdigest() != expected:
        raise ValueError("Unexpected DRUNet weights")
# The frozen runner looks up the default branch while offline.
refs = model.parents[2] / "refs"
refs.mkdir(exist_ok=True)
(refs / "main").write_text(revision, encoding="ascii")
'@ | .venv\Scripts\python.exe -
$env:HF_HUB_OFFLINE='1'
.venv\Scripts\python.exe tests/test_corruption_truth.py
.venv\Scripts\python.exe tests/verify_censored_math.py math_replay.json
.venv\Scripts\python.exe scripts/run_final_evaluation.py smoke phase4_final/expanded_freeze.json smoke_replay
.venv\Scripts\python.exe scripts/run_final_evaluation.py crop phase4_final/expanded_freeze.json crop_replay
.venv\Scripts\python.exe scripts/run_final_evaluation.py full phase4_final/expanded_freeze.json full_replay
.venv\Scripts\python.exe scripts/summarize_final.py crop_replay phase4_final/expanded_freeze.json replay_summary
.venv\Scripts\python.exe scripts/export_final_manuscript.py replay_summary full_replay
.venv\Scripts\python.exe scripts/export_submission_diagnostics.py replay_summary
```

Each completed draw is written as a separate JSON file and identified by its hash. Running the same command again skips completed draws within an output directory locked to the same protocol. Timings are descriptive and can vary with host load. The expanded freeze contains Windows paths and the commands above assume Windows.

For a single image, the executable accepts optional files for a known PSF and white-observed mask:

```powershell
.venv\Scripts\python.exe scripts/restore_final.py noisy.png restored.png
.venv\Scripts\python.exe scripts/restore_final.py blurry.png restored_blur.png --psf kernel.png --mask observed.png
```

Build the manuscript and supplement from this directory with TeX Live. The draft recognizes the official SPS `ieeeconf.cls` file when present. See the readiness memo for the state of the venue template and portal.

```powershell
latexmk -pdf swad_pnp.tex
latexmk -pdf supplement.tex
```

The prior compiled Kodak paper and its artifacts remain archived in the project. The result tables in the current PDF come from the expanded frozen benchmark. The ZIP includes an `original_snapshot/` copy of the preserved SWaD-PnP source and test files.

To regenerate the analysis from the case JSONs in the ZIP, pass `phase4_final/crop` and `phase4_final/full` to the same summary and export commands. Replaying the inference is optional for table verification.
