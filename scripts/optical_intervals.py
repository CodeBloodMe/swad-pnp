"""Single-site optical consistency and paired local deconvolution on photo textures."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import linprog
from psf_patch_study import design, witness

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "phase4_final"
STEP = 1 / 4095
EPS = .015
LIMIT = 1 - STEP / 2 - EPS
NEIGHBORS = np.arange(25) != 12


def interval_test(a, obs):
    # No input below zero before noise. Top codes impose only a lower bound.
    available = NEIGHBORS & (obs < 1)
    upper = obs + STEP / 2 + EPS
    lower = np.maximum(obs - STEP / 2 - EPS, 0)
    prices = np.r_[upper[available], -lower[NEIGHBORS]]
    matrix = np.vstack((a[available], -a[NEIGHBORS]))
    # A dual witness must dominate the center at every contributing scene site.
    weights = witness(matrix, a[12], prices)
    if weights is None:
        return False
    bound = prices @ weights
    if bound < LIMIT - 1e-7:
        # Check independently by solving the primal on each rejected sample.
        fit = linprog(-a[12], A_ub=matrix, b_ub=prices, bounds=(0, None),
                      options={"primal_feasibility_tolerance": 1e-10,
                               "dual_feasibility_tolerance": 1e-10})
        assert fit.success and abs(-fit.fun-bound) < 1e-6
        return True
    return False


def restore(a, obs, remove):
    # Ridge regression on the full 9x9 halo. Other clipped samples are omitted.
    mask = obs < 1
    mask[12] = not remove
    rows = a[mask]
    return np.clip(rows.T @ np.linalg.solve(rows @ rows.T + .01*np.eye(len(rows)),
                                           obs[mask]), 0, 1)


def cases(observations=False):
    rng = np.random.default_rng(81723)
    a, kernel = design(.95)
    y, x = np.mgrid[-4:5, -4:5]
    for split, folder in [('dev','Kodak24'), ('test','CBSD68/CBSD68/0')]:
        paths = sorted((ROOT/'data'/folder).glob('*.png'))
        assert len(paths) == (24 if split == 'dev' else 68)
        for path in paths:
            gray = np.array(Image.open(path).convert('L'),dtype=float)/255
            for j in range(4):
                i0, j0 = rng.integers(0, np.array(gray.shape)-8)
                texture = .03 + .39 * gray[i0:i0+9,j0:j0+9].ravel()
                angle = rng.uniform(0,np.pi)
                axis = x*np.cos(angle)+y*np.sin(angle)-rng.uniform(-.5,.5)
                shape = [np.exp(-((x-rng.uniform(-.5,.5))**2+(y-rng.uniform(-.5,.5))**2)/.4),
                         np.exp(-axis**2/.5), axis>=0, x*x+y*y<10][j].ravel()
                noise = rng.uniform(-EPS,EPS,25)
                for label, level in [('clip',rng.uniform(1.02,1.32)),('fault',rng.uniform(.55,.97))]:
                    scene = texture + shape*((level-a[12]@texture)/(a[12]@shape))
                    obs = np.rint(np.clip(a@scene+noise,0,1)/STEP)*STEP
                    assert (obs[12]==1)==(label=='clip')
                    obs[12] = 1
                    if observations:
                        if split == 'test':
                            yield path.name, j, label, obs
                        continue
                    ring = NEIGHBORS & (obs<1)
                    ref = scene.reshape(9,9)[2:7,2:7].clip(0,1).ravel()
                    row = dict(split=split, photo=path.name, feature=j, label=label,
                               psf=1-kernel@obs, lap=1-obs[[7,11,13,17]].mean(),
                               directional=1-min(obs[[7,17]].mean(),obs[[11,13]].mean()),
                               ring=int(ring.sum()))
                    for method in ('keep','delete'):
                        pred = restore(a,obs,method=='delete').reshape(9,9)[2:7,2:7].ravel()
                        row[method]=float(np.sum((pred[ring]-ref[ring])**2))
                    if split=='test':
                        usable = NEIGHBORS & (obs<1)
                        caps = obs[usable]+STEP/2+EPS
                        w = witness(a[usable],a[12],caps) if usable.any() else None
                        row['upper']=int(w is not None and caps@w<LIMIT-1e-7)
                        row['interval']=int(interval_test(a,obs))
                        assert row['interval']>=row['upper']
                        assert label=='fault' or row['interval']==0
                    yield row
            print(split,path.name,flush=True)


def main():
    records=list(cases())
    thresholds={m:max(r[m] for r in records if r['split']=='dev' and r['label']=='clip')
                for m in ('psf','lap','directional')}
    test=[r for r in records if r['split']=='test']
    assert len(test)==544
    for r in test:
        for m,t in thresholds.items():
            r[m+'_flag']=int(r[m]>t)
        r.update(all_keep=0,all_delete=1,oracle=int(r['label']=='fault'))
    fields=list(test[0])
    with (OUT/'optical_intervals.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    summary=dict(thresholds=thresholds,empty_rings=sum(r['ring']==0 for r in test),methods={})
    for method in ('all_keep','all_delete','oracle','psf_flag','lap_flag','directional_flag','upper','interval'):
        errors=[]
        for name in sorted({r['photo'] for r in test}):
            group=[r for r in test if r['photo']==name]
            errors.append(sum(r['delete' if r[method] else 'keep'] for r in group)/sum(r['ring'] for r in group))
        summary['methods'][method]=dict(tp=sum(r[method] for r in test if r['label']=='fault'),
                                       fp=sum(r[method] for r in test if r['label']=='clip'),
                                       mean_ring_mse=float(np.mean(errors)))
    out=json.dumps(summary,indent=2)
    (OUT/'optical_intervals.json').write_text(out+'\n')
    print(out)


if __name__=='__main__':
    main()
