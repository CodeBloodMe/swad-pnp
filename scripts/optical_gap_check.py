"""Independent finite LP check at and above the sharp pair threshold."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from optical_envelope import D,W,R2
from scipy.optimize import linprog
import numpy as np,json
from pathlib import Path
axis=np.where(R2==1)[0]
pairs=np.zeros((2,24))
pairs[0,axis[[0,3]]]=.5
pairs[1,axis[[1,2]]]=.5
def maxgap(L):
    results=[]
    for w in W:
        # Maximum of min over axial costs minus this support's cost.
        a=np.c_[w-pairs,np.ones(2)]
        r=linprog(np.r_[np.zeros(24),-1],A_ub=a,b_ub=np.repeat(1-w@R2,2),
                  bounds=[(0,L) if j in axis else (0,None) for j in range(24)]+[(None,None)])
        assert r.success
        results.append(-r.fun)
    return max(results)
# Independent comparisons across both transitions. The boundary run
# at 2/3 is already recorded in optical_pairs_check.json.
checks=[]
for L in [0,.3,.665,.7,1,1.32,4/3,1.34,1.5,2,5,20]:
    predicted=max(0,L/2-1/3,L-1)
    observed=maxgap(L)
    assert abs(observed-predicted)<1e-9
    checks.append(dict(contrast=L,exact=predicted,lp=observed))
Path('phase4_final/optical_gap_check.json').write_text(json.dumps(checks,indent=2))
print(len(W)*len(checks),'LPs passed')
