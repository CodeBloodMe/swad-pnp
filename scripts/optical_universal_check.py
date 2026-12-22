"""Independent dual check, then apply the frozen banks to the additional ACS tiles."""
from optical_response_minimax import np,I,load,library,save,W,R2,Path,csv
from optical_response_witness import out

def read(tag):
    with (out/('optical_universal_'+tag+'.csv')).open() as f:
        return list(csv.DictReader(f))

def verify():
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    dual=read('dual')
    rows=read('bank')
    assert len(rows)==510
    banks={}
    report=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,t=library(A,off)
        weights=[]
        keys=set()
        for r in rows:
            if r['model']!=name:continue
            drop=tuple(int(i) for i in r['drop'].split('-') if i)
            assert len(drop)==int(r['k']) and drop not in keys
            keys.add(drop)
            good=np.delete(np.arange(8),drop)
            piv=[d for d in dual if d['model']==name and d['index']==r['index'] and d['k']==r['k']]
            w=np.array([float(r['w'+str(j)]) for j in range(8)])
            assert (w>=0).all() and (w[list(drop)]==0).all()
            weights.append(w)
            profiles=v[[int(d['row']) for d in piv]]
            p,q=np.array([[float(d[k]) for d in piv] for k in ['p','q']])
            assert min(p.min(),q.min())>=0 and abs(p.sum()-1)+abs(q.sum()-1)<1e-10
            lower=np.min((q@profiles)[good]/(p@profiles)[good])
            f=v@w
            assert f.min()>=1 and abs(lower-float(r['lower']))<1e-7
            assert abs(f.max()-lower)<=2e-6*lower
            report.append(dict(model=name,k=r['k'],drop=r['drop'],min_value=f.min(),
                               upper=f.max(),lower=lower,gap=(f.max()-lower)/lower))
        assert len(keys)==255
        banks[name]=np.stack(weights)
    save('universal_verification',report)
    print('max gap',max(r['gap'] for r in report))
    return banks

def main():
    banks=verify()
    files=sorted(Path('data/acs/site_transfer').glob('*.npy'))
    assert len(files)==16
    rows=[]
    supports=W[:,R2>2].sum(1)==0
    for path in files:
        raw=np.load(path,allow_pickle=False)
        y=raw[:,3]>0
        a=raw[:,4:]
        err=5*np.sqrt(abs(a)+25)
        q=np.maximum(0,a[:,0]-err[:,0])
        h=np.maximum(1,a[:,1:]+err[:,1:])[:,I]
        u=np.exp(((np.log(h)+R2[I]/(2*.66688**2))@W[supports][:,I].T).min(1))
        flags={'eight':q>u}
        for name,bank in banks.items():
            z=np.concatenate([(h[i:i+2048]@bank.T).min(1) for i in range(0,len(h),2048)])
            flags[name]=q>z
            flags[name+'_guard']=q>z*np.exp(.025)
        for rule,z in flags.items():
            field,j=path.stem.rsplit('_',1)
            rows.append(dict(field=field,frame=j,rule=rule,cr=y.sum(),hit=(y&z).sum(),
                             other=(~y).sum(),warn=(~y&z).sum(),gain=(y&z&~flags['eight']).sum(),
                             loss=(y&~z&flags['eight']).sum()))
    save('universal_science',rows)
    for name in flags:
        print(name,[int(sum(r[k] for r in rows if r['rule']==name)) for k in ('hit','warn','gain','loss')])

if __name__=='__main__':main()
