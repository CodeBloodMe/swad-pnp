"""Post hoc check using mask geometry and repeat peaks, without changing any score."""
from optical_lco import *
from collections import Counter
def counts():
    rows=list(csv.DictReader((out/'optical_lco.csv').open()))
    case=list(csv.DictReader((out/'optical_lco_cases.csv').open()))
    report=[]
    for name,info in choose().items():
        with fits.open(dest/Path(info.filename).name) as f:
            A=[np.array(h.data,dtype='f') for h in f[1:4]]
            peaks=[]
            for j,a in enumerate(A):
                b=float(np.nanmedian(a))
                peaks.append((a>b+5*np.sqrt(abs(b)+f[j+1].header['RDNOISE']**2))&
                     (a==maximum_filter(a,3))&minimum_filter(np.isfinite(a),5,mode='constant',cval=0))
            for i,a in enumerate(A):
                ref=next(r for r in rows if r['seq']==name and int(r['plane'])==i and r['scale']=='0.8' and r['k']=='5' and r['method']=='lacosmic')
                ok=peaks[i]&(f[i+9].data==0)
                cr=f[i+6].data>0
                other=ok&~cr
                assert other.sum()==int(ref['other']) and (ok&cr).sum()==int(ref['cr'])
                same=other.copy()
                for j in range(3):
                    if i!=j:same &= maximum_filter(peaks[j],3)
                y,x=np.where(ok&cr)
                n=sum(cr[y+dy,x+dx].astype(int) for dy,dx in D)
                lost={(int(r['y']),int(r['x'])) for r in case if r['label']=='cr' and r['seq']==name and int(r['plane'])==i and r['k']=='5' and r['scale']=='0.8' and float(r['q'])>float(r['base'])+1e-8 and np.isnan(float(r['robust']))}
                z=np.array([(int(yy),int(xx)) in lost for yy,xx in zip(y,x)])
                assert z.sum()==len(lost)
                lac=int(ref['other_flags'])
                report.append(dict(seq=name,plane=i,cr=len(y),lost=int(z.sum()),multi=int(sum(n>=2)),
                    multi_lost=int(sum(z&(n>=2))),other=int(other.sum()),lac= lac,
                    two_repeats=int(same.sum()),min_lac_repeats=max(0,lac+int(same.sum())-int(other.sum()))))
    save(out/'optical_lco_audit.csv',report)
    for group in ['0m4','2m0','']:
        print(group,{k:sum(r[k] for r in report if group in r['seq']) for k in list(report[0])[2:]})
if __name__=='__main__':counts()

