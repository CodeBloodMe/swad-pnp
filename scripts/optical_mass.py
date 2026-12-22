"""Punctured axial moments. Compare center predictions without using the center as input."""
from optical_paired import np, D, R2, count, save, out
from optical_redundancy import ceilings
from optical_library import load_grid
from optical_camera import load
from scipy.ndimage import maximum_filter, minimum_filter
import json
from itertools import product

IDX = {tuple(u):i for i,u in enumerate(D)}
AXES = [[IDX[tuple(t*u)] for t in [-2,-1,1,2]] for u in np.eye(2,dtype=int)]


def coeff(K):
    l,u = np.exp([-K,K])
    V = np.array([[1,x+y,x*y] for x,y in [(l,l),(l,u),(u,u)]])
    V /= V.sum(1,keepdims=True)
    R = V@V[:,::-1].T  # central coefficient of products
    return V,R,1/R.min()-1


def passes(A):
    # Three-dimensional copositivity. Strictly positive diagonal on active rows.
    d = A.diagonal(axis1=1,axis2=2)
    valid = (d>0).all(1)
    scale = np.sqrt(np.maximum(d,1e-100))
    a,b,c = (A[:,i,j]/(scale[:,i]*scale[:,j]) for i,j in [(0,1),(0,2),(1,2)])
    return valid & (np.minimum(np.minimum(a,b),c)>=-1) & (
        1+a+b+c+np.sqrt(2*np.maximum(0,1+a)*np.maximum(0,1+b)*np.maximum(0,1+c))>=0)


def axial(x,K=1.):
    V,R,C = coeff(K)
    m,b,d,p = x.T
    A = np.zeros((len(x),3,3))
    A[:,0,0],A[:,2,2] = p,m
    A[:,0,1]=A[:,1,0]=-d
    A[:,1,2]=A[:,2,1]=-b
    A = V@A@V.T
    lo = np.zeros(len(x))
    hi = C*np.maximum(b,d)+1
    for _ in range(47):
        mid = (lo+hi)/2
        good = passes(A+mid[:,None,None]*R)
        lo,hi = np.where(good,lo,mid),np.where(good,mid,hi)
    return hi


def endpoints(h,l,K=1.):
    base,r = ceilings(l,h)
    pred = np.mean([axial(h[:,ids],K) for ids in AXES],axis=0)
    reject = count(l,h,0.)>3
    low = np.zeros(len(h))
    high = base.copy()
    active = np.flatnonzero(~reject & (count(l,h,base)>3))
    for _ in range(23):
        if not len(active):
            break
        center = (low[active]+high[active])/2
        bad = count(l[active],h[active],center)>3
        high[active[bad]]=center[bad]
        low[active[~bad]]=center[~bad]
    high[reject]=np.nan
    return dict(upper=base,fragment=r[:,3],paired=high,axial=pred)


def measured():
    a = load_grid()
    coords = np.vstack([[0,0],D])
    obs = np.array([a[j,50+y+4*coords[:,0],50+x+4*coords[:,1]]
                   for j in range(1,56,2) for y,x in product(range(-2,2),repeat=2)])
    for width in (.66688,.8):
        yield 'WFC3',width,0.,obs[:,1:],obs[:,0],np.arange(len(obs))//16*2+1
    hashes=json.loads((out/'optical_sidd_hashes.json').read_text())
    noisy=load('Noisy',hashes['noisy_sha256'])
    gt=load('Gt',hashes['truth_sha256'])
    samples=[]
    for i,j in np.ndindex(noisy.shape[:2]):
        z=noisy[i,j].astype(float)
        support=np.zeros((9,9),bool)
        support[::2,::2]=True
        ok=(maximum_filter(z,footprint=support)<.98)&(minimum_filter(z,footprint=support)>.01)
        ok[:4]=ok[-4:]=False
        ok[:,:4]=ok[:,-4:]=False
        ok &= (z>.05)&(z==maximum_filter(z,footprint=support))
        if not ok.any(): continue
        y,x=np.unravel_index(np.where(ok,z,-np.inf).argmax(),z.shape)
        samples.append((i*32+j,y,x,gt[i,j,y,x],z[y+2*D[:,0],x+2*D[:,1]]))
    save('mass_sites',[dict(entry=n//32,block=n%32,y=y,x=x,reference=t)
                       for n,y,x,t,_ in samples])
    z = np.stack([r[-1] for r in samples])
    t = np.array([r[3] for r in samples],float)
    ix = np.array([r[0] for r in samples])
    assert (t>0).all()
    for width,err in [(.8,.015),(.8,.05),(1.1,.015)]:
        yield 'SIDD',width,err,z,t,ix


def run():
    rows,detail=[],[]
    for name,width,err,z,t,ix in measured():
        scale=np.exp(R2/(2*width**2))
        h,l=(z+err)*scale,np.maximum(0,z-err)*scale
        vals=endpoints(h,l)
        vals['median']=np.median(z[:,R2<=2],axis=1)
        for i,ref in enumerate(t):
            detail.append(dict(camera=name,width=width,err=err,source=ix[i],reference=ref,
                               **{k:v[i] for k,v in vals.items()}))
        common=np.isfinite(vals['paired'])&np.isfinite(vals['fragment'])
        for k,v in vals.items():
            e=v/t-1
            d=(vals['upper']-v)/t
            rows.append(dict(camera=name,width=width,err=err,method=k,n=len(t),skip=np.isnan(e).sum(),
                             common=common.sum(),below=(e<-1e-6).sum(),mae=np.nanmedian(abs(e)),
                             signed=np.nanmedian(e),common_mae=np.median(abs(e[common])) if common.any() else '',
                             tighter=(d>1e-6).sum(),gain1=(d>.01).sum(),
                             improved=(abs(e)+1e-6<abs(vals['upper']/t-1)).sum()))
        print(name,width,err,len(t),[(r['method'],int(r['skip']),int(r['below']),round(float(r['mae']),4),int(r['gain1'])) for r in rows[-5:]],flush=True)
    save('mass_camera',rows)
    save('mass_detail',detail)


if __name__=='__main__':
    run()
