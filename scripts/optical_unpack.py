"""Read only the uncompressed primary FITS images of Zenodo 3245296."""
import tarfile, hashlib, json
from pathlib import Path
import numpy as np
P=Path('data/ccd')
def unpack(path):
    with tarfile.open(path,'r|bz2') as tf:
        for m in tf:
            if not m.name.endswith('.fit') or m.size < 50000: continue
            name=Path(m.name).stem
            if not name.startswith(('Bias-','Dark-','kelt-')): continue
            f=tf.extractfile(m)
            h={}
            while True:
                s=f.read(2880).decode('ascii')
                cards=[s[i:i+80] for i in range(0,2880,80)]
                for c in cards:
                    if c[:8].strip()=='END':break
                    if c[8]=='=': h[c[:8].strip()]=c[10:].split('/')[0].strip().strip("'").strip()
                else:continue
                break
            print(name,*[h.get(k) for k in ('IMAGETYP','EXPTIME','CCD-TEMP','FILTER','GAIN','NAXIS1','NAXIS2')],flush=True)
            assert h['BITPIX']=='16' and float(h.get('BSCALE',1))==1 and float(h['BZERO'])==32768
            a=np.frombuffer(f.read(int(h['NAXIS1'])*int(h['NAXIS2'])*2),'>i2').reshape(int(h['NAXIS2']),-1)
            np.save(P/(name+'.npy'),a.astype(np.uint16)^32768)
            (P/(name+'.json')).write_text(json.dumps(h))
if __name__=='__main__':
    path=P/'example-thermo-electric.tar.bz2'
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream,'md5').hexdigest()=='e9949436489f27948030153aad2be70f'
    unpack(path)
