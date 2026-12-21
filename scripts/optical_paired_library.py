"""Stronger sufficient PSD calibration for paired inequalities on the WFC3 grid."""
from optical_paired import np,D,R2,out,count,save,json
from optical_library import load_grid,required

a=load_grid()
v=np.array([a[i,50+y+4*D[:,0],50+x+4*D[:,1]]/a[i,50+y,50+x] for i in range(len(a))
            for y in range(-2,2) for x in range(-2,2)])
train=np.arange(len(v))//16%2==0
_,lower=required(v)
rho=lower[train].max()+1e-9
def check(r):
    z=v*np.exp(np.broadcast_to(r,(len(v),))[:,None]*R2)
    return count(z,z,1.,True)>0
before=check(rho)
lo=lower.copy()
hi=lo+1.
assert not check(hi).any()
for _ in range(35):
    m=(lo+hi)/2
    failed=check(m)
    lo=np.where(failed,m,lo)
    hi=np.where(failed,hi,m)
new=hi[train].max()+1e-9
after=check(new)
assert not after[train].any()
report=dict(precision=new,width=(2*new)**-.5)
for name,mask in [('train',train),('test',~train)]:
    report[name]=dict(n=int(mask.sum()),before=int(sum(before&mask)),after=int(sum(after&mask)))
save('paired_library',[dict(position=i//16,dy4=i//4%4-2,dx4=i%4-2,precision=h) for i,h in enumerate(hi)])
print(report)
(out/'optical_paired_library.json').write_text(json.dumps(report,indent=2))
