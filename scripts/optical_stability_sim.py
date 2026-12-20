"""Window rates and analytic pixel integration with shot/read noise."""
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[key]='1'
import numpy as np
from scipy.special import ndtr
from optical_stability import intervals,window,D,R2,tests
import csv,json
from pathlib import Path
dest=Path('phase4_final')
def save(name,r):
    with (dest/('optical_stability_'+name+'.csv')).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=r[0])
        writer.writeheader()
        writer.writerows(r)

def rates():
    h=2.**(-np.arange(3,14))
    e=h**3
    s=.8
    scale=np.exp(-R2/(2*s**2))
    M=np.cosh(h[:,None]*D[:,0]+D[:,1])
    l=(M-e[:,None])*scale
    u=(M+e[:,None])*scale
    b3,t3=window(l,u,s,1,guard=0)
    b5,t5=window(l,u,s,2,guard=0)
    assert np.allclose(t3,np.cosh(h)+e,rtol=0,atol=1e-11)
    assert np.all(t5-1>=e*.999) and np.all(t5-1<8*e)
    fit=lambda z:float(np.polyfit(np.log(e[-6:]),np.log(z[-6:]-1),1)[0])
    print('rates',fit(t3),fit(t5),flush=True)
    save('rates',[dict(h=a,delta=b,t3=c,t5=d,scaled3=(c-1)/a**2,scaled5=(d-1)/b)
                  for a,b,c,d in zip(h,e,t3,t5)])
    return [fit(t3),fit(t5)]

def scene(loc,t,w,fraction):
    # Row-specific widths. Pixel mean exactly normalized to one at the origin.
    v=np.vstack([[0,0],D])[None,:,None,:]-loc[:,None,:,:]
    T=t[:,None,:,None]
    if w:
        a,b=(v-w/2)/T,(v+w/2)/T
        mass=ndtr(b)-ndtr(a)
        image=np.prod(mass,axis=-1)
        normal=lambda r:np.exp(-r*r/2)/np.sqrt(2*np.pi)
        slope=((normal(b)-normal(a))/(T*mass))[:,0]
    else:
        image=np.exp(-.5*np.sum((v/T)**2,axis=-1))
        slope=loc/(t[:,:,None]**2)
    weights=np.c_[fraction,1-fraction]
    f=np.sum(weights[:,None,:]*image/image[:,:1,:],axis=-1)
    ideal=np.sum(np.exp(D@slope.transpose(0,2,1))*weights[:,None,:],axis=-1)
    return f,slope,ideal

def check_projection(f,ideal,t,w,s):
    rho=.5/s**2
    k=max(rho-.5/v**2+w**2/(24*v**4) for v in (s,float(t.max())))
    ratio=np.log(f[:,1:]/ideal)+R2*rho
    assert np.min(ratio)>-1e-9 and np.max(ratio-k*R2)<1e-9
    return k

def dual(slopes,lo,hi,s,true):
    # Evaluate the two reflected equality witnesses, including interval padding.
    idx={tuple(x):i for i,x in enumerate(D)}
    scale=np.exp(R2/(2*s*s))
    H=hi*scale
    L=lo*scale
    caps=[]
    for k,v in enumerate(slopes):
        dv=v[1]-v[0]
        order=np.argsort(abs(dv))
        eye=np.eye(2,dtype=int)[order]*np.where(dv[order,None]<0,-1,1)
        X,Y=np.exp(-v@eye[1]),np.exp(-v@(eye[0]+eye[1]))
        def bound(p,r,x,y):
            lam=(y[1]-y[0])/(x[1]-x[0]) if x[1]!=x[0] else y[0]/x[0]
            beta=max(0,lam*x[0]-y[0])
            assert lam>0
            a,b,c,d,e=[idx[tuple(u)] for u in [p,-p,r,(p+r)//2,(r-p)//2]]
            return .5*(lam*H[k,a]+H[k,b]/lam+beta**2*H[k,c]/lam)+beta*(H[k,e]/lam-L[k,d])
        p=eye[0]
        r=p+2*eye[1]
        caps.append(max(bound(p,r,X,Y),bound(-p,-r,1/X,1/Y)))
    caps=np.array(caps)
    assert np.all(true<=caps+2e-7)
    return caps

def simulate():
    rng=np.random.default_rng(60281)
    n=2048
    loc=rng.uniform(-1.2,1.2,(n,2,2))
    frac=rng.uniform(.05,.95,n)
    results=[]
    for span in [0.,.15]:
        t=1.1*(1+span*rng.random((n,2)))
        for w in [0.,1.]:
            f,slopes,ideal=scene(loc,t,w,frac)
            for s in [1.1,.88]:
                kappa=check_projection(f,ideal,t,w,s)
                scores=tests(f[:,1:],f[:,1:],s)
                assert np.min(scores)>1-1e-8
                cap=dual(slopes,f[:,1:],f[:,1:],s,scores[:,3])
                if w==0 and span==0 and s==1.1:assert np.max(cap-1)<1e-8
                results.append(dict(span=span,w=w,s=s,kappa=kappa,n=n,
                    p50_upper5=np.median(scores[:,2]-1),p50_gram3=np.median(scores[:,1]-1),
                    p50_gram5=np.median(scores[:,3]-1),p95_gram5=np.quantile(scores[:,3]-1,.95),
                    p50_dual=np.median(cap-1)))
    save('integrated',results)
    # Realistic finite-code test, includes a right-censored optical center.
    n=8192
    loc=rng.uniform(-1.2,1.2,(n,2,2))
    t=rng.uniform(1.1,1.265,(n,2))
    f,slopes,ideal=scene(loc,t,1.,rng.uniform(.05,.95,n))
    rows=[]
    for level in [2000.,20000.,70000.]:
        mu=f*level
        read=7.
        z=np.clip(np.rint(rng.poisson(mu)+rng.normal(0,read,mu.shape)),0,65535)
        l,u=intervals(z,read,25,step=1.,left=z==0,right=z==65535)
        ok=((l<=mu)&(mu<=u)).all(1)
        for s in [1.1,.88]:
            check_projection(f,ideal,t,1.,s)
            scores=tests(l[:,1:],u[:,1:],s)
            assert np.all(scores[ok]>=level-1e-6)
            assert not np.any(l[ok,:1]>scores[ok]+1e-6)
            subset=ok&np.isfinite(u[:,1:]).all(1)
            if np.any(subset):
                dual(slopes[subset],l[subset,1:]/level,u[subset,1:]/level,s,scores[subset,3]/level)
            rows.append(dict(signal=level,s=s,n=n,covered=int(ok.sum()),clipped=int(sum(z[:,0]==65535)),
                 finite_dual=int(subset.sum()),false3=int(sum(l[:,0]>scores[:,1]+1e-6)),
                 false5=int(sum(l[:,0]>scores[:,3]+1e-6)),skip5=int(np.isnan(scores[:,3]).sum()),
                 median_excess5=np.nanmedian(scores[:,3]/level-1)))
    save('noise',rows)
    print('coverage',[(r['signal'],r['covered'],r['false5']) for r in rows[::2]])
if __name__=='__main__':
    slopes=rates()
    simulate()
    (dest/'optical_stability_fit.json').write_text(json.dumps(dict(t3=slopes[0],t5=slopes[1]),indent=2))
