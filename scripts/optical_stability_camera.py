"""Exploratory camera transfer. See STABILITY_PROTOCOL.md for the fixed grid."""
from optical_lco import fits,save,out,choose,dest,maximum_filter,minimum_filter,zlib
import csv,json
import numpy as np
from optical_ccd import load,median,P
from optical_stability import D,intervals,names,tests
rows=[]
offset=np.vstack([[0,0],D])
def sample(im,y,x):
    return np.column_stack([im[y+i,x+j] for i,j in offset]).astype(float)

def measure(camera,frame,ref,y,read,area,left,right,groups):
    bias=camera=='Andor'
    for family,N in [('patch',25),('frame',area)]:
        lo,hi=intervals(y,read,N,1.5 if bias else 0.,bias,left=left,right=right)
        q=lo[:,0]
        for key,mul in [('effective',1),('aperture',1),('floor80',.8),('floor60',.6)]:
            s=ref if key=='effective' else mul*np.sqrt(ref**2-1/12)
            res=tests(lo[:,1:],hi[:,1:],s)
            if key=='effective':start=res
            pred=q[:,None]>res+1e-7
            for label,g in groups.items():
                for j,method in enumerate(names):
                    flag=pred[:,j]
                    b=pred[:,2]
                    tighter=(res[:,j]+1e-7<res[:,2])
                    rows.append(dict(camera=camera,frame=frame,label=label,family=family,width=key,s=s,ref=ref,
                        method=method,n=int(g.sum()),flags=int(sum(g&flag)),gain=int(sum(g&flag&~b)),
                        loss=int(sum(g&~flag&b)),skip=int(sum(g&np.isnan(res[:,j]))),
                        tight=int(sum(g&tighter)),raw_width_flags=int(sum(g&(q>start[:,j]+1e-7))),
                        clipped=int(sum(g&right[:,0])),clipped_flags=int(sum(g&right[:,0]&flag))))
    print(frame,len(y),flush=True)

def andor():
    meta=json.loads((out/'optical_ccd.json').read_text())
    bias=median([P/name for name in meta['bias']])
    with (out/'optical_ccd_sites.csv').open() as f: table=list(csv.DictReader(f))
    for m in meta['results']:
        if m['group']!='all_hot':continue
        frame=m['frame']
        rec=[r for r in table if r['frame']==frame and r['group'] in ('all_hot','star')]
        y,x=np.array([(int(r['y']),int(r['x'])) for r in rec]).T
        raw=sample(load(P/(frame+'.npy')),y,x)
        hot=np.array([r['group']=='all_hot' for r in rec])
        measure('Andor',frame,m['sigma_quantiles'][0],1.5*(raw-sample(bias,y,x)),22.5,4096**2,
                raw==0,raw>=65535,{'hot':hot,'star':~hot})

def lco():
    with (out/'optical_lco.csv').open() as g:
        old={r['exposure']:r for r in csv.DictReader(g)}
    for name,info in choose().items():
        file=dest/info.filename.split('/')[-1]
        assert zlib.crc32(file.read_bytes())==info.CRC
        with fits.open(file) as f:
            A=[np.array(h.data,dtype='f') for h in f[1:4]]
            threshold=[]
            for j,a in enumerate(A):
                b=float(np.nanmedian(a))
                threshold.append(b+5*np.sqrt(abs(b)+f[1+j].header['RDNOISE']**2))
            for i,a in enumerate(A):
                h=f[1+i].header
                frame=h['ORIGNAME']
                cut=min(h['SATURATE'],h['MAXLIN'])
                cand=(a>threshold[i])&(a==maximum_filter(a,3))&minimum_filter(np.isfinite(a),5,mode='constant',cval=0)
                y,x=np.where(cand)
                z=sample(a,y,x)
                repeat=np.ones(len(y),bool)
                for j,b in enumerate(A):
                    if i!=j:repeat&=maximum_filter(b,3)[y,x]>threshold[j]
                ignore=f[9+i].data[y,x]
                cr=f[6+i].data[y,x]>0
                groups=dict(cr=(ignore==0)&cr,other=(ignore==0)&~cr,sources=repeat&((ignore&4)>0))
                assert all(v.sum()==int(old[frame][k]) for k,v in groups.items())
                measure('LCO',frame,float(old[frame]['sigma']),np.minimum(z,cut),h['RDNOISE'],a.size,
                    False,z>=cut,groups)
if __name__=='__main__':
    andor()
    lco()
    save(out/'optical_stability_camera.csv',rows)
