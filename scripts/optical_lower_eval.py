"""New comparisons on previously studied fields, without fitting any thresholds."""
from optical_m45 import read,OUT,LEVELS,save,np,json,csv
from optical_ccd import load,median
from optical_lower import bounds,D
from pathlib import Path
results=[]
cases=[]
def run(group,label,lo,hi,q,s,rows=None):
    res=bounds(lo,hi,s)
    flag={k:q>v+1e-8 for k,v in res.items() if k!='conflicts'}
    good=np.isfinite(res['base'])
    out=dict(group=group,label=label,n=len(q),finite=int(sum(good)))
    for k in ['base','pair','lower','robust']:
        out[k]=int(sum(flag[k]))
        if k in ['lower','robust']:
            ok=~np.isnan(res[k])
            out[k+'_failed']=int(sum(~ok))
            out[k+'_lost']=int(sum(~ok&flag['base']))
            out[k+'_extra']=int(sum(flag[k]&~flag['base']))
            out[k+'_tighter']=int(sum(res[k]<res['base']-1e-8))
    if rows is not None:
        assert np.array_equal(flag['base'],[int(r['envelope']) for r in rows])
        for t in np.where((flag['base']!=flag['pair'])|(flag['lower']!=flag['base'])|
                          (res['conflicts']>0)|(flag['robust']!=flag['base']))[0]:
            row=rows[t]
            cases.append(dict(group=group,label=label,frame=row['frame'],y=row['y'],x=row['x'],
                q=q[t],pair=res['pair'][t],base=res['base'][t],lower=res['lower'][t],
                robust=res['robust'][t],conflicts=res['conflicts'][t],dark1=row.get('dark1',''),
                dark2=row.get('dark2',''),min_ref=row.get('min_ref','')))
    results.append(out)
    return flag,res

def patch(a,rows,step):
    y,x=np.array([[int(r['y']),int(r['x'])] for r in rows]).T
    return np.stack([a[y+i*step,x+j*step] for i,j in D],1),a[y,x]

def camera():
    base=Path('data/ccd')
    c=json.loads((OUT/'optical_ccd.json').read_text())
    b=median([base/x for x in c['bias']])
    with (OUT/'optical_ccd_sites.csv').open() as f:rows=list(csv.DictReader(f))
    for r in c['results']:
        if r['group']!='all_hot':continue
        a=load(base/(r['frame']+'.npy'))
        for g in ['all_hot','star','sky_control']:
            block=[z for z in rows if z['frame']==r['frame'] and z['group']==g]
            raw,_=patch(a,block,1)
            y=raw-patch(b,block,1)[0]
            e=5*np.sqrt(15**2+np.maximum(y,0)/1.5)+.5
            run(r['frame'].split('-')[-2],g,np.maximum(y-e,0),np.where(raw==65535,np.inf,np.maximum(1,y+e)),
                np.array([float(z['lower']) for z in block]),r['sigma_quantiles'][0],block)
    m=json.loads((OUT/'optical_m45.json').read_text())
    with (OUT/'optical_m45_sites.csv').open() as f:rows=list(csv.DictReader(f))
    for r in m['frames']:
        a=read(r['frame'])
        for star in [False,True]:
            block=[z for z in rows if int(z['frame'])==r['frame'] and (int(z['star'])>=0)==star]
            if not block:continue
            phase=np.array([int(z['phase']) for z in block])
            y,center=patch(a,block,2)
            e=5*np.array(r['noise'])[phase,None]
            run('M45-'+str(r['frame']),'star' if star else 'fixed',np.maximum(y-e,0),
                np.where(y==np.array(LEVELS)[phase,None],np.inf,y+e),center-e[:,0],m['sigma'],block)
    save('optical_lower_cases',cases)
    save('optical_lower_camera',results)

def simulate():
    rng=np.random.default_rng(82107)
    for s in [.57,.95,1.5,2.1]:
        n=4000
        loc=rng.uniform(-2,2,(n,2,2))
        width=s*rng.uniform(1,1.15,(n,2))
        ratio=rng.uniform(.1,.9,n)
        weights=np.c_[ratio,1-ratio]
        # Normalize each pair to a given central signal by specifying its
        # center fractions. Noise is uniform in the indicated range.
        f=np.sum(weights[:,None,:]*np.exp((D@loc.transpose(0,2,1)-
            (D*D).sum(1)[None,:,None]/2)/width[:,None,:]**2),axis=2)
        z=rng.uniform(-1,1,f.shape)
        for lbl,level in [('overwrite',rng.uniform(.55,.999,n)),('optical',rng.uniform(1.02,1.25,n))]:
            truth=level[:,None]*f
            for delta in [0,.001,.015]:
                step=1/4095
                y=np.rint(np.clip(truth+delta*z,0,1)/step)*step
                e=delta+step/2
                flags,res=run(str(s)+'_'+str(delta),lbl,np.maximum(y-e,0),
                    np.where(y==1,np.inf,y+e),np.full(n,1-e),s)
                assert not res['conflicts'].any()
                assert np.all(res['lower']>=level-1e-8)
                if lbl=='optical':assert not flags['lower'].any()
    save('optical_lower_sim',results)
if __name__=='__main__':
    camera()
    results.clear()
    simulate()
