"""Install and verify the frozen CBSD68 and Urban100 evaluation inputs."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path
from urllib.request import urlopen

import cv2
import numpy as np


CBSD = "https://huggingface.co/datasets/deepinv/CBSD68/resolve/6b07c98054171f0d21684369335a286256c789ac/CBSD68.tar.gz"
URBAN = "https://huggingface.co/datasets/Voxel51/Urban100/resolve/10a33ba11fe1e35fd41eaa1a841516c2b301a0d3/data"


def download(url, target):
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=45) as source:
            payload = source.read()
        with target.open("xb") as f:
            f.write(payload)


def install(entry, payload, root):
    path = root / entry["file"]
    if hashlib.sha256(payload).hexdigest() != entry["sha256"]:
        raise ValueError(f"Downloaded or reconstructed dataset bytes do not match the freeze: {path}")
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError(f"Existing file differs from frozen input: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(payload)
    print(path)


def prepare(cfg, root, archive_file, urban_dir):
    download(CBSD, archive_file)
    with tarfile.open(archive_file) as archive:
        for entry in cfg["images"]["CBSD68"]:
            name = Path(entry["file"]).name
            with archive.extractfile(f"CBSD68/0/{name}") as source:
                install(entry, source.read(), root)
    for entry in cfg["images"]["Urban20"]:
        name = Path(entry["file"]).name
        index = int(name.split("_")[1])
        public_png = urban_dir / name
        download(f"{URBAN}/data_{(index-1)//9}/{name}", public_png)
        pixels = cv2.imdecode(np.frombuffer(public_png.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        if pixels is None:
            raise ValueError(f"Could not decode {public_png}")
        if index == 20:
            if pixels.shape[:2] != (480, 640):
                raise ValueError("Expected 640 x 480 for the public Urban100 image 020")
            pixels = pixels[:, 64:576]
        encoded, png = cv2.imencode(".png", pixels)
        if not encoded:
            raise ValueError(f"Could not encode {public_png}")
        install(entry, png.tobytes(), root)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--cbsd-archive", type=Path, default=Path("phase4_final/cbsd_public.tar.gz"))
    p.add_argument("--urban-downloads", type=Path, default=Path("phase4_final/public_urban"))
    args = p.parse_args()
    prepare(json.loads(args.manifest.read_text(encoding="utf-8")), args.root, args.cbsd_archive, args.urban_downloads)
