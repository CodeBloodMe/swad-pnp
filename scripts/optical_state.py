"""Exploratory shared-state restriction, primal diagnostic and timing on frozen stars."""
from optical_caps import P, rows, write, limits, Model, np, json, load, perf_counter, controls, geometric
from optical_response_minimax import COORD
from itertools import product
import platform, sys, scipy
from pathlib import Path

def main():
    t0=perf_counter()
    A=load('SM4')
    patches=np.stack([A[:,:,50+y+4*COORD[:,0],50+x+4*COORD[:,1]] for y,x in product(range(-6,7),repeat=2)],2).astype(float)
    v=patches[:,:,:,1:]/patches[:,:,:,:1]
    assert v.min()>0
    shared=[Model(m.reshape(-1,8)) for m in v]
    pooled=Model(v.reshape(-1,8))
    ctrl=controls(pooled.v)
    stars=rows(P/'test_stars.csv')
    b=rows(P/'test_bounds.csv')
    seen=set()
    data=[]
    times=[]
    for t,r in zip(stars,b,strict=True):
        pair=t['visit'],t['saturated']
        if pair in seen:continue
        seen.add(pair)
        h,l=limits(t)
        start=perf_counter()
        geo,_=geometric(h,ctrl)
        mid=perf_counter()
        u,p=pooled.upper(h)
        mid2=perf_counter()
        same=max(group.upper(h)[0] for group in shared)
        mid3=perf_counter()
        # A fixed detector node and a shared focus are more restrictive than a
        # shared focus alone. This node is a diagnostic, not a fitted position.
        local=max(Model(m[36]).upper(h)[0] for m in v)
        assert local<=same*(1+1e-6) and same<=u*(1+1e-6) and u<=float(r['u'])*(1+1e-6)
        data.append(dict(visit=pair[0],sat=pair[1],x=r['x'],y=r['y'],all=r['u'],sm4=u,shared=same,
                         node36=local,reference=t['prediction'],guard=same*np.exp(.025)))
        times.append(dict(visit=pair[0],sat=pair[1],geometric_ms=1000*(mid-start),pooled_ms=1000*(mid2-mid),
                          shared_ms=1000*(mid3-mid2)))
    write('state',data)
    write('timings',times)
    print(platform.platform(),scipy.__version__,len(data),np.median([t['shared']/t['sm4'] for t in data]),
          max(1-t['shared']/t['sm4'] for t in data),sum(t['shared']<.99999*t['sm4'] for t in data))
    for key in ['geometric_ms','pooled_ms','shared_ms']:
        print(key,np.percentile([t[key] for t in times],[50,95]))
    print('sec',perf_counter()-t0)
if __name__=='__main__':main()
