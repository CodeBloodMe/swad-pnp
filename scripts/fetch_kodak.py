"""Fetch the 24 public Kodak reference PNGs and record their byte hashes."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path("data/Kodak24")
SOURCE = "https://r0k.us/graphics/kodak/kodak/"


def fetch(number):
    name = f"kodim{number:02d}.png"
    path = ROOT / name
    if not path.is_file():
        with urlopen(SOURCE + name, timeout=30) as response:
            data = response.read()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"{name} is not a PNG")
        path.write_bytes(data)
    return f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}"


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as executor:
        hashes = list(executor.map(fetch, range(1, 25)))
    (ROOT / "SHA256SUMS").write_text("\n".join(hashes) + "\n", encoding="ascii")
