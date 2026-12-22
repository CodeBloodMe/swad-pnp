"""One-exposure critical precision calibration. No evaluation masks enter the fit."""
from optical_paired import np, save, out, count, R2
from optical_envelope import W
from pathlib import Path
from scipy.stats import hypergeom
from functools import lru_cache

ETA = .05/16
SEED = 72196
R = W @ R2
assert R.min() >= 1-1e-12
FIX = 1/(2*.66688**2)


def features(z):
    err = 5*np.sqrt(abs(z)+25.)
    lower = np.maximum(0,z-err)
    q = lower[:,0]
    h = np.maximum(1,z[:,1:]+err[:,1:])
    logq = np.full(len(q),-np.inf)
    np.log(q,where=q>0,out=logq)
    score = np.empty(len(q))
    for i in range(0,len(q),1024):
        sl = slice(i,i+1024)
        score[sl] = ((logq[sl,None]-np.log(h[sl])@W.T)/R).max(1)
    return np.column_stack([score,q/h[:,R2==1].mean(1),q/np.median(h,axis=1)]),lower,h


def tail(n,m,j,b):
    # More than b evaluation controls before calibration control j.
    return hypergeom.cdf(j-1,n+m,n,j+b)


@lru_cache(None)
def rank(N,n,eta=ETA):
    # Independent fair coins per peak. n calibration controls, unknown m test controls.
    D = int(np.ceil(np.sqrt(2*N*np.log(4/eta))))
    low,high = max(0,n-D),min(N-n,n+D)
    # At fixed b=floor(m/100), failures increase with m by random insertion.
    m = np.unique(np.r_[np.arange(100*(low//100)+99,high,100),high]).astype(int)
    m = m[m>0]
    if n==0 or not len(m):
        return 0
    left,right = 0,n+1
    while right-left>1:
        j = (left+right)//2
        if np.max(tail(n,m,j,m//100)) <= eta/2:
            left = j
        else:
            right = j
    return left


def fit(scores,control):
    n = int(control.sum())
    j = rank(len(scores),n)
    if not j:
        return j,np.full(3,np.inf)
    return j,np.maximum([.5,0,0],np.partition(scores[control],n-j,axis=0)[n-j])


def run():
    files = sorted(Path('data/acs/adaptive').glob('*.npy'))
    assert len(files)==16
    frames = {}
    for f in files:
        data = np.load(f,allow_pickle=False)
        assert set(data[:,0]) <= set(range(1,210,7))
        score,lo,h = features(data[:,4:])
        label = data[:,3]>0
        field,exp = f.stem.rsplit('_',1)
        rng = np.random.default_rng(np.random.SeedSequence([SEED,int(field.replace('_','')),int(exp)]))
        cal = rng.integers(2,size=len(label))==0
        control = cal & ~label
        j,cut = fit(score,control)
        frames[field,int(exp)] = (score,lo,h,label,cal,j,cut)
        print(f.stem,len(data),control.sum(),j,cut,flush=True)
    rows,tests = [],[]
    for (field,exp),(s,l,h,y,c,j,cut) in frames.items():
        prev = frames.get((field,exp-1))
        z = cut[0]
        flags = {'fixed':s[:,0]>FIX, 'wide':s[:,0]>.5/.8**2,
                 'adaptive':s[:,0]>z,'axial':s[:,1]>cut[1],'median':s[:,2]>cut[2]}
        flags['guarded'] = s[:,0]>max(z,FIX)
        if prev is not None:
            flags['previous'] = s[:,0]>prev[-1][0]
            flags['prev_fixed'] = flags['fixed']
            flags['prev_same'] = flags['adaptive']
        repeated = []
        for seed in range(100):
            rng = np.random.default_rng([SEED+1,seed,int(field.replace('_','')),exp])
            a = rng.integers(2,size=len(y))==0
            # sorted indices reused for Monte Carlo order statistics
            if seed==0:
                ix = np.argsort(-s[:,0])
                ix = ix[~y[ix]]
            v = ix[a[ix]]
            r = rank(len(y),len(v))
            rho = max(.5,s[v[r-1],0]) if r else np.inf
            f = s[:,0]>rho
            repeated.append(dict(field=field,exp=exp,seed=seed,rank=r,
                                 cr=(~a&y).sum(),hit=(~a&y&f).sum(),
                                 unmarked=(~a&~y).sum(),warn=(~a&~y&f).sum()))
        tests.extend(repeated)
        # Paired test at the same precision is an exploratory comparator only.
        abstain = np.zeros(len(y),bool)
        paired = flags['adaptive'].copy()
        if np.isfinite(z):
            for ids in np.array_split(np.flatnonzero(~c),max(1,len(y)//2048)):
                scale = np.exp(z*R2)
                L,H = l[ids,1:]*scale,h[ids]*scale
                abstain[ids] = count(L,H,0)>4
                paired[ids] = (paired[ids] | (count(L,H,l[ids,0])>4)) & ~abstain[ids]
        flags['paired'] = paired
        for method,f in flags.items():
            skip = abstain if method=='paired' else np.zeros(len(y),bool)
            rows.append(dict(field=field,exp=exp,method=method,N=len(y),cal_controls=(c&~y).sum(),
                       rank=j,width=(2*z)**-.5,precision=z,axial=cut[1],median=cut[2],
                       cr=(~c&y).sum(),hit=(~c&y&f).sum(),unmarked=(~c&~y).sum(),
                       warn=(~c&~y&f).sum(),skip=(~c&skip).sum(),
                       gain=(~c&y&f&~flags['fixed']).sum(),loss=(~c&y&~f&flags['fixed']).sum()))
    save('adaptive',rows)
    save('adaptive_splits',tests)
    for name in dict.fromkeys(r['method'] for r in rows):
        t = [r for r in rows if r['method']==name]
        print(name,len(t),[int(sum(r[k] for r in t)) for k in ('cr','hit','unmarked','warn','skip','gain','loss')],
              'over',sum(100*r['warn']>r['unmarked'] for r in t),
              'wins',sum(r['gain']>r['loss'] for r in t))
    for key in ['hit','warn']:
        print(key,np.percentile([sum(r[key] for r in tests if r['seed']==i) for i in range(100)],[0,50,100]))
    print('split breaches',sum(100*r['warn']>r['unmarked'] for r in tests))


if __name__=='__main__':
    run()
