"""Paired native and injected upper-code challenge on captured SIDD-CC RAW."""
import csv
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import loadmat, whosmat
from scipy.optimize import linprog
from optical_intervals import OUT, ROOT, design


@lru_cache(None)
def matrix(width):
    a = design(width)[0]
    return a / a[12, 40]


def distance(y, left, right, omit=False, saturated=None):
    keep = np.ones(25, bool)
    keep[12] = not omit
    finite = keep & ((y < 1) if saturated is None else ~saturated)
    rows = np.vstack([matrix(left)[finite], -matrix(right)[keep]])
    rhs = np.r_[y[finite], -y[keep]]
    result = linprog(np.r_[np.zeros(81), 1.],
                     A_ub=np.column_stack([rows, -np.ones(len(rows))]), b_ub=rhs,
                     options={'primal_feasibility_tolerance':1e-9,
                              'dual_feasibility_tolerance':1e-9})
    if not result.success:
        raise ArithmeticError(result.message)
    assert np.max(rows @ result.x[:-1]-rhs) <= result.fun+1e-7
    return float(result.fun)


def load(kind, expected):
    path = ROOT/'data/SIDD-CC'/f'Benchmark{kind}BlocksRaw.mat.resume'
    if not path.exists():
        path = path.with_suffix('')
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == expected
    key, = [k for k,s,_ in whosmat(path) if s==(29,32,256,256)]
    return loadmat(path, variable_names=[key])[key]


def compare(obs):
    result = {}
    for s in (.5,.8,.95,1.1):
        result[f'full{s}'] = distance(obs,s,s)
        result[f'context{s}'] = distance(obs,s,s,True)
    result['directional'] = 1-min(obs[[7,17]].mean(),obs[[11,13]].mean())
    return result


def main():
    hashes = json.loads((ROOT/'ia_pnp/real_raw_summary.json').read_text())
    noisy = load('Noisy',hashes['noisy_sha256'])
    ref = load('Gt',hashes['truth_sha256'])
    rng = np.random.default_rng(48314)
    rows = []
    for entry,block in np.argwhere((noisy==1).any(axis=(2,3))):
        y = noisy[entry,block].astype(float)
        x = ref[entry,block]
        interior = np.zeros(y.shape,bool)
        interior[4:-4,4:-4] = True
        native = np.argwhere(interior & (y==1) & (x>=.98))
        pool = interior & (y>=.55) & (y<=.97) & (x>=.55) & (x<=.97)
        for i,j in rng.permutation(native)[:5]:
            possible = np.argwhere(pool[i%2::2,j%2::2])*2 + [i%2,j%2]
            if not len(possible):
                continue
            k,l = possible[rng.integers(len(possible))]
            pool[k,l] = False
            for label,r,c in [('native',i,j),('injected',k,l)]:
                obs = y[r-4:r+5:2,c-4:c+5:2].flatten()
                obs[12] = 1.
                rows.append(dict(entry=entry,block=block,label=label,row=r,col=c,
                                 original=y[r,c],reference=x[r,c],**compare(obs)))
        print(entry,block,len(rows),flush=True)
    with (OUT/'optical_camera.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary={}
    for label in ('native','injected'):
        group=[r for r in rows if r['label']==label]
        stats=dict(n=len(group),entries=sorted({int(r['entry']) for r in group}),
                   blocks=len({(r['entry'],r['block']) for r in group}))
        for eps in (.015,.05):
            for s in (.5,.8,.95,1.1):
                invalid=sum(r[f'context{s}']>eps+1e-7 for r in group)
                flagged=sum(r[f'context{s}']<=eps and r[f'full{s}']>eps+1e-7 for r in group)
                stats[f'{eps}_{s}']=[invalid,flagged]
        summary[label]=stats
    out=json.dumps(summary,indent=2)
    (OUT/'optical_camera.json').write_text(out+'\n')
    print(out)


if __name__=='__main__':
    main()

