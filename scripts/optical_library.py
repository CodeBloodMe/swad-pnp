"""Check an empirical optical response grid for compatibility with local inequalities."""
from optical_redundancy import D,F,R2,W,np,save,out,ceilings,json
from optical_external_fetch import hst,check_hst
from astropy.io import fits
def load_grid():
    check_hst()
    # Read only the declared primary array. The archive has an extra trailing block.
    with hst.open('rb') as file:
        h=fits.Header.fromfile(file)
        assert file.tell()==2880 and (h['NAXIS1'],h['NAXIS2'],h['NAXIS3'],h['BITPIX'])==(101,101,56,-32)
        assert (h['NXPSFs'],h['NYPSFs'],h['BSCALE'],h['BZERO'])==(7,8,1,0)
        a=np.fromfile(file,dtype='>f4',count=56*101*101).reshape(56,101,101).astype(float)
    assert np.all(a.reshape(56,-1).argmax(1)==5100)
    return a
def psd(v,rho):
    # Normalize the three diagonals to one before checking all principal minors.
    u=np.log(v)+rho[:,None]*R2
    i,j,k,d,e=F.T
    c=np.exp(-.5*(u[:,i]+u[:,j]))
    x=np.exp(u[:,d]-.5*(u[:,i]+u[:,k]))
    y=np.exp(u[:,e]-.5*(u[:,j]+u[:,k]))
    det=1+2*c*x*y-c*c-x*x-y*y
    return np.all((x<=1)&(y<=1)&(c<=1)&(det>=0),axis=1)
def required(v):
    base=np.maximum(0,((-np.log(v)@W.T)/(W@R2)).max(1))
    lo=base.copy()
    hi=base+10.
    assert psd(v,hi).all()
    for _ in range(42):
        z=(lo+hi)/2
        ok=psd(v,z)
        lo=np.where(ok,lo,z)
        hi=np.where(ok,z,hi)
    return base,hi
def main():
    a=load_grid()
    coords=np.vstack([[0,0],D])
    rows=[]
    for j in range(len(a)):
        for y in range(-2,2):
            for x in range(-2,2):
                sample=a[j,50+y+4*coords[:,0],50+x+4*coords[:,1]]
                rows.append((j,y,x,sample))
    v=np.array([r[3] for r in rows])
    ix=np.array([r[0] for r in rows])
    keep=(v>0).all(1)&np.isfinite(v).all(1)
    print('core range',v.min(),v.max(),'valid',keep.sum(),flush=True)
    assert keep.any()
    v=v[keep,1:]/v[keep,:1]
    train=ix[keep]%2==0
    upper,joint=required(v)
    rr={}
    for method,req in [('upper',upper),('joint',joint)]:
        rho=max(req[train])+1e-9
        lift=v*np.exp(rho*R2)
        b,t=ceilings(lift,lift)
        record=dict(precision=rho,width=(2*rho)**-.5)
        for split,mask in [('train',train),('test',~train)]:
            failed=mask&(req>rho+1e-10)
            record[split]=dict(stamps=int(mask.sum()),failures=int(failed.sum()),
                positions=int(len(np.unique(ix[keep][failed]))),upper_flags=int(sum(mask&(b<1-1e-8))),
                two_flags=int(sum(mask&(t[:,2]<1-1e-8))),two_skips=int(sum(mask&np.isnan(t[:,2]))))
        rr[method]=record
    # Linear combinations of compatible empirical templates must pass the tests.
    rng=np.random.default_rng(7819)
    g=v[train]
    combos=rng.dirichlet(np.ones(5),2000)
    mixed=(g[rng.integers(0,len(g),size=combos.shape)]*combos[:,:,None]).sum(1)
    r=rr['joint']['precision']
    assert psd(mixed,np.full(len(mixed),r)).all()
    assert np.all((-np.log(mixed)@W.T)/(W@R2)<=r+1e-9)
    print(rr)
    reqs=iter(zip(upper,joint))
    measurements=[]
    for (j,y,x,sample),positive in zip(rows,keep):
        v1,v2=next(reqs) if positive else ('','')
        measurements.append(dict(position=j,grid_y=j//7,grid_x=j%7,dy4=y,dx4=x,
            split='test' if j%2 else 'train',minimum=sample.min(),center=sample[0],upper=v1,joint=v2))
    save('library',measurements)
    (out/'optical_library_summary.json').write_text(json.dumps(rr,indent=2))
if __name__=='__main__':main()
