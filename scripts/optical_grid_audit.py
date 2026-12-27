"""Locked ACS full-grid and WFC3 tests. See fields/GRID_PROTOCOL.md."""
from optical_guard_cost import P,Model,rows,write,limits,cube,dihedral,floors,norm,rays,np,json
from optical_response_minimax import COORD
from astropy.io import fits
from pathlib import Path
import itertools,hashlib,sys,gzip,subprocess
from fractions import Fraction
BANDS='F275W F336W F438W F555W F775W F814W F225W F390W F467M F850L'.split()
BASE='https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/data-analysis/psf/_documents/'
DIR=Path('data/response')
TOL=1e-8

def instrument(band):
    if band=='ACS':
        return cube('F606W'),'ACS F606W pre/post as in optical_response_minimax.py'
    path=DIR/('PSFSTD_WFC3UV_'+band+'.fits')
    if not path.exists() and '--download' in sys.argv:
        DIR.mkdir(exist_ok=True,parents=True)
        subprocess.run(['curl','-fsSL','--retry','2',BASE+path.name,'-o',str(path)],check=True)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open('rb') as f:
        h=fits.Header.fromfile(f)
        assert (h['NAXIS1'],h['NAXIS2'],h['NAXIS3'],h['BITPIX'])==(101,101,56,-32)
        assert h.get('BSCALE',1)==1 and h.get('BZERO',0)==0
        assert h['NXPSFs']==7 and h['NYPSFs']==8
        a=np.fromfile(f,dtype='>f4',count=56*101*101).reshape(56,101,101).astype(float)
    z=np.stack([a[:,50+y+4*COORD[:,0],50+x+4*COORD[:,1]]
        for y,x in itertools.product(range(-6,7),repeat=2)],1)
    good=(np.isfinite(z)&(z>0)).all(2)
    z[~good]=np.nan
    return (z[:,:,1:]/z[:,:,:1])[None],digest

def prepare(a):
    train=a[:,::2]
    assert np.isfinite(train).all(3).any(1).all()
    floor=np.nanmin(train,1).reshape(-1,8)
    S=dihedral(floor)
    X=a[:,1::2].reshape(-1,8)
    v=train.reshape(-1,8)
    return v[np.isfinite(v).all(1)],S,X

def classify(S,X,valid):
    # Per offset, recursively bisect the most variable log coordinate.
    model=Model(S)
    proof=[]
    def walk(ids):
        h=X[ids].min(0)
        value,p=model.upper(h)
        mass=sum(p['masses'])
        if mass>=1 or len(ids)==1:
            proof.append([ids.tolist(),p['ids'],p['masses'],p['w'] if mass<1 else []])
            return
        y=X[ids]
        i=(y.max(0)/h).argmax()
        sub=ids[np.argsort(y[:,i],kind='stable')]
        walk(sub[:len(ids)//2])
        walk(sub[len(ids)//2:])
    for shift in range(169):
        ids=np.arange(shift,len(X),169)
        ids=ids[valid[ids]]
        if len(ids): walk(ids)
    return proof

def verify(proof,S,X,valid):
    labels=np.full(len(X),-1,int)
    fail=[]
    lower=1.
    # Certify signs for the actual binary64 inputs. Normalize a primal
    # witness by its exact mass, or a dual by its minimum response.
    exact = lambda row: tuple(Fraction.from_float(float(v)) for v in row)
    atoms_exact = [exact(v) for v in S]
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b,strict=True))
    for ids,atoms,masses,w in proof:
        assert ids and min(ids)>=0 and max(ids)<len(X)
        assert atoms and len(atoms)==len(masses) and min(atoms)>=0 and max(atoms)<len(S)
        assert (labels[ids]==-1).all() and len(set(ids))==len(ids)
        h=X[ids].min(0)
        p=np.asarray(masses)
        assert (p>=0).all() and np.max((p@S[atoms])/h)<=1+1e-10
        if p.sum()>=1:
            pm=exact(masses)
            total=sum(pm)
            cols=zip(*(atoms_exact[j] for j in atoms),strict=True)
            assert all(dot(pm,col)<=v*total for col,v in zip(cols,exact(h),strict=True))
            labels[ids]=0
        else:
            assert len(ids)==1 and len(w)==8 and min(w)>=0
            assert (S@w).min()>=1-1e-10
            upper=float(h@w)
            assert -1e-9<=upper/p.sum()-1<2e-7
            if upper<1-TOL:
                weights=exact(w)
                assert dot(weights,exact(h)) < (1-Fraction(1,10**8))*min(
                    dot(weights,v) for v in atoms_exact)
                labels[ids]=1
                fail.append((ids[0],float(p.sum()),upper))
            else: labels[ids]=2
            lower=min(lower,p.sum())
    assert ((labels!=-1)==valid).all()
    return labels,fail,lower

def evaluate(band,check):
    a,digest=instrument(band)
    v,S,X=prepare(a)
    valid=np.isfinite(X).all(1)
    fn=P/('grid_'+band+'.json.gz')
    if check:
        with gzip.open(fn,'rt') as f: proof=json.load(f)
    else:
        if fn.exists() and '--refresh' not in sys.argv:
            with gzip.open(fn,'rt') as f: proof=json.load(f)
        else:
            proof=classify(S,X,valid)
            fn.write_bytes(gzip.compress(json.dumps(proof,separators=(',',':')).encode(),mtime=0))
    labels,fail,lo=verify(proof,S,X,valid)
    w=rays()
    base=norm(v,w)
    scale=norm(S,w)
    assert np.all(scale<=base+1e-8)
    score=lambda z:np.concatenate([(part@z.T).min(1) for part in np.array_split(X,160)])
    raw=score(w/base[:,None])
    bank=score(w/scale[:,None])
    uniform=raw*(base/scale).max()
    from optical_caps import controls
    C,b,_=controls(S)
    geom=np.exp((np.log(X)@C.T+b).min(axis=1))
    assert (bank[valid]<=uniform[valid]*(1+1e-8)).all()
    assert (labels[bank<1-TOL]==1).all()
    assert (labels[geom<1-TOL]==1).all()
    row=dict(band=band,sha256=digest,training=len(v),n=int(valid.sum()),excluded=int((~valid).sum()),blocks=len(proof),
             lp=len(fail),unresolved=int((labels==2).sum()),lp_min_lower=lo,
             lp_min_upper=min([p[2] for p in fail],default=''),positions=len(set((i//169)%a[:,1::2].shape[1] for i,_,_ in fail)))
    for key,z in [('raw',raw),('bank',bank),('uniform',uniform),('geom',geom)]:
        row[key]=int((z<1-TOL).sum())
        row[key+'_min']=float(np.nanmin(z))
        row[key+'_median']=float(np.nanmedian(z))
        row[key+'_positions']=len(set((np.flatnonzero(z<1-TOL)//169)%a[:,1::2].shape[1]))
    row['bank_geom']=float(np.nanmedian(bank/geom))
    if band=='ACS':
        prev=rows(P/'guard_cost_failures.csv')
        assert {int(t['id']) for t in prev if float(t['value'])<1-TOL}==set(i for i,_,_ in fail)&{int(t['id']) for t in prev}
        assert row['n']==288990 and row['bank']==0
    print(band,'tested',row['n'],'excluded',row['excluded'],'blocks',len(proof),'LP',len(fail),'uncertain',row['unresolved'],'raw',row['raw'],'bank',row['bank'],'min',row['bank_min'],'med',row['bank_median'],flush=True)
    out=[dict(band=band,id=i,position=2*((i//169)%a[:,1::2].shape[1])+1,lower=p,upper=q,bank=bank[i]) for i,p,q in fail]
    return row,out

if __name__=='__main__':
    check='--check' in sys.argv
    names=[x for x in sys.argv[1:] if x in BANDS+['ACS']] or ['ACS']+BANDS
    records=[]; failed=[]
    for name in names:
        res,err=evaluate(name,check)
        records.append(res); failed.extend(err)
    if check:
        expected=[r for r in rows(P/'grid_failures.csv') if r['band'] in names]
        order=lambda r:(r['band'],int(r['id']))
        for r,saved in zip(sorted(failed,key=order),sorted(expected,key=order),strict=True):
            assert order(r)==order(saved) and int(saved['position'])==r['position']
            for k in ['lower','upper','bank']:
                assert np.isclose(r[k],float(saved[k]),rtol=1e-10,atol=0)
        old={r['band']:r for r in rows(P/'grid_summary.csv')}
        for r in records:
            for k,x in r.items():
                val=old[r['band']][k]
                assert str(x)==val or np.isclose(float(x),float(val),rtol=1e-8),(k,x,val)
    else:
        suffix='' if names==['ACS']+BANDS else '_'+names[0]
        write('grid_summary'+suffix,records)
        if failed: write('grid_failures'+suffix,failed)
