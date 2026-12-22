"""Leave odd detector positions out. Stress local upper-only guards on measured PSFs."""
from optical_library import load_grid, D, W, R2, np, save

from scipy.optimize import linprog
a = load_grid()
v = np.array([[a[i,50+y+4*D[:,0],50+x+4*D[:,1]]/a[i,50+y,50+x]
               for y in range(-2,2) for x in range(-2,2)] for i in range(56)])
R = W@R2
assert np.all(v>0)
cost = -np.log(v)@W.T/R
global_rho = cost[::2].max()
rows = []
for i in range(1,56,2):
    neighbors = [j for j in range(0,56,2) if abs(j//7-i//7)+abs(j%7-i%7)==1]
    # Any nonnegative combination of neighboring templates is covered.
    # Allow one-sided additional drop in normalized neighbor/center ratios.
    base = cost[neighbors].max(axis=(0,1))
    # Minimize the maximum ratio of convex combination to observed neighbors.
    G = v[neighbors].reshape(-1,24)
    factors = []
    for stamp in v[i]:
        result = linprog(np.r_[np.zeros(len(G)),1.],
                         A_ub=np.column_stack([(G/stamp).T,-np.ones(24)]),b_ub=np.zeros(24),
                         A_eq=[np.r_[np.ones(len(G)),0.]],b_eq=[1.],method='highs')
        assert result.success
        weights = np.maximum(0.,result.x[:-1])
        factors.append(max((weights/weights.sum())@G/stamp))
    for e in [0,.005,.01,.025,.05]:
        rho = max(base+e/R)
        # Sufficient membership test via any one observed template, all phases.
        slack = np.log(v[neighbors].reshape(-1,24)[None,:,:]/v[i,:,None,:]).max(2).min(1)
        req = cost[i].max(1)
        inside = slack <= e+1e-12
        hull = np.log(factors)<=e+1e-10
        fail = req>rho+1e-12
        assert not ((inside | hull)&fail).any()
        rows.append(dict(position=i,neighbors=len(neighbors),log_drop=e,
                         width=(2*rho)**-.5,global_width=(2*global_rho)**-.5,
                         stamps=len(req),covered=inside.sum(),hull=hull.sum(),violations=fail.sum(),
                         max_excess=max(0,max(req)-rho),requested_precision=rho))
save('adaptive_library',rows)
for e in sorted({r['log_drop'] for r in rows}):
    g = [r for r in rows if r['log_drop']==e]
    print(e,sum(r['hull'] for r in g),sum(r['covered'] for r in g),sum(r['violations'] for r in g),
          sum(r['width']>r['global_width']+1e-10 for r in g),
          np.percentile([r['width'] for r in g],[0,50,100]),max(r['max_excess'] for r in g))
