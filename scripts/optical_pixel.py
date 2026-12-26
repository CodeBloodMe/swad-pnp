"""ACS/WFC F606W research example. Inputs are optical upper limits, never raw codes."""
from pathlib import Path
import argparse,csv,json,math
import numpy as np

DATA=Path(__file__).resolve().parents[1]/'phase4_final'/'fields'

def bank():
    directions=json.loads((DATA/'direction_train.json').read_text())
    w=np.unique([p['w'] for p in directions],axis=0)
    with (DATA/'guard_cost_scales.csv').open(newline='') as f:
        entries=list(csv.DictReader(f))
    scale=np.asarray([float(x['guard']) for x in entries])
    if w.shape!=(424,8) or [int(x['index']) for x in entries]!=list(range(424)) or not np.all(scale>0):
        raise ValueError('Unrecognized calibration files')
    return w*((1+1e-10)/scale)[:,None]

def predict(caps,lower=None,filters=None):
    """A missing cap is None. Use nonnegative optical signal in consistent units."""
    if len(caps)!=8:raise ValueError('Eight caps in row-major order excluding the center are required')
    h=np.array([np.inf if x is None else float(x) for x in caps])
    if np.isnan(h).any() or (h<=0).any():raise ValueError('Caps must be positive or missing')
    if lower is not None and (not math.isfinite(lower) or lower<0):raise ValueError('Invalid lower limit')
    w=bank() if filters is None else filters
    good=np.isfinite(h)
    keep=np.flatnonzero((w[:,~good]==0).all(1))
    result=dict(calibration='ACS/WFC F606W spatial guard',available=int(good.sum()),usable=int(len(keep)))
    if not len(keep):return dict(**result,status='abstain',upper=None)
    values=w[keep][:,good]@h[good]
    i=values.argmin()
    upper=float(values[i])
    if not math.isfinite(upper):raise ArithmeticError('Rescale the signal before evaluating')
    state='bound only' if lower is None else ('incompatible' if lower>upper else 'not excluded')
    return dict(**result,status=state,upper=upper,filter=int(keep[i]),coefficients=w[keep[i]].tolist())

def verify():
    w=bank()
    n=skipped=0
    for name in ['test','extra']:
        with (DATA/(name+'_stars.csv')).open() as f,(DATA/'guard_cost_targets.csv').open() as g:
            targets=[r for r in csv.DictReader(g) if r['split']==name]
            for row,t in zip(csv.DictReader(f),targets,strict=True):
                assert all(row[k]==t[k] for k in ('visit','x','y'))
                caps=[]
                for j in range(8):
                    x=float(row['v'+str(j)])
                    ok=int(row['dq'+str(j)])==0 and math.isfinite(x)
                    ok &= row['saturated']=='0' or j not in (1,6)
                    caps.append(max(1,x+5*math.sqrt(abs(x)+float(row['read'])**2)) if ok else None)
                r=predict(caps,filters=w)
                truth=float(t['guard_bank'])
                if math.isfinite(truth):assert math.isclose(r['upper'],truth,rel_tol=1e-9)
                else:
                    assert r['status']=='abstain'
                    skipped+=1
                n+=1
    assert n==2296 and skipped==4
    assert predict([None]*8,filters=w)['upper'] is None
    h=[1,2,3,4,5,6,7,8]
    v=predict(h,filters=w)['upper']
    assert math.isclose(predict([3*x for x in h],filters=w)['upper'],3*v)
    assert predict(h,v,filters=w)['status']=='not excluded'
    assert predict(h,v+1,filters=w)['status']=='incompatible'
    return dict(checked=n,abstained=skipped)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--caps',nargs=8,help='Eight upper limits row by row, omit center. Use NA if missing')
    group.add_argument('--example',action='store_true',help='Use rounded NGC 6569 caps from the paper')
    group.add_argument('--verify',action='store_true')
    parser.add_argument('--lower',type=float,help='Optional valid lower limit on center')
    opt=parser.parse_args()
    if opt.verify:out=verify()
    else:
        sample=[11934,None,20837,36476,58127,37521,None,48119]
        out=predict(sample if opt.example else [None if x.upper()=='NA' else float(x) for x in opt.caps],opt.lower)
    print(json.dumps(out,indent=2,allow_nan=False))
