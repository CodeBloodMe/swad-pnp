"""Check the preregistered source, Kodak bytes and pinned DRUNet weights."""
import hashlib
import json
from pathlib import Path

from huggingface_hub import hf_hub_download


def verify(path, digest):
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != digest:
        raise ValueError(f"SHA-256 mismatch for {path}")


if __name__ == "__main__":
    config = json.loads(Path("submission/freeze.json").read_text(encoding="utf-8-sig"))
    for path, digest in config["source_sha256"].items():
        verify(Path(path), digest)
    for row in Path("submission/kodak_sha256.txt").read_text().splitlines():
        digest, name = row.split()
        verify(Path("data/Kodak24") / name, digest)
    path = Path(hf_hub_download("deepinv/drunet", "drunet_color.pth",
                                revision="7e079a6800958ae777b48e41fc1202a2ee21ecbe"))
    verify(path, config["checkpoint"])
    verify(Path(hf_hub_download("deepinv/drunet", "drunet_color.pth", local_files_only=True)),
           config["checkpoint"])
    print("Frozen source, 24 Kodak files and pinned DRUNet checkpoint verified.")
