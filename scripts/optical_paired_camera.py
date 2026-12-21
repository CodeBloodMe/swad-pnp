"""Exploratory three-pair check on the same LCO candidates at the primary width."""
from optical_paired import np,R2,count,D,save
from optical_new_camera import dest,new_fields,threshold,minimum_filter,maximum_filter,fits,csv,hashlib,rules

def main():
    rows=[]
    for name,info in new_fields().items():
        path=dest/info.filename.split('/')[-1]
        with (dest/'one_metre'/(name+'_scores.csv')).open() as f:
            refs=[r for r in csv.DictReader(f) if r['method']=='three' and r['scale']=='0.8']
        assert len(refs)==2 and hashlib.sha256(path.read_bytes()).hexdigest()==refs[0]['sha256']
        with fits.open(path) as hd:
            a=[np.array(hd[j].data,dtype='f',order='C') for j in (1,2,3)]
            for ref in refs:
                j=int(ref['plane'])
                im=a[j]
                h=hd[j+1].header
                assert h['ORIGNAME']==ref['frame']
                cap=min(h['MAXLIN'],h['SATURATE'])
                y,x=np.where((im==maximum_filter(im,3))&(im>threshold(im,h))&minimum_filter(np.isfinite(im),5,mode='constant',cval=0))
                assert len(y)==int(ref['peaks'])
                raw=np.column_stack([im[y,x]]+[im[y+dy,x+dx] for dy,dx in D]).astype(float)
                z=np.minimum(raw,cap)
                e=5*np.sqrt(abs(z)+h['RDNOISE']**2)
                lo=np.maximum(z-e,0)
                hi=np.where(raw>=cap,np.inf,np.maximum(z+e,1))
                s=.8*float(ref['width'])
                old=rules(lo[:,1:],hi[:,1:],s)
                scale=np.exp(R2/(2*s*s))
                l,u=lo[:,1:]*scale,hi[:,1:]*scale
                skip=count(l,u,0.)>3
                q=lo[:,0]
                flag=((count(l,u,q)>3)|(q>old[:,0]))&~skip
                repeat=np.logical_and.reduce([maximum_filter(a[i],3)[y,x]>threshold(a[i],hd[i+1].header) for i in range(3) if i!=j])
                ignore=hd[9+j].data[y,x]
                cr=hd[6+j].data[y,x]>0
                subsets=dict(cr=cr&(ignore==0),other=~cr&(ignore==0),repeat=repeat&((ignore&4)>0))
                for label,mask in subsets.items():
                    prev=q>old[:,3]
                    assert (mask&prev).sum()==int(ref[label+'_flags'])
                    rows.append(dict(site=name,plane=j,label=label,n=mask.sum(),fragment=(mask&prev).sum(),paired=(mask&flag).sum(),
                                     gained=(mask&flag&~prev).sum(),lost=(mask&~flag&prev).sum(),skips=(mask&skip).sum()))
                print(name,j,rows[-3],flush=True)
    save('paired_camera',rows)
if __name__=='__main__':main()
