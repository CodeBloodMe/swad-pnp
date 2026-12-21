"""Sharpness family for four deletions. The same data are used for budgets 3 and 4."""
from optical_paired import D, np, count, save
from optical_redundancy import ceilings
idx={tuple(p):i for i,p in enumerate(D)}
t=2.**(-np.arange(3,11))
delta=t**3
m=np.cosh(t[:,None]*D[:,0]+D[:,1])
lo=m-delta[:,None]
hi=m+delta[:,None]
lo[:,[idx[x,-2] for x in (-1,0,1)]]=0.
rows=[]
for k in (3,4):
    a=np.ones(len(t))
    b=ceilings(lo,hi)[0]
    assert (count(lo,hi,a)<=k).all()
    for _ in range(45):
        z=(a+b)/2
        fail=count(lo,hi,z)>k
        a,b=np.where(fail,a,z),np.where(fail,z,b)
    for j,v in enumerate(b-1):
        rows.append(dict(k=k,t=t[j],delta=delta[j],excess=v,linear=v/delta[j],two_thirds=v/t[j]**2))
    slope=np.polyfit(np.log(delta[-5:]),np.log(b[-5:]-1),1)[0]
    print(k,slope,rows[-1])
    assert abs(slope-(1 if k==3 else 2/3))<.02
save("sharp_four",rows)
