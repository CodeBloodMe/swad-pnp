"""Locate and retrieve selected calibration members of the published LOROS ZIP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import zipfile
import zlib

from fetch_loros import fetch
from bounds import ROOT


ARCHIVE = ROOT / "reference_budget" / "archive"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regex", help="Match the archive member path")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    ARCHIVE.mkdir(parents=True,exist_ok=True)
    size = json.loads((ROOT/"data"/"manifest.json").read_text())["archive_bytes"]
    idx_path = ARCHIVE/"zip_index.bin"
    if not idx_path.exists():
        tail = fetch(size-65536,65536)
        offset = tail.rindex(b"PK\x05\x06")
        length, origin = struct.unpack_from("<II",tail,offset+12)
        idx_path.write_bytes(fetch(origin,length)+tail[offset:])
    index = zipfile.ZipFile(io.BytesIO(idx_path.read_bytes()))
    members = [m for m in index.infolist() if not m.is_dir() and
               "__MACOSX" not in m.filename and re.search(args.regex,m.filename,re.I)]
    records = []
    if args.download:
        assert members and sum(m.compress_size for m in members)<40_000_000
    for m in members:
        name = m.filename
        print(m.file_size, name,flush=True)
        if not args.download:
            continue
        pos = size-len(idx_path.read_bytes())+m.header_offset
        data = fetch(pos, 30+len(name.encode())+512+m.compress_size)
        assert data[:4] == b"PK\x03\x04"
        nlen, extra = struct.unpack_from("<HH",data,26)
        start = 30+nlen+extra
        packed = data[start:start+m.compress_size]
        raw = zlib.decompress(packed,-15) if m.compress_type==8 else packed
        assert len(raw)==m.file_size and zlib.crc32(raw)==m.CRC
        # The full archive path determines the local path.
        dest = ARCHIVE.joinpath(*(p.replace("*","star") for p in Path(name).parts))
        assert ARCHIVE.resolve() in dest.resolve().parents
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(raw)
        records.append(dict(member=name,local=dest.relative_to(ARCHIVE).as_posix(),
                            sha256=hashlib.sha256(raw).hexdigest()))
    if records:
        manifest=ARCHIVE/"source_manifest.json"
        existing=json.loads(manifest.read_text()) if manifest.exists() else []
        merged={r["member"]:r for r in [*existing,*records]}
        manifest.write_text(json.dumps(list(merged.values()),indent=2)+"\n")


if __name__ == "__main__":
    main()
