"""External LCO test. See phase4_final/LCO_PROTOCOL.md before running."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='2'
import csv,hashlib,sys,zlib
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter
import astroscrappy
from astropy.io import fits
from optical_lower import D,bounds
from optical_lco_fetch import choose,dest

out=Path('phase4_final')
def save(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def calc(z,k,s,read,cap):
    raw=z[:,0]
    v=np.minimum(z,cap)
    err=k*np.sqrt(np.abs(v)+read**2)
    lo=np.maximum(v-err,0)
    hi=np.where(z>=cap,np.inf,np.maximum(v+err,1.))
    parts=[bounds(lo[i:i+1024,1:],hi[i:i+1024,1:],s) for i in range(0,len(z),1024)]
    vals={m:np.concatenate([p[m] for p in parts]) for m in ('pair','base','lower','robust')}
    vals['fallback']=np.where(np.isnan(vals['robust']),vals['base'],vals['robust'])
    return lo[:,0],vals

def sequence(name,info):
    path=dest/Path(info.filename).name
    buf=path.read_bytes()
    assert zlib.crc32(buf)==info.CRC
    sha=hashlib.sha256(buf).hexdigest()
    del buf
    results=[]
    cases=[]
    with fits.open(path) as f:
        assert [h.name for h in f[1:4]]==['SCI']*3 and len(f)==12
        images=[np.ascontiguousarray(h.data,dtype=np.float32) for h in f[1:4]]
        sky=[float(np.nanmedian(a)) for a in images]
        threshold=[b+5*np.sqrt(abs(b)+float(h.header['RDNOISE'])**2) for b,h in zip(sky,f[1:4])]
        for i,a in enumerate(images):
            h=f[i+1].header
            assert h['ORIGNAME']==f[i+6].header['ORIGNAME']==f[i+9].header['ORIGNAME']
            cap=min(h['MAXLIN'],h['SATURATE'])
            read=h['RDNOISE']
            width=h['L1FWHM']/h['PIXSCALE']/2.35482
            assert 0.3<width<15
            cand=(a>threshold[i])&(a==maximum_filter(a,3))&minimum_filter(np.isfinite(a),5,mode='constant',cval=0)
            y,x=np.where(cand)
            z=np.column_stack([a[y,x]]+[a[y+dy,x+dx] for dy,dx in D]).astype(float)
            lac=astroscrappy.detect_cosmics(np.nan_to_num(a),readnoise=read,gain=1.,satlevel=float(cap))[0][y,x]
            repeat=np.ones(len(x),bool)
            for j,b in enumerate(images):
                if i!=j:repeat&=maximum_filter(b,3)[y,x]>threshold[j]
            # Reference masks used for evaluation only.
            cr=f[i+6].data>0
            ignore=f[i+9].data
            ok=ignore[y,x]==0
            hit=ok&cr[y,x]
            other=ok&~cr[y,x]
            star=repeat&((ignore[y,x]&4)>0)
            sat=star&(z[:,0]>=h['SATURATE'])
            meta=dict(seq=name,plane=i,exposure=h['ORIGNAME'],target=h['OBJECT'],sha256=sha,
                sky=sky[i],read=read,cut=cap,sigma=width,area=a.size,cr_pixels=int((cr&(ignore==0)).sum()),
                peaks=len(x),cr=int(hit.sum()),other=int(other.sum()),sources=int(star.sum()),saturated=int(sat.sum()))
            print(name,i,len(x),meta['cr'],meta['sources'],width,flush=True)
            for scale,k in [(.8,5),(.6,5),(1.,5),(.8,3)]:
                q,vals=calc(z,k,scale*width,read,cap)
                flags={m:q>v+1e-8 for m,v in vals.items()}
                flags['lacosmic']=lac
                base=flags['base']
                assert not np.any(base&~flags['fallback'])
                for m,flag in flags.items():
                    failed=np.isnan(vals[m]) if m!='lacosmic' else np.zeros_like(flag)
                    row=dict(**meta,scale=scale,k=k,method=m)
                    for label,mask in [('cr',hit),('other',other),('source',star),('sat',sat)]:
                        for suffix,sel in [('flags',flag),('new',flag&~base),('lost',base&~flag),('skip',failed)]:
                            row[label+'_'+suffix]=int(np.sum(mask&sel))
                    results.append(row)
                diff=(base!=flags['robust'])|(base!=flags['lower'])|np.isnan(vals['robust'])
                for idx in np.flatnonzero(diff&(ok|star)):
                    cases.append(dict(seq=name,plane=i,scale=scale,k=k,y=y[idx],x=x[idx],
                        label='cr' if hit[idx] else 'other' if other[idx] else 'source',
                        q=q[idx],base=vals['base'][idx],lower=vals['lower'][idx],robust=vals['robust'][idx],
                        lac=int(lac[idx])))
    return results,cases

if __name__=='__main__':
    folder=dest/'scores'
    folder.mkdir(exist_ok=True)
    names=choose()
    import json
    for name,info in names.items():
        cache=folder/(name+'.json')
        if not cache.exists() and (dest/Path(info.filename).name).exists():
            rows,cases=sequence(name,info)
            cache.write_text(json.dumps([rows,cases],default=lambda a:a.item()))
    tables=[json.loads(p.read_text()) for n in names if (p:=folder/(n+'.json')).exists()]
    save(out/'optical_lco.csv',[r for t in tables for r in t[0]])
    save(out/'optical_lco_cases.csv',[r for t in tables for r in t[1]])
    print('sequences',len(tables),'of',len(names))
