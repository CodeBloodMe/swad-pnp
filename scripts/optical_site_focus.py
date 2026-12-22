"""ACS/WFC SM4 focus libraries. Never use odd positions to set the calibration."""
from optical_site import np,D,R2,W,prepare,costs,save,rejected_groups
from pathlib import Path
from astropy.io import fits
import hashlib,subprocess

digests={'F606W':'d6bfca5cf3b06000c5312b40f57c023da46830d8aa71f8b6ca21479628c6c74f',
         'F814W':'07cca7fb606aee1f1a98ae4610162b5f4a3e9098dca2bbf7429f8c9d3bc7669c'}
url='https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/data-analysis/psf/_documents/'
def read(band):
    path=Path('data/response')/('STDPBF_ACSWFC_'+band+'_SM4.fits')
    if not path.exists():
        subprocess.run(['curl.exe','-fsSL','--max-time','300','--retry','2',url+path.name,'-o',str(path)],check=True)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digests[band]
    with path.open('rb') as f:
        h=fits.Header.fromfile(f)
        assert [h['NAXIS'+str(i)] for i in range(1,4)]==[101,101,90]
        assert h['BITPIX']==-32 and h['BSCALE']==1 and h['BZERO']==0
        nf=h['NAXIS4']
        data=np.fromfile(f,dtype='>f4',count=nf*90*101**2).reshape(nf,90,101,101)
    C=np.vstack([[0,0],D])
    values=np.stack([data[:,:,50+y+4*C[:,0],50+x+4*C[:,1]] for y in range(-2,2)
                      for x in range(-2,2)],axis=2).astype(float)
    f,p,t=np.indices(values.shape[:3])
    keep=(values>0).all(-1)&np.isfinite(values).all(-1)
    print(band,nf,keep.sum(),keep.size,'even',keep[:,::2].sum(),flush=True)
    v=values[keep]
    return v[:,1:]/v[:,:1],f[keep],p[keep],t[keep]

def calibrate(v):
    deficit=-np.log(v)@W.T
    support=deficit.max(0)
    lo=max(support/(W@R2))
    def bad(a,rho):
        M=a*np.exp(rho*R2)
        return rejected_groups(M,M,1.,True).any(1)
    # Monotone PSD checks. Keep all rows failing the last validated lower bound.
    sub=v[bad(v,lo)]
    high=lo+1
    assert not bad(sub,high).any()
    for _ in range(23):
        if not len(sub):
            high=lo
            break
        mid=(lo+high)/2
        fail=bad(sub,mid)
        if fail.any():
            sub=sub[fail]
            lo=mid
        else:high=mid
    rho=high+1e-8
    assert not bad(v,rho).any()
    return rho,support

def run():
    rows=[]
    for band in digests:
        data,foc,pos,phase=read(band)
        train=pos%2==0
        rho,support=calibrate(data[train])
        print('width',band,(2*rho)**-.5,flush=True)
        for label,prec in [('transfer',.5/.66688**2),('even',rho)]:
            for focus in np.unique(foc):
                ix=(~train)&(foc==focus)
                if not ix.any():continue
                v=data[ix]
                h=v*np.exp(prec*R2)
                u,s=prepare(h,h)
                zero=costs(h,h,0,s)
                ask=costs(h,h,np.minimum(1,u),s)
                near=costs(h,h,np.maximum(0,u-1e-6),s)
                # An additional control uses the maximum deficit for each
                # geometric support over all even positions and focus indices.
                shaped=np.exp((np.log(v)@W.T+support).min(1))
                for name,a in [('U',u),('support',shaped)]:
                    rows.append(dict(band=band,setting=label,focus=focus,width=(2*prec)**-.5,
                             n=len(v),rule=name,skip=0,below=(a<1-1e-9).sum(),
                             tighter=(a<u-1e-6).sum(),median=np.median(a-1)))
                for k in [3,4]:
                    for m,tag in enumerate('TBC'):
                        passed=zero[:,m]<=k
                        rows.append(dict(band=band,setting=label,focus=focus,width=(2*prec)**-.5,
                           n=len(v),rule=tag+str(k),skip=(~passed).sum(),
                           below=(passed&((u<1-1e-9)|(ask[:,m]>k))).sum(),
                           tighter=(passed&(near[:,m]>k)).sum(),median=''))
            for rule in ['U','T4','B4','C4','support']:
                r=[z for z in rows if z['band']==band and z['setting']==label and z['rule']==rule]
                print(band,label,rule,[int(sum(t[k] for t in r)) for k in ('n','skip','below','tighter')],flush=True)
        save('site_focus',rows)

if __name__=='__main__':
    run()
