"""Definitions and prospective freeze for the expanded evaluation."""
import argparse
import hashlib
import json
from pathlib import Path

DATASETS = {
    "Kodak": "data/Kodak24",
    "CBSD68": "data/CBSD68/CBSD68/0",
    "Urban20": "data/Urban100_20",
}
SEEDS = (136231, 247433, 391517)
PRIMARY = ("salt", "uniform", "motion_salt", "motion_uniform")
COMMON = ("hqs", "road", "irls", "swad")
ABLATIONS = ("weighted", "no_latent", "no_replacement", "median", "oracle_variance",
             "oracle_rates", "oracle_labels", "updated_rates")
STRESS = ("motion_dual", True, 8, 12, .10, "dual", .10)


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def make_freeze(tuning, out):
    files = {}
    for key, directory in DATASETS.items():
        paths = sorted(Path(directory).glob("*.png"))
        if len(paths) != {"Kodak": 24, "CBSD68": 68, "Urban20": 20}[key]:
            raise ValueError(f"Expected the complete local collection {key}")
        files[key] = [{"file": paths[round(i * (len(paths) - 1) / 11)].as_posix(),
                       "sha256": sha(paths[round(i * (len(paths) - 1) / 11)])} for i in range(12)]
    paths = ("scripts/final_protocol.py", "scripts/run_final_evaluation.py", "scripts/final_methods.py",
             "scripts/summarize_final.py", "scripts/tune_cho.py",
             "scripts/run_censored_benchmark.py", "scripts/run_activation_benchmark.py",
             "src/swad_pnp/cho_baseline.py", "src/swad_pnp/simulation.py", "src/swad_pnp/corruption_truth.py",
             "src/swad_pnp/censored.py", "src/swad_pnp/censored_numerics.py", "src/swad_pnp/degradations.py",
             "src/swad_pnp/estimator.py", "src/swad_pnp/metrics.py", "src/swad_pnp/drunet.py",
             "phase3_activation/blur_schedule_freeze.json", tuning)
    old = json.loads(Path("submission/freeze.json").read_text(encoding="utf-8-sig"))
    cfg = dict(images=files, crop=128, seeds=SEEDS, primary_conditions=PRIMARY,
               primary_contrast="SWaD-PnP minus matched HQS, equal conditions within photo and equal cohorts",
               secondary_external="SWaD-PnP minus tuned periodic-mask Cho, masked salt and uniform motion",
               prior_calls=4, bounds=[0, 1], pcg_cap=3, pcg_rtol=1e-7,
               stress=STRESS, methods=COMMON, diagnostics=ABLATIONS,
               external_panel="first four fixed images per cohort, all seeds, three standard motion tasks",
               diagnostic_panel="first four fixed images in each cohort, first seed, seven standard tasks",
               full_size_panel="first fixed image in each cohort, first seed and salt denoising, full and same-observation crop",
               cho=json.loads(tuning.read_text(encoding="utf-8")),
               checkpoint_sha256=old["checkpoint"], source_sha256={str(p): sha(p) for p in paths})
    with out.open("x", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tuning", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    make_freeze(a.tuning, a.output)
