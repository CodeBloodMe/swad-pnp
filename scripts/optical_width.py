"""Conservative feasibility over continuous Gaussian width ranges on saved case seeds."""
import json
import numpy as np
from scipy.optimize import linprog
from optical_intervals import OUT, EPS, STEP, design, cases


def envelopes(left, right):
    # Absorb the common positive PSF normalizer into unconstrained radiance.
    # Each remaining tap increases with width.
    low, high = design(left)[0], design(right)[0]
    return low/low[12,40], high/high[12,40]


def possible(obs, intervals):
    # Relax the transfer matrix entrywise. A real scene must satisfy these
    # inequalities for the subinterval containing its actual PSF.
    inside=obs<1
    rhs=np.r_[obs[inside]+EPS+STEP/2, -obs+EPS+STEP/2]
    for lo,hi in intervals:
        matrix=np.vstack((lo[inside],-hi))
        fit=linprog(np.r_[np.zeros(81),1.], A_ub=np.column_stack((matrix,-np.ones(len(rhs)))),b_ub=rhs,
                    options={'primal_feasibility_tolerance':1e-9})
        if not fit.success:
            raise RuntimeError(fit.message)
        if fit.fun<=1e-7:
            return True
    return False


grid=np.linspace(.8,1.1,13)
intervals=[envelopes(a,b) for a,b in zip(grid,grid[1:])]
for w in np.linspace(.8,1.1,101):
    matrix=design(w)[0]
    matrix=matrix/matrix[12,40]
    assert any(np.all(lo<=matrix+1e-12) and np.all(matrix<=hi+1e-12) for lo,hi in intervals)
def classify(obs,left,right,depth=0):
    if not possible(obs,[envelopes(left,right)]):
        return 'excluded'
    mid=(left+right)/2
    a=design(mid)[0]
    if possible(obs,[(a,a)]):
        return 'compatible'
    if depth>=10:
        return 'unresolved'
    first=classify(obs,left,mid,depth+1)
    if first=='compatible':
        return first
    second=classify(obs,mid,right,depth+1)
    if second=='compatible':
        return second
    return 'excluded' if first==second=='excluded' else 'unresolved'


point=design(.8)[0][:,40]
obs=np.rint(np.minimum(1,1.001*point/point[12])/STEP)*STEP
assert possible(obs,intervals)
with (OUT/'optical_intervals.csv').open() as stream:
    import csv
    rows=[r for r in csv.DictReader(stream) if r['split']=='test']
flags=[]
ambiguous=[]
exact=[(design(w)[0],design(w)[0]) for w in (.8,.85,.9,1.,1.05,1.1)]
for row,(name,j,label,obs) in zip(rows,cases(observations=True),strict=True):
    assert (name,j,label)==(row['photo'],int(row['feature']),row['label'])
    # A feasible nominal explanation is automatically in the interval union.
    status='nominal'
    if int(row['interval']):
        status='compatible' if possible(obs,exact) else classify(obs,.8,1.1)
    flags.append(int(status=='excluded'))
    ambiguous.append(int(status=='compatible'))
summary=dict(widths=grid.tolist(),protected_counterexample=True,flags=flags,
             alternate_feasible=ambiguous,alternate_count=sum(ambiguous),
             true_positive=sum(f for f,r in zip(flags,rows) if r['label']=='fault'),
             false_positive=sum(f for f,r in zip(flags,rows) if r['label']=='clip'))
errors=[]
for i in range(0,len(rows),8):
    group=rows[i:i+8]
    errors.append(sum(float(r['delete' if flags[i+k] else 'keep']) for k,r in enumerate(group))
                  /sum(int(r['ring']) for r in group))
summary['mean_ring_mse']=float(np.mean(errors))
(OUT/'optical_width_refined.json').write_text(json.dumps(summary)+'\n')
print({k:v for k,v in summary.items() if k not in ('flags','alternate_feasible')})
