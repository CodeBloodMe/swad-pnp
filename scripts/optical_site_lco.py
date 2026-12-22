"""Locked individual-site experiment on unused LCO files."""
from optical_site import np,D,R2,decisions,save,ceilings_at
from optical_site_fetch import last
from optical_lco_fetch import dest,Path,fits,zlib,hashlib
from scipy.ndimage import maximum_filter,minimum_filter
import csv

def make_rows(key,info):
    path=dest/Path(info.filename).name
    content=path.read_bytes()
    assert zlib.crc32(content)==info.CRC
    sha=hashlib.sha256(content).hexdigest()
    del content
    rows=[]
    detail=[]
    with fits.open(path) as hd:
        assert len(hd)==12
        images=[np.asarray(h.data,dtype='f',order='C') for h in hd[1:4]]
        thresholds=[]
        for im,hdu in zip(images,hd[1:4]):
            sky=np.nanmedian(im)
            thresholds.append(float(sky)+5*np.sqrt(abs(float(sky))+hdu.header['RDNOISE']**2))
        peaks=[maximum_filter(a,3) for a in images]
        for j,a in enumerate(images):
            h=hd[j+1].header
            assert h['ORIGNAME']==hd[j+6].header['ORIGNAME']==hd[j+9].header['ORIGNAME']
            width=.8*h['L1FWHM']/h['PIXSCALE']/2.35482
            cap=min(h['MAXLIN'],h['SATURATE'])
            y,x=np.where((a==peaks[j])&(a>thresholds[j])&minimum_filter(np.isfinite(a),5,mode='constant',cval=0))
            raw=np.column_stack([a[y,x]]+[a[y+dy,x+dx] for dy,dx in D]).astype(float)
            z=np.minimum(raw,cap)
            e=5*np.sqrt(abs(z)+h['RDNOISE']**2)
            scale=np.exp(R2/(2*width**2))
            lo=np.maximum(z-e,0)
            hi=np.where(raw>=cap,np.inf,np.maximum(z+e,1.))
            L,H,q=lo[:,1:]*scale,hi[:,1:]*scale,lo[:,0]
            blocks=[decisions(L[i:i+1536],H[i:i+1536],q[i:i+1536]) for i in range(0,len(q),1536)]
            u,zero,ask=[np.concatenate(col) for col in zip(*blocks)]
            ignore=hd[j+9].data[y,x]
            cr=hd[j+6].data[y,x]>0
            repeat=(ignore&4)>0
            same=np.ones(len(y),bool)
            for i in range(3):
                if i!=j:
                    repeat &= peaks[i][y,x]>thresholds[i]
                    same &= images[i][y,x]==peaks[i][y,x]
            labels={'cr':cr&(ignore==0),'other':~cr&(ignore==0),'repeat':repeat}
            flags={'U':(q>u,np.zeros(len(y),bool))}
            for k in (3,4):
                for m,tag in enumerate('TBC'):
                    skip=zero[:,m]>k
                    flags[tag+str(k)]=(((q>u)|(ask[:,m]>k))&~skip,skip)
            for method,(flag,skip) in flags.items():
                row=dict(site=key,plane=j,exposure=h['ORIGNAME'],sha256=sha,width=width,n=len(y),method=method)
                for name,mask in labels.items():
                    for suf,v in [('',mask),('_flags',mask&flag),('_skip',mask&skip),
                                  ('_gain',mask&flag&(q<=u)),('_loss',mask&~flag&(q>u))]:
                        row[name+suf]=v.sum()
                rows.append(row)
            ids=np.flatnonzero(repeat & same & (raw.max(1)<cap) & (raw[:,0]>0))
            top=ids[np.argsort(-raw[ids,0],kind='stable')[:100]]
            if len(top):
                v=ceilings_at(L[top],H[top],4,20)
                for i,t in enumerate(top):
                    detail.append(dict(site=key,plane=j,y=y[t],x=x[t],center=raw[t,0],
                                 U=v[i,0],T4=v[i,1],B4=v[i,2],C4=v[i,3]))
            print(key,j,len(x),len(top),flush=True)
    return rows,detail

if __name__=='__main__':
    cache=dest/'site_check'
    cache.mkdir(exist_ok=True)
    allrows,details=[],[]
    for key,info in last().items():
        # Store only text score files for resumable evaluation.
        path=cache/(key+'.csv')
        other=cache/(key+'_ref.csv')
        if path.exists() and other.exists():
            with path.open() as f:allrows.extend(csv.DictReader(f))
            with other.open() as f:details.extend(csv.DictReader(f))
        else:
            rows,detail=make_rows(key,info)
            for target,data in [(path,rows),(other,detail)]:
                with target.open('w',newline='') as f:
                    if data:
                        w=csv.DictWriter(f,fieldnames=list(data[0]))
                        w.writeheader()
                        w.writerows(data)
            allrows.extend(rows)
            details.extend(detail)
    assert len(allrows)==231
    save('site_lco',allrows)
    save('site_peaks',details)
    for method in ['U','T3','B3','C3','T4','B4','C4']:
        g=[r for r in allrows if r['method']==method]
        print(method,[sum(int(r[k]) for r in g) for k in ('n','cr','cr_flags','cr_skip','cr_gain','cr_loss','other','other_flags','repeat','repeat_flags','repeat_skip')])
    print('withheld',len(details))
    for name in ['U','T4','B4','C4']:
        err=np.array([float(r[name])/float(r['center'])-1 for r in details])
        print(name,np.isnan(err).sum(),(err<0).sum(),np.nanmedian(err),
              sum(float(r[name])<float(r['U'])-1e-5*float(r['center']) for r in details))
