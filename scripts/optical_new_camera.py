"""Cross-exposure calibration for the four new 1 m LCO sequences."""
from optical_redundancy import D,R2,rules,np,out,save
from optical_external_fetch import new_fields,dest
from astropy.io import fits
from scipy.special import ndtr
from scipy.optimize import least_squares
from scipy.ndimage import maximum_filter,minimum_filter
import astroscrappy,hashlib,zlib,csv
def threshold(a,h,level=5):
    sky=float(np.nanmedian(a))
    return sky+level*np.sqrt(abs(sky)+h['RDNOISE']**2)
def fit_psf(a,h,name):
    cap=min(h['MAXLIN'],h['SATURATE'])
    y,x=np.where((a==maximum_filter(a,13))&(a>threshold(a,h,30))&(a<cap))
    coord=np.arange(-6,7)
    def line(t,s):return ndtr((coord-t+.5)/s)-ndtr((coord-t-.5)/s)
    estimates=[]
    trials=0
    for m in np.argsort(-a[y,x],kind='stable'):
        u,v=y[m],x[m]
        if min(u,v,a.shape[0]-1-u,a.shape[1]-1-v)<6:continue
        z=a[u-6:u+7,v-6:v+7].astype(float)
        if not np.isfinite(z).all() or z.max()>=cap:continue
        bg=np.median(z)
        amp=z[6,6]-bg
        if amp<=0 or (z>bg+.25*amp).sum()<5:continue
        trials+=1
        def resid(p):
            dy,dx,s,b,c=p
            psf=np.outer(line(dy,s),line(dx,s))
            return (b*psf/psf[6,6]+c-(z-bg)/amp).ravel()
        fit=least_squares(resid,[0,0,2,1,0],bounds=([-1,-1,.5,0,-2],[1,1,6,3,2]),max_nfev=60)
        err=np.sqrt(np.mean(fit.fun**2))
        if fit.success and err<.04 and .5<fit.x[2]<6:
            estimates.append(dict(site=name,y=u,x=v,width=fit.x[2],rms=err,plane=0,exposure=h['ORIGNAME']))
        if trials==300:break
    width=float(np.percentile([r['width'] for r in estimates],5)) if len(estimates)>=10 else h['L1FWHM']/h['PIXSCALE']/2.35482
    print(name,'tried',trials,'accepted',len(estimates),'floor reference',width,flush=True)
    return estimates,width,trials
def process(key,info):
    path=dest/info.filename.split('/')[-1]
    raw=path.read_bytes()
    assert zlib.crc32(raw)==info.CRC
    sha=hashlib.sha256(raw).hexdigest()
    del raw
    rows=[]
    with fits.open(path) as f:
        assert len(f)==12
        a=[np.array(f[j].data,dtype='f',order='C') for j in [1,2,3]]
        stars,s0,ntry=fit_psf(a[0],f[1].header,key)
        for j in (1,2):
            h=f[j+1].header
            assert h['ORIGNAME']==f[j+6].header['ORIGNAME']==f[j+9].header['ORIGNAME']
            assert h['ORIGNAME']!=f[1].header['ORIGNAME']
            im=a[j]
            cap=min(h['MAXLIN'],h['SATURATE'])
            read=h['RDNOISE']
            cand=(im==maximum_filter(im,3))&(im>threshold(im,h))&minimum_filter(np.isfinite(im),5,mode='constant',cval=0)
            y,x=np.where(cand)
            assert len(x)>=100
            raw=np.column_stack([im[y,x]]+[im[y+dy,x+dx] for dy,dx in D]).astype(float)
            z=np.minimum(raw,cap)
            e=5*np.sqrt(abs(z)+read*read)
            lo=np.maximum(z-e,0)
            hi=np.where(raw>=cap,np.inf,np.maximum(z+e,1))
            lac=astroscrappy.detect_cosmics(np.nan_to_num(im),gain=1.,satlevel=float(cap),readnoise=read)[0][y,x]
            otherframes=[i for i in range(3) if i!=j]
            repeat=np.logical_and.reduce([maximum_filter(a[i],3)[y,x]>threshold(a[i],f[i+1].header) for i in otherframes])
            for scale in [.8,.6,1.]:
                vals=rules(lo[:,1:],hi[:,1:],s0*scale)
                limits=np.column_stack([vals,np.mean(hi[:,1:][:,R2==1],axis=1),np.median(hi[:,1:],axis=1)])
                ratio=lo[:,:1]/limits
                order=np.argsort(-np.where(np.isnan(ratio),-np.inf,ratio),axis=0,kind='stable')
                # Mask membership has no role in either the ranking or candidate screen.
                ignore=f[9+j].data[y,x]
                cr=f[6+j].data[y,x]>0
                hit=cr&(ignore==0)
                blank=~cr&(ignore==0)
                src=repeat&((ignore&4)>0)
                base=ratio[:,0]>1
                labels=['upper','one','two','three','fallback','axial','median','lacosmic']
                for idx,method in enumerate(labels):
                    flag=lac if method=='lacosmic' else ratio[:,idx]>1
                    skip=np.zeros(len(x),bool) if method=='lacosmic' else np.isnan(ratio[:,idx])
                    row=dict(site=key,plane=j,frame=h['ORIGNAME'],sha256=sha,training=f[1].header['ORIGNAME'],
                             tried=ntry,fits=len(stars),width=s0,scale=scale,method=method,peaks=len(x),
                             cr=int(hit.sum()),other=int(blank.sum()),sources=int(src.sum()),saturated=int((src&(raw[:,0]>=h['SATURATE'])).sum()),
                             cr_flags=int((flag&hit).sum()),repeat_flags=int((flag&src).sum()),other_flags=int((flag&blank).sum()),
                             cr_new=int((flag&hit&~base).sum()),cr_lost=int((~flag&hit&base).sum()),cr_skip=int((skip&hit).sum()))
                    for n in (50,100):
                        for label,mask in [('hit',hit),('repeat',src),('unmarked',blank)]:
                            row[label+str(n)]=int(mask[order[:n,idx]].sum()) if method!='lacosmic' else ''
                    rows.append(row)
            print(key,j,len(x),'labelled',hit.sum(),'repeated',src.sum(),flush=True)
    return stars,rows
if __name__=='__main__':
    folder=dest/'one_metre'
    folder.mkdir(exist_ok=True)
    tables=[[],[]]
    for name,info in new_fields().items():
        if not (dest/info.filename.split('/')[-1]).exists():continue
        paths=[folder/(name+suffix+'.csv') for suffix in ['_stars','_scores']]
        if not paths[1].exists():
            for path,rows in zip(paths,process(name,info)):
                if rows:
                    with path.open('w',newline='') as f:
                        w=csv.DictWriter(f,fieldnames=rows[0])
                        w.writeheader()
                        w.writerows(rows)
        for path,t in zip(paths,tables):
            if path.exists():
                with path.open() as f:t.extend(csv.DictReader(f))
    assert len(tables[1])==4*2*3*8,'not all four sequences available'
    if tables[0]:save('new_camera_stars',tables[0])
    save('new_camera',tables[1])
