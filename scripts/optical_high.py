"""Fixed high-contrast protocol. Run after optical_high_fetch, M45 and Andor studies."""
from optical_m45 import read,IDS,LEVELS,OUT,P,np,json,save,maximum_filter
from optical_envelope import D,W,R2
from optical_ccd import load,median
from scipy.ndimage import minimum_filter
import zlib
from optical_conditional import endpoints
from pathlib import Path
eps=1e-8
axis=R2==1
two=(W>0).sum(1)==2
sym=two & (W.max(1)<.500001)
axial=sym & ((W@R2)<1.01)
groups={}
def assess(name,kind,u,q,overwrite,rho):
    if not len(q):return
    for start in range(0,len(q),2048):
        sl=slice(start,start+2048)
        caps=u[sl].astype(float)
        fin=np.isfinite(caps)
        costs=(np.log(np.where(fin,caps,1))+rho*R2)@W.T
        costs[(~fin)@(W.T>0)]=np.inf
        vals=np.stack([costs[:,t].min(1) for t in [axial,sym,two]]+[costs.min(1)],1)
        assert np.all(vals[:,:-1]+eps>=vals[:,1:])
        eligible=fin[:,axis].all(1)
        L=np.zeros(len(caps))
        L[eligible]=np.log(caps[eligible][:,axis].max(1)/caps[eligible].min(1))
        high=L>2*rho/3
        bound=np.maximum.reduce([np.zeros(len(L)),L/2-rho/3,L-rho])
        assert np.all(vals[eligible,0]-vals[eligible,3]<=bound[eligible]+eps)
        for st,t in [('low',eligible&~high),('high',high),('missing',~eligible)]:
            if not t.any():continue
            k=(name,kind,st)
            row=groups.setdefault(k,dict(frame=name,kind=kind,stratum=st,n=0,unsaturated=0))
            row['n']+=int(t.sum())
            v=vals[t]
            lower=np.log(np.maximum(q[sl][t],1e-12))
            simul=overwrite[sl][t]
            row['unsaturated']+=int((simul>0).sum())
            if st!='missing':
                bot,ax=endpoints(caps[t],rho)
                np.testing.assert_allclose(ax,v[:,0],atol=1e-9,rtol=0)
                assert np.all(bot<=v[:,3]+eps)
                if kind=='scene':
                    score=np.log(np.maximum(1e-12,simul))
                    active=simul>0
                else:
                    score=lower
                    active=np.ones(len(score),bool)
                for method,lb in [('conditional',bot),('uniform',ax-bound[t])]:
                    safe=active&((score<=lb+eps)|(score>ax+eps))
                    assert np.all((score[safe]>ax[safe]+eps)==(score[safe]>v[safe,3]+eps))
                    key=method+'_skip'
                    row[key]=row.get(key,0)+int(safe.sum())
            else:
                row['conditional_skip']=row['uniform_skip']=0
            for j,tag in enumerate(['axial','symmetric','two','full']):
                for key,flag in [('tighter',v[:,j]>v[:,3]+eps),('flags',lower>v[:,j]+eps),
                                 ('overwrite',np.log(np.maximum(simul,1e-12))>v[:,j]+eps)]:
                    label=tag+'_'+key
                    row[label]=row.get(label,0)+int(flag.sum())
def patches(a,y,x):
    return np.stack([a[y+i,x+j] for i,j in D],axis=1)

def run():
    refs=np.minimum.reduce([read(i) for i in IDS[:6]])
    mapped=refs>=10000
    hot=mapped.copy()
    hot[:16]=hot[-16:]=False
    hot[:,:16]=hot[:,-16:]=False
    rho=.5/json.loads((OUT/'optical_m45.json').read_text())['sigma']**2
    orientation=[]
    files=json.loads((OUT/'optical_high_sources.json').read_text())
    assert len(files)==6
    for h in files:
        assert h['INSTRUME']=='stellina-7ba7ce' and h['GAIN']=='200' and h['EXPOSURE']=='10000'
        name=h['file']
        p=P/name
        assert zlib.crc32(p.read_bytes())==h['crc32']
        a=np.fromfile(p,dtype='>i2',count=3072*2080,offset=2880).reshape(2080,3072).astype('i')+32768
        if h['BAYERPAT']=='RGGB':a=a[::-1,::-1]
        assert h['BAYERPAT'] in ('BGGR','RGGB')
        print(name,int((a[hot]>5000).sum()),int((np.roll(hot,71,1)&(a>5000)).sum()),flush=True)
        orientation.append(dict(frame=name,above5000=int((a[hot]>5000).sum()),shifted=int((np.roll(hot,71,1)&(a>5000)).sum())))
        for k,top in enumerate(LEVELS):
            sl=np.s_[k//2::2,k%2::2]
            b=a[sl].astype('f')
            assert b.max()<=top
            e=5*float(1.4826*np.median(abs(b-np.median(b))))
            cap=np.where(b==top,np.inf,b.astype(float)+e)
            # Exclude only the center from the cap minimum.
            small=minimum_filter(cap,footprint=np.arange(25).reshape(5,5)!=12)
            big=maximum_filter(cap,footprint=np.array([[0,1,0],[1,0,1],[0,1,0]]))
            selection=(big>np.exp(2*rho/3)*small)|(big==np.inf)
            selection &= ~maximum_filter(mapped[sl],5)
            selection[:8]=selection[-8:]=False
            selection[:,:8]=selection[:,-8:]=False
            for tag,mask in [('fixed',hot[sl]),('scene',selection)]:
                y,x=np.where(mask)
                q=b[y,x].astype(float)-e
                assess(name,tag,patches(cap,y,x),q,np.where(b[y,x]<top,top-e,0),rho)
        save('optical_high',list(groups.values()))
    (OUT/'optical_high_alignment.json').write_text(json.dumps(orientation,indent=2))
    andor()
def andor():
    info=json.loads((OUT/'optical_ccd.json').read_text())
    base=Path('data/ccd')
    b=median([base/p for p in info['bias']])
    for row in info['results']:
        if row['group']!='all_hot':continue
        name=row['frame']
        import csv
        with (OUT/'optical_ccd_sites.csv').open() as f:
            y,x=np.array([(int(r['y']),int(r['x'])) for r in csv.DictReader(f) if r['frame']==name and r['group']=='all_hot']).T
        raw=load(base/(name+'.npy'))
        obs=raw-b
        e=5*np.sqrt(15**2+np.maximum(obs,0)/1.5)+.5
        cap=np.where(raw==65535,np.inf,np.maximum(1,obs+e))
        assess(name,'dark',patches(cap,y,x),obs[y,x]-e[y,x],np.zeros(len(y)),.5/row['sigma_quantiles'][0]**2)
    save('optical_high',list(groups.values()))
if __name__=='__main__':run()


