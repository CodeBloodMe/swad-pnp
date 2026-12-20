"""Astro-SCRAPPY PSF mode with FWHM from the same reference fit."""
from optical_m45 import *
rows=list(csv.DictReader((OUT/'optical_m45_sites.csv').open()))
m=json.loads((OUT/'optical_m45.json').read_text())
out=[]
for f in m['frames']:
    a=read(f['frame'])
    for k in range(4):
        g=[r for r in rows if int(r['frame'])==f['frame'] and int(r['phase'])==k]
        b=a[k//2::2,k%2::2].astype('f')
        cr,_=astroscrappy.detect_cosmics(b,gain=1.,readnoise=f['noise'][k],satlevel=float(LEVELS[k]),
                 fsmode='convolve',psfmodel='gauss',psffwhm=2.354820045*m['sigma'],niter=4)
        for r in g:
            y,x=int(r['y']),int(r['x'])
            out.append({**{t:r[t] for t in ['frame','y','x','star','min_ref','raw']},'psf_cr':int(cr[y//2,x//2])})
assert len(out)==len(rows)
save('optical_m45_cr',out)
print([sum(r['psf_cr'] for r in out if fn(r)) for fn in [lambda r:int(r['star'])<0,lambda r:white_row(r,'min_ref'),lambda r:int(r['star'])>=0]])
