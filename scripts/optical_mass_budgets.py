"""Matched geometries with point, integrated and measured kernels. No simulated scene is counted as a camera frame."""
from optical_mass import np,D,R2,load_grid,save,product
from scipy.special import ndtr
from itertools import combinations

def settings():
    a=load_grid()
    s=.66688
    offsets=np.vstack([[0,0],D])
    phases=np.array(list(product(range(-2,2),repeat=2)))
    ids=np.array([(i,j) for i,j in combinations(range(16),2)
                  if sorted(abs(phases[i]-phases[j]))==[1,3]])
    shift=offsets[None,:,:]+phases[:,None,:]/4
    point=np.exp(-np.sum(shift**2,axis=2)/(2*s*s))
    integrated=np.prod(ndtr((shift+.5)/s)-ndtr((shift-.5)/s),axis=2)
    physical=np.stack([np.array([a[j,50+y+4*offsets[:,0],50+x+4*offsets[:,1]]
                    for y,x in phases]) for j in range(1,56,2)])


    for tag,A in [('point',point[None]),('integrated',integrated[None]),('measured',physical)]:
        v=A[:,:,1:]/A[:,:,:1]
        mix=v[:,ids].mean(axis=2).reshape(-1,len(D))
        for width in ([s,.64] if tag=='point' else [s]):
            scale=np.exp(R2/(2*width**2))
            h=mix*scale
            yield tag,width,0.,h,h,np.ones(len(h))

from optical_mass import measured, count
from optical_redundancy import W

def camera():
    for tag,width,err,z,t,idx in measured():
        if tag=='WFC3' and width>.7: continue
        lift=np.exp(R2/(2*width**2))
        yield tag,width,err,(z+err)*lift,np.maximum(z-err,0)*lift,t

def run():
    rows=[]
    for tag,width,err,h,l,t in list(settings())+list(camera()):
        base=np.exp((np.log(h)@W.T).min(1))
        near=count(l,h,base-1e-6*t)
        skip=count(l,h,0)
        for k in range(4):
            good=skip<=k
            b=base.copy()
            b[~good]=np.nan
            a=np.zeros(len(b))
            ids=np.flatnonzero(good&(near>k))
            if len(ids):
                for _ in range(22):
                    mid=(a[ids]+b[ids])/2
                    bad=count(l[ids],h[ids],mid)>k
                    b[ids[bad]]=mid[bad]
                    a[ids[~bad]]=mid[~bad]
            r=dict(kind=tag,width=width,err=err,k=k,n=len(b),skip=(~good).sum(),
                   tighter=len(ids),below=(b<t*(1-1e-6)).sum(),baseline_below=(base<t*(1-1e-6)).sum(),
                   excess=np.nanmedian(b/t-1),abs_error=np.nanmedian(abs(b/t-1)),
                   baseline=np.median(base/t-1),base_abs=np.median(abs(base/t-1)),
                   improvement=np.nanmedian((base-b)/t))
            rows.append(r)
        print(tag,width,err,[(int(r['skip']),int(r['tighter']),int(r['below']),round(float(r['excess']),5)) for r in rows[-4:]],flush=True)
    save('mass_budgets',rows)

if __name__=='__main__':
    run()
