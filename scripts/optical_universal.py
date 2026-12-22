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

def load(era):
    path=Path('data/response')/('STDPBF_ACSWFC_F606W_'+era+'.fits')
    if not path.exists():
        subprocess.run(['curl.exe','-fsSL','--max-time','360','--retry','2',url+path.name,'-o',str(path)],check=True)
    checksum=digests['F606W'] if era=='SM4' else '8250789ebcc5a2718e39b4fa31bfa2f64a9419db9748b8b484a811848540bf99'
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
        total_pred=np.full(len(test),np.inf)
        with open('phase4_final/optical_response_bank.csv') as f:old=list(csv.DictReader(f))
        with open('phase4_final/optical_response_dual.csv') as f:previous=list(csv.DictReader(f))
        for k in range(8):
            bank=[]
            for i,g in enumerate(combinations(range(8),k)):
                if k in [0,4]:
                    row,=[a for a in old if a['model']==name and int(a['k'])==k and int(a['index'])==i]
                    assert row['drop']=='-'.join(map(str,g))
                    weights.append({**row,'upper':float(row['upper']),'lower':float(row['lower'])})
                    witness.extend(a for a in previous if a['model']==name and int(a['k'])==k and int(a['index'])==i)
                    bank.append(np.array([float(row['w'+str(j)]) for j in range(8)]))
                    continue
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
            total_pred=np.minimum(total_pred,pred)
            for e in [0,.025]:
                a=pred*np.exp(e)
                rec=dict(model=name,k=k,log_error=e,train=len(v),test=len(test),
                         ratio=bound*np.exp(2*e),lower=lower*np.exp(2*e),below=(a<1-1e-9).sum(),
                         worst=a.min(),median=np.median(a-1),max_excess=a.max()-1)
                if not e: print(name,k,bound,flush=True)
                checks.append(rec)
        for e in [0,.025]:
            a=total_pred*np.exp(e)
            checks.append(dict(model=name,k='all',log_error=e,train=len(v),test=len(test),
                                ratio='',lower='',below=(a<1-1e-9).sum(),worst=a.min(),
                                median=np.median(a-1),max_excess=a.max()-1))
            print(checks[-1],flush=True)
    save('universal_bank',weights)
    save('universal_dual',witness)
    save('universal_checks',checks)


if __name__=='__main__':
    calibrate()
