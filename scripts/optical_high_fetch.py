"""Fetch untouched MILAN pointings. Store only local frames and public provenance."""
from optical_m45_fetch import P,fetch
import optical_m45_fetch as source
from pathlib import Path
import io,zipfile,zlib,struct,json
import numpy as np
out=[]
for name,size in [('NGC7209-20221109',545612508),('NGC7293-20221113',969287590),('NGC7640-20221113',3153486445)]:
    source.URL='https://zenodo.org/records/7399412/files/'+name+'.zip'
    entries=zipfile.ZipFile(io.BytesIO(fetch(size-65536,size-1))).infolist()
    fits=[e for e in entries if e.filename.endswith('.fits')]
    for e in [fits[0],fits[len(fits)//2]]:
        start=e.header_offset+size-65536
        file=P/(name+'_'+Path(e.filename).name)
        if not file.exists():
            buf=fetch(start,start+e.compress_size+255)
            raw=zlib.decompress(buf[30+sum(struct.unpack_from('<HH',buf,26)):],-15)
            assert zlib.crc32(raw)==e.CRC
            file.write_bytes(raw)
        raw=file.read_bytes()
        assert zlib.crc32(raw)==e.CRC
        h=raw[:2880].decode('ascii')
        meta={h[i:i+8].strip():h[i+10:i+32].split('/')[0].strip().strip("'").strip() for i in range(0,2880,80)}
        info={k:meta[k] for k in ['INSTRUME','EXPOSURE','DATE-OBS','GAIN','TEMP','NAXIS1','NAXIS2','BAYERPAT','BITPIX','BZERO']}
        info.update(file=file.name,crc32=e.CRC)
        print(info,flush=True)
        out.append(info)
        Path('phase4_final/optical_high_sources.json').write_text(json.dumps(out,indent=2))
