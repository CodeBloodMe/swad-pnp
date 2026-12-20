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
g0=maxgap(2/3)
g1=maxgap(2/3+.01)
assert abs(g0)<1e-10 and abs(g1-.005)<1e-10
out=dict(supports=len(W),lps=2*len(W),boundary_gap=g0,above_gap=g1)
Path('phase4_final/optical_pairs_check.json').write_text(json.dumps(out,indent=2))
print(out)
