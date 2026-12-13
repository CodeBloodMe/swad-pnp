"""Package and verify the completed SWaD-PnP reproduction bundle."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


FINAL = Path("submission/final")
FREEZE = Path("phase4_final/expanded_freeze.json")
ORIGINAL = Path("phase1_evidence/original_swad.zip")
MANIFEST = "RELEASE_SHA256.json"
REQUIRED = (
    "README.md", "RESEARCH_PLAN.md", "RESEARCH_PROGRESS.md", "AUDIT_REPORT.md",
    "MATHEMATICAL_VERIFICATION.md", "NOVELTY_MATRIX.md", "LITERATURE_REVIEW.md", "uv.lock", "pyproject.toml", ".python-version",
    "phase1_evidence/manifest.csv", "phase1_evidence/verified_references.bib", "phase1_evidence/MATHEMATICS.md",
    "phase2_evidence/censored_math_verification.json", "phase2_evidence/mcmaster_manifest.csv",
    "phase3_activation/provenance.json", "phase3_activation/blur_schedule_freeze.json",
    "phase3_activation/schedule_development_protocol.json", "phase3_activation/schedule_protocol_sha256.txt",
    "phase3_activation/endpoint_ranking_identity.json", "phase3_activation/cho_example_scores.json",
    "phase3_activation/cho_development.csv", "phase3_activation/cho_strength_probe.csv",
    "phase3_activation/schedule_sensitivity_summary.csv", "phase3_activation/solver_fairness_summary.csv",
    "phase3_activation/continuation_fairness_summary.csv", "phase3_activation/continuation_fairness_development.csv",
    "phase3_activation/endpoint_kodak/restoration.csv", "phase3_activation/endpoint_kodak/classification.csv",
    "phase3_activation/endpoint_kodak/summary.csv", "phase3_activation/endpoint_kodak/calibration.json",
    "phase4_final/calibration_sensitivity.csv", "phase4_final/real_qualitative/parking_lot.json",
    "submission/freeze.json", "submission/kodak_raw.csv", "submission/summary.csv",
)
FINAL_FILES = (
    "README.md", "ENVIRONMENT.md", "FINAL_PEER_REVIEW.md", "SUBMISSION_READINESS.md", "swad_pnp.tex",
    "swad_pnp.pdf", "supplement.tex", "supplement.pdf", "references.bib", "IEEEtran.cls", "IEEEtran.bst",
    "benchmark_rows.tex", "external_rows.tex", "results_abstract.tex", "results_body.tex", "ablation_rows.tex",
    "calibration_rows.tex", "expanded_raw.csv", "expanded_metrics.csv", "expanded_pairwise.csv",
    "expanded_inference.json", "native_size_rows.json", "effects.pdf", "failure_example.png",
    "endpoint_curves.png", "clipping_and_solver.pdf",
)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect():
    files = {*map(Path, REQUIRED), *(FINAL / name for name in FINAL_FILES), FREEZE}
    files.update(FINAL.glob("ieeeconf.cls"))
    files.update(Path("src").rglob("*.py"))
    files.update(Path("tests").glob("*.py"))
    files.update(Path("scripts").glob("*.py"))
    files.update(Path("scripts").glob("*.m"))
    files.update(Path("phase3_activation").glob("*.md"))
    files.update(Path("phase4_final/cho_calibration").glob("*.*"))
    for variant, expected in (("crop", 864), ("full", 3), ("smoke", 2)):
        directory = Path("phase4_final") / variant
        cases = sorted(directory.glob("*.json"))
        if len(cases) != expected:
            raise ValueError(f"Expected {expected} {variant} cases, found {len(cases)}")
        files.update((*cases, directory / "freeze_id.txt"))
    sources = json.loads(FREEZE.read_text(encoding="utf-8"))["source_sha256"]
    for name, expected in sources.items():
        path = Path(name.replace("\\", "/"))
        if file_hash(path) != expected:
            raise ValueError(f"Frozen file changed: {path}")
        files.add(path)
    return sorted(files)


def package():
    output = FINAL / "SWaD-PnP-reproducibility.zip"
    staged = output.with_suffix(".tmp")
    files = collect()
    entries = {path.as_posix(): file_hash(path) for path in files}
    with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            archive.write(path, path.as_posix())
        with ZipFile(ORIGINAL) as original:
            for name in original.namelist():
                if name.startswith(("src/swad_pnp/", "scripts/", "tests/")) and name.endswith(".py"):
                    data = original.read(name)
                    target = f"original_snapshot/{name}"
                    archive.writestr(target, data)
                    entries[target] = hashlib.sha256(data).hexdigest()
        archive.writestr(MANIFEST, json.dumps(entries, indent=2) + "\n")
    with ZipFile(staged) as archive:
        if archive.testzip() is not None or len(archive.infolist()) != len(entries) + 1:
            raise ValueError("Archive member or CRC verification failed")
        for name, expected in entries.items():
            with archive.open(name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Archive content mismatch: {name}")
    staged.replace(output)
    print(f"Verified {len(entries)} files. ZIP SHA-256 {file_hash(output)}")


if __name__ == "__main__":
    package()
