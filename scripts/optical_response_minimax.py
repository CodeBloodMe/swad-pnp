"""Construct tight multiplicative certificates from measured ACS focus libraries."""
from optical_site import np,D,R2,W,save
from optical_site_focus import digests,url
from astropy.io import fits
from pathlib import Path
from itertools import combinations
from scipy.optimize import linprog
import hashlib,subprocess,csv

I=np.where(R2<=2)[0]
COORD=np.vstack([[0,0],D[I]])

checksums = {
    ('F435W','SM3'): '939177f192a6742cec4cafbff21f99ed43a0d3a9343b20e77d83c6d12a54e2d1',
    ('F435W','SM4'): 'f5d8c44befaa11fabbf6c941a54edc9961fa802fbaa173ff8d29d92300299764',
    ('F606W','SM3'): '8250789ebcc5a2718e39b4fa31bfa2f64a9419db9748b8b484a811848540bf99',
    ('F606W','SM4'): digests['F606W'],
    ('F814W','SM3'): '56d97ebfec5a3880a9197db56ca6cee2738dff1a940fd53504e370f4d4a672e6',
    ('F814W','SM4'): digests['F814W'],
}

def load(era,band='F606W'):
    checksum=checksums[band,era]
    path=Path('data/response')/f'STDPBF_ACSWFC_{band}_{era}.fits'
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists():
        subprocess.run(['curl.exe','-fsSL','--max-time','360','--retry','2',url+path.name,'-o',str(path)],check=True)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==checksum
    with path.open('rb') as f:
        h=fits.Header.fromfile(f)
        assert [h['NAXIS'+str(i)] for i in range(1,4)]==[101,101,90]
        assert h['BITPIX']==-32 and h['BSCALE']==1 and h['BZERO']==0
        n=h['NAXIS4']
        return np.fromfile(f,dtype='>f4',count=n*90*101**2).reshape(n,90,101,101)

def library(a,offsets):
    v=np.stack([a[:,:,50+y+4*COORD[:,0],50+x+4*COORD[:,1]]
                for y in offsets for x in offsets],axis=2).astype(float)
    parts=[]
    for p in [0,1]:
        z=v[:,p::2].reshape(-1,9)
        keep=(z[:,0]>0)&(z[:,1:]>=0).all(1)&np.isfinite(z).all(1)
        print('profiles',p,len(z),keep.sum(),flush=True)
        parts.append(np.ascontiguousarray(z[keep,1:]/z[keep,:1]))
    return parts


def design(V,drop):
    use=np.delete(np.arange(8),drop)
    v=np.ascontiguousarray(V[:,use])
    ids=np.unique(np.r_[v.argmin(0),v.argmax(0),v.sum(1).argmin(),v.sum(1).argmax()])
    # Add violated rows until the full finite dictionary passes. Dual weights
    # construct two explicit mixtures witnessing the reverse bound.
    for _ in range(120):
        s=v[ids]
        n,d=s.shape
        mat=np.vstack([np.column_stack([-s,np.zeros(n)]),np.column_stack([s,-np.ones(n)])])
        fit=linprog(np.r_[np.zeros(d),1.],A_ub=mat,b_ub=np.r_[-np.ones(n),np.zeros(n)],
                    method='highs',options={'primal_feasibility_tolerance':1e-9,
                                            'dual_feasibility_tolerance':1e-9})
        if not fit.success:raise ArithmeticError(fit.message)
        x=np.maximum(fit.x[:-1],0)
        z=v@x
        if z.min()>=1-2e-8 and z.max()<=fit.fun*(1+2e-8):break
        nxt=np.unique(np.r_[ids,z.argmin(),z.argmax()])
        assert len(nxt)>n
        ids=nxt
    else:raise ArithmeticError('constraint generation')
    w=np.zeros(8)
    w[use]=x*(1+1e-10)/z.min()
    p,q=np.maximum(-fit.ineqlin.marginals,0).reshape(2,n)
    p/=p.sum()
    q/=q.sum()
    ratio=np.min((q@s)/(p@s))
    high=z.max()*(1+1e-10)/z.min()
    assert abs(high-ratio)<2e-6*high
    return w,ratio,high,ids,p,q


def calibrate():
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    weights,witness,checks=[],[],[]
    for name,offsets in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,test=library(A,offsets)
        for k in [0,4]:
            bank=[]
            for i,g in enumerate(combinations(range(8),k)):
                w,lb,ub,ids,p,q=design(v,list(g))
                meta=dict(model=name,k=k,index=i,drop='-'.join(map(str,g)))
                weights.append(dict(**meta,lower=lb,upper=ub,**{'w'+str(j):b for j,b in enumerate(w)}))
                for j,r,t in zip(ids,p,q):
                    if r+t>0:witness.append(dict(**meta,row=j,p=r,q=t))
                bank.append(w)
            bank=np.stack(bank)
            bound=max(r['upper'] for r in weights[-len(bank):])
            lower=max(r['lower'] for r in weights[-len(bank):])
            pred=np.concatenate([(test[i:i+1024]@bank.T).min(1) for i in range(0,len(test),1024)])
            for e in [0,.025]:
                a=pred*np.exp(e)
                rec=dict(model=name,k=k,log_error=e,train=len(v),test=len(test),
                         ratio=bound*np.exp(2*e),lower=lower*np.exp(2*e),below=(a<1-1e-9).sum(),
                         worst=a.min(),median=np.median(a-1),max_excess=a.max()-1)
                print(rec,flush=True)
                checks.append(rec)
    save('response_bank',weights)
    save('response_dual',witness)
    save('response_checks',checks)


def score():
    with open('phase4_final/optical_response_bank.csv') as f:rows=list(csv.DictReader(f))
    data=[]
    files=sorted(Path('data/acs/site_transfer').glob('*.npy'))
    assert len(files)==16
    for path in files:
        raw=np.load(path,allow_pickle=False)
        assert set(raw[:,0])<=set(range(3,210,7))
        y=raw[:,3]>0
        a=raw[:,4:]
        err=5*np.sqrt(abs(a)+25)
        q=np.maximum(0,a[:,0]-err[:,0])
        h=np.maximum(1,a[:,1:]+err[:,1:])
        logq=np.log(np.maximum(q,1e-100))
        critical=np.concatenate([((logq[i:i+1024,None]-np.log(h[i:i+1024])@W.T)/(W@R2)).max(1)
                                for i in range(0,len(h),1024)])
        flags={'fixed':critical>.5/.66688**2,'wide_fixed':critical>.5/.8**2,
               'axial':q>h[:,R2==1].mean(1)}
        for model in ['core','wide']:
            for k in [0,4]:
                bank=np.array([[float(r['w'+str(j)]) for j in range(8)] for r in rows
                                if r['model']==model and int(r['k'])==k])
                ceiling=(h[:,I]@bank.T).min(1)
                for e in [0,.025]:
                    flags[model+str(k)+('_guard' if e else '')]=q>np.exp(e)*ceiling
        field,j=path.stem.rsplit('_',1)
        for rule,z in flags.items():
            data.append(dict(field=field,frame=j,rule=rule,n=len(y),cr=y.sum(),hit=(y&z).sum(),
                        other=(~y).sum(),warn=(~y&z).sum(),gain=(y&z&~flags['fixed']).sum(),
                        loss=(y&~z&flags['fixed']).sum()))
    save('response_science',data)
    for rule in flags:
        print(rule,[int(sum(r[k] for r in data if r['rule']==rule)) for k in
            ('cr','hit','other','warn','gain','loss')])

if __name__=='__main__':
    import sys
    if '--score' in sys.argv:score()
    else:calibrate()
