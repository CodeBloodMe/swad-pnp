"""Download selected MILAN M45 raw frames by byte range, verify member CRC."""
from pathlib import Path
import zipfile,zlib,subprocess,struct
from concurrent.futures import ThreadPoolExecutor
P=Path('data/second')
URL='https://zenodo.org/records/7399412/files/M45-20221113.zip'
SIZE=1255994109
IDS=[1,13,26,39,52,65,78,91,104,117,130,147]
def fetch(a,b):
    r=subprocess.check_output(['curl','-fsSL','--retry','3','--max-time','100','-r',f'{a}-{b}',URL])
    assert len(r)==b-a+1
    return r
def get(i):
    c=items[i]
    path=P/Path(c.filename).name
    if path.exists() and zlib.crc32(path.read_bytes())==c.CRC:return
    start=c.header_offset+SIZE-65536
    buf=fetch(start,start+56+c.compress_size)
    assert buf[:4]==b'PK\x03\x04' and sum(struct.unpack_from('<HH',buf,26))==27
    raw=zlib.decompress(buf[57:],-15)
    assert zlib.crc32(raw)==c.CRC
    path.write_bytes(raw)
    print(path,flush=True)
if __name__=='__main__':
    P.mkdir(parents=True,exist_ok=True)
    (P/'tail').write_bytes(fetch(SIZE-65536,SIZE-1))
    items=zipfile.ZipFile(P/'tail').infolist()
    with ThreadPoolExecutor(3) as pool:list(pool.map(get,IDS))
