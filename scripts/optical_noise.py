"""One-sided simultaneous Poisson/read-noise bounds, fixed without using target amplitudes."""
from optical_robust import *
from math import erfc, sqrt
ALPHA=4*erfc(5/sqrt(2))
def lift(w):
    s=2.**(-np.arange(1,8))[:,None]/w.max(1)[None,:]
    q=-np.log1p(-s[:,:,None]*w)
    return s,q,np.log(s.size/ALPHA)
def evaluate(transform,z,read):
    s,q,t=transform
    # Every filter is counted before masking. Never use an unreadable coordinate.
    good=np.isfinite(z)
    ok=(q[0][:,~good]==0).all(1)
    vals=(q@np.where(good,z,0)+.5*read**2*(q*q).sum(-1)+t)/s
    return np.where(ok,np.maximum(0,vals.min(0)),np.inf)
def study(split,models,geo):
    data=[]
    for r in rows(P/(split+'_stars.csv')):
        h,_=limits(r)
        z=np.where(np.isfinite(h),[float(r['v'+str(j)]) for j in range(8)],np.nan)
        rn=float(r['read'])
        c=evaluate(lift(np.eye(8)),z,rn)
        out={k:r[k] for k in ('visit','field','x','y','saturated','observed','prediction','valid')}
        out.update(geo=geometric(h,geo)[0],geo_site=geometric(np.maximum(c,1e-30),geo)[0])
        for label,(w,transformed) in models.items():
            out[label+'_box']=score(w,h)
            out[label+'_site']=score(w,c)
            out[label+'_direct']=evaluate(transformed,z,rn).min()
        data.append(out)
    write(split+'_noise',data)
    summary=[]
    delta=json.loads((P/'reference_results.json').read_text())['radius']
    for sat in ['0','1']:
        part=[r for r in data if r['saturated']==sat]
        for field in sorted(set(r['field'] for r in part))+['pooled']:
            group=[r for r in part if field in ('pooled',r['field'])]
            get=lambda k:np.array([float(t[k]) for t in group])
            p,y=get('prediction'),get('observed')
            for key in list(data[0])[8:]:
                v=get(key)
                use=np.isfinite(v)
                ok=np.isfinite(p)&use
                median=lambda x:np.median(x) if len(x) else np.nan
                row=dict(sat=sat,field=field,method=key,n=len(v),finite=use.sum(),ref=ok.sum(),
                         below_obs=(v<y).sum() if sat=='0' else '',below_L=(v<p*np.exp(-delta)).sum(),
                         over_H=(use&(v>=p*np.exp(delta))).sum(),relative=median(v[ok]/p[ok]),
                         ratio=median(v[use]/get('geo')[use]),obs_ratio=median(v[use]/y[use]) if sat=='0' else '')
                summary.append(row)
                if field=='pooled':
                    print(split,sat,key,len(v),use.sum(),ok.sum(),row['below_obs'],row['below_L'],row['over_H'],round(row['relative'],4),round(row['ratio'],4),flush=True)
    write(split+'_noise_summary',summary)

def run():
    w=rays()
    a=cube('F606W')
    full=a.reshape(-1,8)
    geo=controls(full)
    models={}
    for key,v in [('pool',full),('safe',dihedral(floors(a[:,::2]))),('early',a[:18].reshape(-1,8)),('late',a[18:].reshape(-1,8))]:
        f=w*((1+1e-10)/norm(v,w))[:,None]
        models[key]=(f,lift(f))
    for split,era in [('test','late'),('extra','early')]:
        study(split,dict(pool=models['pool'],safe=models['safe'],era=models[era]),geo)
if __name__=='__main__':run()
