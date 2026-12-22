"""Deterministic ACS/WFC transfer. Read only numeric 256x256 stamps using inert pickle records."""
from optical_paired import np, D, R2, count, out, save
from optical_redundancy import ceilings
import tarfile, bz2, pickle, io, hashlib, json
from pathlib import Path
from scipy.ndimage import maximum_filter,minimum_filter

SELECTION = slice(0,210,21)

class Chunks(io.RawIOBase):
    def __init__(self):
        self.entries=iter(json.loads((out/'optical_acs_manifest.json').read_text()))
        self.stream=io.BytesIO()
    def readable(self):
        return True
    def readinto(self,b):
        if n:=self.stream.readinto(b):return n
        row=next(self.entries,None)
        if row is None:return 0
        data=(Path('data/acs')/row['chunk']).read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256']
        self.stream=io.BytesIO(data)
        return self.stream.readinto(b)

class Dtype:
    def __init__(self,name,*_):
        self.name=name
    def __setstate__(self,state):
        self.order=state[1]
class Record:
    def __init__(self,*args):
        pass
    def __setstate__(self,state):
        _,shape,dt,fortran,buf=state
        assert dt.name in ('b1','f8','f4','u1','i8','i4','i2','u2','u4','u8'),dt.name
        if isinstance(buf,Sample):
            assert not fortran and shape==(210,256,256)
            self.shape=shape
            self.val=np.frombuffer(buf.data,dtype=dt.order+dt.name).reshape(len(range(210)[SELECTION]),256,256)
            return
        z=np.frombuffer(buf,dtype=dt.order+dt.name).reshape(shape,order='F' if fortran else 'C')
        self.val=z[SELECTION].copy() if z.ndim==3 else z.copy()
        self.shape=shape
def inert(*args):
    return None
class Sample:
    def __init__(self,data):
        self.data=data

# Protocol 3 memoizes all byte strings. Select stamps while consuming
# each C-order cube instead of retaining 7 GB of byte strings.
class NumericReader(pickle._Unpickler):
    dispatch=pickle._Unpickler.dispatch.copy()
    def cube(self):
        n=int.from_bytes(self.read(4),'little')
        if n!=210*256*256*8:
            assert n<1024**2,n
            self.append(self.read(n))
            return
        block=n//210
        selection=[]
        for i in range(210):
            b=self.read(block)
            assert len(b)==block
            if i in range(210)[SELECTION]:selection.append(b)
        self.append(Sample(b''.join(selection)))
        print('.',end='',flush=True)
    dispatch[pickle.BINBYTES[0]]=cube
    def find_class(self,module,name):
        allow={('numpy.core.multiarray','_reconstruct'):Record,('numpy','ndarray'):Record,
               ('numpy','dtype'):Dtype,('numpy.core.multiarray','scalar'):inert}
        return allow[module,name]

def load():
    with bz2.BZ2File(io.BufferedReader(Chunks(),2**20)) as f:
        m=tarfile.TarInfo.frombuf(f.read(512),'utf8','strict')
        assert m.name=='ACS-WFC-F606W-test.pkl' and m.size==7046435062
        data=NumericReader(f).load()
        assert f.tell()==512+m.size
        print(' loaded',flush=True)
    for key,r in data.items():
        print(key,r['type'],len(r['single']),r['single'][0].shape,flush=True)
        for j,(x,y,b) in enumerate(zip(r['single'],r['crmask'],r['badmask'],strict=True)):
            assert x.shape==y.shape==b.shape==(210,256,256)
            assert np.isin(y.val,[0,1]).all() and np.isin(b.val,[0,1]).all()
            yield key,r['type'],j,x.val,y.val>0,b.val>0

def evaluate(key,kind,j,images,cr,bad):
    records=[]
    for im,label,exclude in zip(images,cr,bad):
        sky=np.nanmedian(im)
        ok=np.isfinite(im)&~exclude&(im<70000.)
        peaks=(im==maximum_filter(im,3))&(im>sky+5*np.sqrt(abs(sky)+25))
        y,x=np.where(peaks&minimum_filter(ok,5,mode='constant',cval=0))
        z=np.column_stack([im[y,x]]+[im[y+dy,x+dx] for dy,dx in D])
        records.append(np.column_stack([label[y,x],z]))
    data=np.vstack(records)
    isCR=data[:,0]>0
    z=data[:,1:]
    noise=5*np.sqrt(abs(z)+25.)
    lower=np.maximum(0.,z-noise)
    q=lower[:,0]
    cap=np.maximum(1.,z[:,1:]+noise[:,1:])
    for s in [.5,.66688,.8]:
        scale=np.exp(R2/(2*s*s))
        results=[]
        for i in range(0,len(q),2048):
            sl=slice(i,i+2048)
            h=cap[sl]*scale
            l=lower[sl,1:]*scale
            base=ceilings(l,h)[0]
            results.append(np.column_stack([q[sl]>base,count(l,h,0.),count(l,h,q[sl])]))
        a,b,c=np.vstack(results).T
        upper=a>0
        methods={'upper':(upper,b<0),'axial':(q>cap[:,R2==1].mean(1),b<0),
                 'median':(q>np.median(cap,axis=1),b<0)}
        for k in (3,4,5):
            methods['B'+str(k)]=((upper|(c>k))&(b<=k),b>k)
        for name,(flags,skip) in methods.items():
            row=dict(field=key,kind=kind,exposure=j,stamps=len(images),width=s,method=name)
            for cl,mask in [('cr',isCR),('other',~isCR)]:
                row[cl]=int(mask.sum())
                for m,v in [('flags',flags),('skip',skip),('gain',flags&~upper),('loss',~flags&upper)]:
                    row[cl+'_'+m]=int((v&mask).sum())
                assert not (skip&flags).any()
            yield row

if __name__=='__main__':
    rows=[]
    for sample in load():
        rows.extend(evaluate(*sample))
        print(sample[0],sample[2],rows[-1],flush=True)
    assert len(rows)==16*18,len(rows)
    save('acs',rows)
    summary=[]
    for width in [.5,.66688,.8]:
        for name in ['upper','B3','B4','B5','axial','median']:
            g=[r for r in rows if r['width']==width and r['method']==name]
            stats={col:sum(r[col] for r in g) for col in list(g[0])[6:]}
            summary.append(dict(width=width,method=name,**stats))
            if width==.66688:print(summary[-1])
    save('acs_totals',summary)
