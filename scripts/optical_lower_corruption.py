"""Independent checks of one bad lower observation, no use of any camera masks."""
from optical_lower import D,R2,bounds
import json
import numpy as np
from pathlib import Path
rng=np.random.default_rng(44801)
records=[]
for s in [.57,.95,1.5,2.1]:
    n=3000
    z=rng.uniform(-2,2,(n,2,3))
    w=s*rng.uniform(1,1.15,(n,3))
    mass=rng.dirichlet(np.ones(3),n)*rng.uniform(1.005,1.25,(n,1))
    f=(mass[:,None,:]*np.exp((D@z-.5*R2[None,:,None])/w[:,None,:]**2)).sum(2)
    for noise in [.001,.015]:
        e=noise+.5/4095
        y=np.rint(np.clip(f+noise*rng.uniform(-1,1,f.shape),0,1)*4095)/4095
        # Force a uniformly chosen site in the inner ring to its maximum.
        j=rng.choice(np.where(R2<=2)[0],n)
        changed=int((y[np.arange(n),j]<1).sum())
        y[np.arange(n),j]=1
        lo=np.maximum(y-e,0)
        hi=np.where(y==1,np.inf,y+e)
        ans=bounds(lo,hi,s)
        assert np.all(ans['robust']>=mass.sum(1)-1e-8)
        assert np.all(ans['base']>=mass.sum(1)-1e-8)
        # Exhaustively drop each lower measurement on a small subset.
        trial=[]
        for i in range(24):
            test=lo[:25].copy()
            test[:,i]=0
            trial.append(bounds(test,hi[:25],s)['lower'])
        np.testing.assert_allclose(np.nanmax(trial,axis=0),ans['robust'][:25],rtol=1e-10)
        records.append(dict(width=s,noise=noise,n=n,changed=changed,
            no_deletion_invalid=int(np.isnan(ans['lower']).sum()),
            no_deletion_false=int((ans['lower']<1-e).sum()),
            robust_invalid=int(np.isnan(ans['robust']).sum()),robust_false=int((ans['robust']<1-e).sum())))
Path('phase4_final/optical_lower_corruption.json').write_text(json.dumps(records,indent=2))
print({k:sum(r[k] for r in records) for k in list(records[0])[2:]})
