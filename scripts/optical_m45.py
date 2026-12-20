"""M45 Bayer validation. Reference frames supply positions, never detector inputs."""
import os,sys,csv,json
os.environ['OMP_NUM_THREADS']='2'
os.environ['OPENBLAS_NUM_THREADS']='1'
from optical_m45_fetch import P,IDS
sys.path.insert(0,str(P/'deps'))
import astroscrappy
import numpy as np
from scipy.ndimage import maximum_filter,label,center_of_mass
from scipy.spatial.distance import cdist
from optical_ccd import save,OUT
from scipy.optimize import least_squares
def fit(a):
    y,x=np.mgrid[-6:7,-6:7]
    b=np.median(a)
    h=a[6,6]-b
    if h<500 or a.max()>50000:return
    if np.count_nonzero(a>b+.15*h)<4:return
    def residual(p):
        dx,dy,s,t,r,amp,sky=p
        u,v=(x-dx)/s,(y-dy)/t
        return (sky+amp*np.exp(-.5*(u*u+v*v-2*r*u*v)/(1-r*r))-a).ravel()/h
    f=least_squares(residual,[0,0,1,1,0,h,b],
        bounds=([-1,-1,.4,.4,-.8,0,-np.inf],[1,1,5,5,.8,2*h,np.inf]),max_nfev=60)
    dx,dy,s,t,r,amp,sky=f.x
    err=np.sqrt(np.mean(f.fun**2))
    if f.success and err<.04:
        return [*np.sqrt(np.linalg.eigvalsh([[s*s,r*s*t],[r*s*t,t*t]])),err]


from optical_envelope import upper,R2,W
TOP=65534
LEVELS=(65534,65528,65528,65534)
def limit(a):
    return np.tile(np.array(LEVELS).reshape(2,2),(a.shape[0]//2,a.shape[1]//2))
def top_at(y,x):
    return LEVELS[2*(int(y)%2)+int(x)%2]
def white_row(r,k):
    return int(r[k])==top_at(r['y'],r['x'])
def read(i):
    p=P/f'img-{i:04d}r.fits'
    h=p.read_bytes()[:2880].decode('ascii')
    assert all(t in h for t in ['stellina-7ba7ce','BGGR','3072','2080','32768','10000'])
    a=np.fromfile(p,dtype='>i2',offset=2880,count=3072*2080).reshape(2080,3072).astype('i')+32768
    assert a.max()==TOP and np.all(a<=limit(a))
    return a

def blobs(a):
    l,n=label(a>20000,np.ones((3,3)))
    ids=np.flatnonzero(np.bincount(l.ravel())[1:]>20)+1
    return np.array(center_of_mass(a,l,ids)).reshape(-1,2)

def register(ref,stars):
    if len(stars)<4:return None,0,None
    dif=(stars[:,None]-ref).reshape(-1,2)
    votes=(cdist(dif,dif)<5).sum(1)
    init=dif[votes.argmax()]
    dist=cdist(ref+init,stars)
    match=dist.min(1)<6
    if match.sum()<4:return None,0,None
    delta=stars[dist.argmin(1)[match]]-ref[match]
    shift=np.median(delta,0)
    return shift,int(match.sum()),float(np.max(np.linalg.norm(delta-shift,axis=1)))

def widths(ref,hot):
    profiles=[]
    for i in range(2):
        for j in range(2):
            a=ref[i::2,j::2]
            mask=(a==maximum_filter(a,13))&(a>7000)&(a<45000)
            mask &= maximum_filter(hot[i::2,j::2],13)==0
            for y,x in np.argwhere(mask):
                if min(y,x,a.shape[0]-y,a.shape[1]-x)<7:continue
                f=fit(a[y-6:y+7,x-6:x+7])
                if f:profiles.append(dict(phase=2*i+j,y=y,x=x,minor=f[0],major=f[1],rms=f[2]))
    return profiles

def main():
    refs=[read(i) for i in IDS[:6]]
    minimum=np.minimum.reduce(refs)
    hot=minimum>=10000
    ref=blobs(refs[0])
    count=np.zeros(len(ref),int)
    shifts=[]
    for a in refs:
        stars=blobs(a)
        shift,n,res=register(ref,stars)
        count+=cdist(ref+shift,stars).min(1)<5
        shifts.append(shift.tolist())
    ref=ref[count>=5]
    profiles=widths(refs[0],hot)
    print('stars',len(ref),'profiles',len(profiles),'shifts',shifts,flush=True)
    assert len(profiles)>15
    save('optical_m45_fits',profiles)
    s=float(np.percentile([f['minor'] for f in profiles],5))
    print('sigma',s,flush=True)
    del refs
    interior=np.zeros_like(hot)
    interior[16:-16,16:-16]=True
    rows=[]
    summary=dict(sigma=s,training_shifts=shifts,version=astroscrappy.__version__,frames=[])
    for frame in IDS[6:]:
        a=read(frame)
        shift,n,res=register(ref,blobs(a))
        saturated=np.argwhere(interior & ~hot & (a==limit(a)))
        stars=np.full(a.shape,-1,'i')
        if shift is not None and len(saturated):
            dist=cdist(saturated,ref+shift)
            good=dist.min(1)<=16
            stars[tuple(saturated[good].T)]=dist[good].argmin(1)
        info=dict(frame=frame,matches=n,max_residual=res,shift=None if shift is None else shift.tolist(),
                  hot=int((hot&interior).sum()),star=int((stars>=0).sum()),unassigned=int(len(saturated)-(stars>=0).sum()),noise=[])
        print(info,flush=True)
        for i in range(2):
            for j in range(2):
                sl=np.s_[i::2,j::2]
                b=a[sl].astype('f')
                med=np.median(b)
                noise=float(1.4826*np.median(abs(b-med)))
                info['noise'].append(noise)
                y,x=np.where((hot[sl]&interior[sl])|(stars[sl]>=0))
                raw=np.stack([b[y+dy,x+dx] for dy in range(-2,3) for dx in range(-2,3)],1).astype(float)
                e=5*noise
                lo=raw[:,12]-e
                u=np.delete(np.where(raw==LEVELS[2*i+j],np.inf,raw+e),12,axis=1)
                base,rob=upper(u,s)
                tight=upper(u,.75*s)[0]
                pair=np.min(np.sqrt(u[:,:12]*u[:,::-1][:,:12])*np.exp(R2[:12]/(2*s*s)),1)
                # Inverse threshold for Gaussian precision, with no information from clipped caps.
                bad=(~np.isfinite(u))@(W.T>0)
                ratios=(np.log(np.maximum(lo,1))[:,None]-np.log(np.where(np.isfinite(u),u,1))@W.T)/(W@R2)
                ratios[bad]=-np.inf
                critical=np.maximum(0,ratios.max(1))
                assert np.array_equal(critical>1/(2*s*s),lo>base)
                # Strongest two-sided immediate directional evidence, using a max on each axis.
                d=np.array([6,7,8,11])
                direct=np.min(np.maximum(u[:,d],u[:,23-d]),1)
                local=np.median(u,1)
                cr,_=astroscrappy.detect_cosmics(b,gain=1.,readnoise=noise,satlevel=float(LEVELS[2*i+j]),niter=4)
                for k,(r,c) in enumerate(zip(y,x)):
                    yy,xx=2*r+i,2*c+j
                    rows.append(dict(frame=frame,y=yy,x=xx,phase=2*i+j,raw=a[yy,xx],
                        min_ref=minimum[yy,xx],star=stars[yy,xx],critical=critical[k],
                        envelope=int(lo[k]>base[k]),robust=int(lo[k]>rob[k]),narrow=int(lo[k]>tight[k]),
                        pair=int(lo[k]>pair[k]),direction=int(lo[k]>direct[k]),median=int(lo[k]>local[k]),
                        lacosmic=int(cr[r,c])))
        summary['frames'].append(info)
        save('optical_m45_sites',rows)
        (OUT/'optical_m45.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':main()
