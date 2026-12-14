"""Retrieve the measured tables from the pinned LOROS ZIP via HTTP ranges."""
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import zipfile
import zlib


ROOT = Path(__file__).resolve().parent / "data"
RECORD = "17493261"
URL = f"https://zenodo.org/records/{RECORD}/files/dataset.zip"


def fetch(start, length):
    end = start + length - 1
    response = subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
         "--max-time", "60", "--max-filesize", str(length), "--range", f"{start}-{end}",
         URL], capture_output=True, check=True)
    if len(response.stdout) != length:
        raise IOError("Server did not return the requested range")
    return response.stdout


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    metadata = subprocess.run(["curl","--fail","--silent","--show-error","--location",
                               "--max-time","45","--max-filesize","1000000",
                               f"https://zenodo.org/api/records/{RECORD}"],
                              capture_output=True,check=True)
    archive, = [f for f in json.loads(metadata.stdout)["files"] if f["key"]=="dataset.zip"]
    size = archive["size"]
    tail = fetch(size-65536, 65536)
    eocd = tail.rindex(b"PK\x05\x06")
    central_size, central_at = struct.unpack_from("<II", tail, eocd+12)
    central = fetch(central_at, central_size)
    # A virtual ZIP containing just the index. zipfile corrects header_offset
    # for the omitted prefix, which is restored when reading the source archive.
    index = zipfile.ZipFile(io.BytesIO(central + tail[eocd:]))
    records = []
    for info in index.infolist():
        name = info.filename
        filename = Path(name).name
        if "__MACOSX" in name or filename.startswith("._"):
            continue
        if not (filename.endswith("_derived_properties.csv") or
                filename == "measured_sensor_properties.csv" or
                filename.endswith(("3_550_ptc.csv", "3_550_dtc.csv"))):
            continue
        pos = central_at + info.header_offset
        block = fetch(pos, 30 + len(name.encode()) + 512 + info.compress_size)
        if block[:4] != b"PK\x03\x04":
            raise ValueError(name)
        nlen, extra = struct.unpack_from("<HH", block, 26)
        start = 30 + nlen + extra
        packed = block[start:start+info.compress_size]
        raw = zlib.decompress(packed, -15) if info.compress_type == 8 else packed
        assert len(raw) == info.file_size and zlib.crc32(raw) == info.CRC
        # Portable local names: the source uses an asterisk in some experiment labels.
        local = filename.replace("*", "star")
        if any(r["local"] == local for r in records):
            raise ValueError(f"duplicate local name: {local}")
        (ROOT/local).write_bytes(raw)
        records.append(dict(member=name, local=local, bytes=len(raw),
                            sha256=hashlib.sha256(raw).hexdigest(), crc32=f"{info.CRC:08x}"))
        print(local, flush=True)
    assert sum(r["local"].endswith("_derived_properties.csv") for r in records) == 4
    (ROOT/"manifest.json").write_text(json.dumps(dict(url=URL, archive_bytes=size,
        archive_publisher_checksum=archive["checksum"],
        doi=f"10.5281/zenodo.{RECORD}", members=records), indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
