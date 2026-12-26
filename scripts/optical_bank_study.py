"""Select directions on calibration-star caps and even nodes only. No test-pixel tuning."""
from optical_spatial import *
from optical_caps import perf_counter
from pathlib import Path

def norm(v,w):
    return np.minimum.reduce([(t@w.T).min(0) for t in np.array_split(v,160)])

def train():
    v=cube('F606W')[:,::2].reshape(-1,8)
    model=Model(v)
    cert=[]
    for r in rows(P/'cal_stars.csv'):
        h,_=limits(r)
        u,p=model.upper(h)
        cert.append(p)
    (P/'direction_train.json').write_text(json.dumps(cert,separators=(',',':'))+'\n')
    w=np.unique([p['w'] for p in cert],axis=0)
    print('learned directions',len(w),flush=True)
    return w

def val(w,h):
    good=np.isfinite(h)
    return (w[:,~good].sum(1)==0),w[:,good]@h[good]

def score(w,h):
    use,y=val(w,h)
    return y[use].min(initial=np.inf)

def transfer(w):
    result=[]
    for band in ['F606W','F435W','F814W']:
        a=cube(band)
        even,odd=[a[:,i::2].reshape(-1,8) for i in [0,1]]
        filt=w*((1+1e-10)/norm(even,w))[:,None]
        z=norm(odd,filt)
        u=np.hstack([(t@filt.T).min(1) for t in np.array_split(odd,160)])
        assert np.isclose(u.min(),z.min())
        result.append(dict(band=band,n=len(u),filters=len(w),miss=int((u<1-1e-9).sum()),worst=u.min(),bad_rays=(z<1-1e-9).sum()))
        print(result[-1],flush=True)
        if band=='F606W':
            _,idx=missed(a)
            write('direction_old',[dict(id=i,lower=u[i]) for i in idx])
            data=[]
            for r,b in zip(rows(P/'test_stars.csv'),rows(P/'test_bounds.csv'),strict=True):
                h,_=limits(r)
                pred=score(filt,h)
                data.append(dict(visit=r['visit'],x=r['x'],y=r['y'],sat=r['saturated'],bank=pred,full=b['u'],geo=b['geo'],obs=r['observed']))
            for sat in ['0','1']:
                t=[v for v in data if v['sat']==sat]
                print('camera',sat,np.median([r['bank']/float(r['geo']) for r in t]),sum(r['bank']<float(r['obs']) for r in t),sum(np.isinf(r['bank']) for r in t))
            write('direction_camera',data)
    write('direction_transfer',result)
if __name__=='__main__':transfer(train())
