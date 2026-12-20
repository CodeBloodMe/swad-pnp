"""Andor Aspen CG16M experiment. Run optical_unpack.py first from project root."""
import csv,json
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares
from optical_camera import distance,OUT
from optical_envelope import upper
from optical_unpack import P

def frames(pattern):
    paths=sorted(P.glob(pattern+'.npy'))
    for p in paths:
        h=json.loads(p.with_suffix('.json').read_text())
        assert h['INSTRUME']=='AspenCG16' and abs(float(h['CCD-TEMP'])+20)<.3
        assert float(h['EXPTIME'])==(0 if pattern=='Bias*' else 90)
        assert [int(h[k]) for k in ('XBINNING','YBINNING','XORGSUBF','YORGSUBF')]==[1,1,0,0]
    return paths

def load(p):
    return np.load(p,mmap_mode='r')[:4096,:4096]

def median(paths):
    out=np.empty((4096,4096),'f')
    for start in range(0,4096,256):
        sl=slice(start,start+256)
        out[sl]=np.median([load(p)[sl] for p in paths],axis=0)
    return out

def fit(a):
    y,x=np.mgrid[-6:7,-6:7]
    b=np.median(a)
    h=a[6,6]-b
    if h<500 or a.max()>50000:return
    if np.count_nonzero(a>b+.5*h)<5:return
    def residual(p):
        dx,dy,s,t,r,amp,sky=p
        u,v=(x-dx)/s,(y-dy)/t
        return (sky+amp*np.exp(-.5*(u*u+v*v-2*r*u*v)/(1-r*r))-a).ravel()/h
    f=least_squares(residual,[0,0,2,2,0,h,b],
        bounds=([-1,-1,.4,.4,-.8,0,-np.inf],[1,1,5,5,.8,2*h,np.inf]),max_nfev=60)
    dx,dy,s,t,r,amp,sky=f.x
    err=np.sqrt(np.mean(f.fun**2))
    if f.success and err<.04:
        return [*np.sqrt(np.linalg.eigvalsh([[s*s,r*s*t],[r*s*t,t*t]])),err]

def save(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def main():
    rng=np.random.default_rng(1212)
    bias=frames('Bias*')
    dark=frames('Dark*')
    lights=[p for p in frames('kelt*') if 'C084' in p.name or 'C125' in p.name]
    print(len(bias),len(dark),len(lights),flush=True)
    assert len(dark)>=6
    b=median(bias)
    d1=median(dark[::2])-b
    d2=median(dark[1::2])-b
    common=np.minimum(d1,d2)
    valid=np.zeros_like(b,bool)
    valid[16:-16,16:-16]=True
    hot=valid&(common>240)
    coords=np.argwhere(hot)
    sample=coords[rng.choice(len(coords),min(len(coords),128),replace=False)]
    clean=valid&(maximum_filter(np.maximum(d1,d2),13)<60)
    controls=np.argwhere(clean[::8,::8])*8
    controls=controls[rng.choice(len(controls),128,replace=False)]
    print(len(coords),'hot sites',flush=True)
    fits,rows,summary=[],[],[]
    for p in lights:
        raw=load(p)
        a=raw-b
        sky=np.median(a[::8,::8])
        peaks=np.argwhere(clean&(a==maximum_filter(a,13))&(a>sky+1000)&(a<50000))
        rng.shuffle(peaks)
        stars=[]
        for y,x in peaks[:800]:
            result=fit(a[y-6:y+7,x-6:x+7])
            if result:
                stars.append((y,x))
                fits.append(dict(frame=p.stem,y=y,x=x,minor=result[0],major=result[1],
                                 rms=result[2],split='test'))
            if len(stars)==100:break
        assert len(stars)>=40,len(stars)
        cut=len(stars)//2
        for row in fits[-len(stars):][:cut]:row['split']='fit'
        widths=np.array([f['minor'] for f in fits if f['frame']==p.stem and f['split']=='fit'])
        s=np.percentile(widths,5)
        white=np.argwhere(hot&(raw==65535))
        print(p.stem,sky,len(white),np.percentile(widths,[5,50,95]),flush=True)
        for label,points in [('all_hot',coords),('peaks',peaks),('hot',sample),('sky_control',controls),('star',stars[cut:]),('white_hot',white)]:
            if not len(points):continue
            def patches(im):
                return np.stack([im[y-2:y+3,x-2:x+3].ravel() for y,x in points])
            obs=patches(a)
            sat=patches(raw)==65535
            # A sensitivity budget in ADU with read plus shot components.
            e=5*np.sqrt(15**2+np.maximum(obs,0)/1.5)+.5
            cap=np.where(sat,np.inf,np.maximum(1,obs+e))
            lo=obs[:,12]-e[:,12]
            u=np.delete(cap,12,axis=1)
            basic,robust=upper(u,s)
            narrow=upper(u,.75*s)[0]
            tiny=upper(u,.4332925)[0]
            pair=np.sqrt(u[:,:12]*u[:,::-1][:,:12])*np.exp(np.array(
                [i*i+j*j for i in range(-2,3) for j in range(-2,3)][:12])/(2*s*s))
            for k,(y,x) in enumerate(points):
                
                # Preserve the true lower edge at saturation by rescaling to
                # the upper code after the center bias.
                scale=65535.-b[y,x]
                v=obs[k]/scale
                eps=e[k].max()/scale
                if label in ('all_hot','peaks'):
                    n=f=None
                else:
                    n=distance(v,s,s,True,sat[k])
                    f=distance(v,s,s,False,sat[k])
                rows.append(dict(frame=p.stem,group=label,y=y,x=x,dark1=d1[y,x],dark2=d2[y,x],
                    value=obs[k,12],raw=raw[y,x],sigma=s,lower=lo[k],upper=basic[k],upper1=robust[k],
                    envelope=int(lo[k]>basic[k]),lost_one=int(lo[k]>robust[k]),
                    narrower=int(lo[k]>narrow[k]),narrow_floor=int(lo[k]>tiny[k]),pair=int(lo[k]>pair[k].min()),
                    median5=int(lo[k]>np.median(u[k])),
                    context=n,full=f,budget=eps,abstain=int(n>eps) if label not in ('all_hot','peaks') else None,lp=int(n<=eps and f>eps+1e-7) if label not in ('all_hot','peaks') else None))
            block=rows[-len(points):]
            summary.append(dict(frame=p.stem,group=label,n=len(points),sky=float(sky),
                sigma_quantiles=np.percentile(widths,[5,50,95]).tolist(),
                **{key:sum(r[key] for r in block) if block[0][key] is not None else None for key in
                   ['envelope','lost_one','narrower','narrow_floor','pair','median5','abstain','lp']}))
        save('optical_ccd_sites',rows)
        save('optical_ccd_stars',fits)
        (OUT/'optical_ccd.json').write_text(json.dumps(dict(hot_sites=len(coords),
            bias=[p.name for p in bias],dark=[p.name for p in dark],results=summary),indent=2))
if __name__=='__main__':main()
