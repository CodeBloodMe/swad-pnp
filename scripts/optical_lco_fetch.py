"""Select one held-out sequence per LCO site and telescope class by name."""
from pathlib import Path
from zipfile import ZipFile
import struct,subprocess,zlib,hashlib,sys
from astropy.io import fits

dest=Path('data/lco')
url='https://zenodo.org/records/5034763/files/LCO_CR_dataset.zip'
size=43303405659
tail=dest/'tail.bin'
def get(a,b,path):
    subprocess.run(['curl.exe','-fsSL','--retry','3','--max-time','360',
        '--max-filesize',str(b-a+1),'-r',f'{a}-{b}',url,'-o',str(path)],check=True)
    assert path.stat().st_size==b-a+1

def choose():
    dest.mkdir(exist_ok=True,parents=True)
    if not tail.exists():get(size-4194304,size-1,tail)
    with ZipFile(tail) as f:
        names={}
        for i in sorted(f.infolist(),key=lambda i:i.filename):
            if '/test_set/masked_fits/' not in i.filename or not i.filename.endswith('_11frms_masks.fits'):continue
            key=Path(i.filename).name[:6]
            if key[3:] in ['0m4','2m0']:names.setdefault(key,i)
        return names

def download(i):
    # zipfile reports a position relative to the start of the suffix.
    start=size-tail.stat().st_size+i.header_offset
    path=dest/Path(i.filename).name
    if not path.exists():
        tmp=path.with_suffix('.part')
        get(start,start+i.compress_size+1023,tmp)
        raw=tmp.read_bytes()
        assert raw[:4]==b'PK\x03\x04'
        n,e=struct.unpack_from('<HH',raw,26)
        assert raw[30:30+n].decode()==i.filename
        block=raw[30+n+e:30+n+e+i.compress_size]
        assert i.compress_type in (0,8)
        buf=zlib.decompress(block,-15) if i.compress_type else block
        assert len(buf)==i.file_size and zlib.crc32(buf)==i.CRC
        path.write_bytes(buf)
        tmp.unlink()
    assert zlib.crc32(path.read_bytes())==i.CRC
    print(path.name,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    with fits.open(path) as f:
        print([h.name for h in f],flush=True)
        print({k:f[1].header.get(k) for k in 'BUNIT SATURATE MAXLIN GAIN RDNOISE L1FWHM PIXSCALE OBJECT FILTER EXPTIME'.split()},flush=True)
if __name__=='__main__':
    for k,i in choose().items():
        print(k,i.filename,i.compress_size,flush=True)
        if k in sys.argv or 'all' in sys.argv:download(i)
