"""Fit the geometric reference on exactly the same 51,376 lower envelopes."""
from optical_grid_audit import instrument, prepare, P, rows, np, write
from optical_caps import controls, limits, geometric
def run():
    _,S,_=prepare(instrument('ACS')[0])
    w,b,_=ctrl=controls(S)
    assert np.min(np.log(S)@w.T+b)>=-1e-10
    out=[]
    for name in ('test','extra'):
        for r in rows(P/(name+'_stars.csv')):
            h,_=limits(r)
            bound=geometric(h,ctrl)[0]
            out.append(dict(split=name,visit=r['visit'],x=r['x'],y=r['y'],saturated=r['saturated'],geom_S=bound))
    write('geometry_matched',out)
    write('geometry_calibration',[dict(index=i,offset=offset,**{'w'+str(j):x for j,x in enumerate(row)})
                                  for i,(row,offset) in enumerate(zip(w,b))])
    print('supports',len(b))
    for name in ('test','extra'):
        data=[r for r in out if r['split']==name and r['saturated']=='0']
        ref=[r for r in rows(P/'extension_science.csv') if r['split']==name]
        assert all(all(a[k]==b[k] for k in ('visit','x','y')) for a,b in zip(data,ref,strict=True))
        g=np.asarray([a['geom_S'] for a in data])
        print(name,len(g),np.isfinite(g).sum())
        for key in ['lp','hi','bank','observed']:
            v=np.asarray([float(t[key]) for t in ref])
            print(key,'median ratio',np.exp(np.median(np.log(v/g))),'above',sum(v>g*(1+1e-5)))
if __name__=='__main__':run()
