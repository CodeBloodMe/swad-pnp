"""Conditional lower endpoint check using independent affine-minorant LPs."""
from optical_envelope import D,W,R2
import numpy as np,json
from pathlib import Path
from scipy.optimize import linprog
def endpoints(u,rho):
    # u positive, batch by neighbor. Requires the four axial caps finite.
    m=u.min(1)
    b=np.log(u[:,R2==1]/m[:,None])
    assert np.all(np.isfinite(b))
    c=np.minimum(b[:,:2],b[:,3:1:-1])
    P=((b[:,:2]+b[:,3:1:-1])/2).min(1)
    z=np.minimum.reduce([P,np.full_like(P,rho),(rho+c.min(1))/2,(rho+c.sum(1))/3])
    base=np.log(m)+rho
    return base+z,base+P

if __name__=='__main__':
    rng=np.random.default_rng(652)
    hist={}
    err=0.
    for j in range(512):
        rho=10**rng.uniform(-1.5,1)
        b=rng.uniform(0,6*rho,24)
        b[R2!=1]=0
        u=np.exp(b)
        lower,axis=endpoints(u[None],rho)
        opt=linprog([-1.,0,0],A_ub=np.c_[np.ones(24),D],b_ub=b+rho*R2,bounds=(None,None))
        assert opt.success
        err=max(err,abs(-opt.fun-lower[0]))
        assert lower[0]<=axis[0]+1e-10
    assert err<1e-8
    print(err)
    Path('phase4_final/optical_conditional.json').write_text(json.dumps(dict(lp_cases=512,max_error=err),indent=2))
