"""Audit every remaining saturated site in the same interior, with no star-fit filter."""
from optical_ccd import *
from optical_camera import distance

config=json.loads((OUT/'optical_ccd.json').read_text())
b=median([P/p for p in config['bias']])
dark=[P/p for p in config['dark']]
a=median(dark[::2])-b
d=median(dark[1::2])-b
audit=[]
for row in config['results']:
    if row['group']!='all_hot':continue
    raw=load(P/(row['frame']+'.npy'))
    s=row['sigma_quantiles'][0]
    points=np.argwhere(raw[16:-16,16:-16]==65535)+16
    print(row['frame'],len(points),flush=True)
    for y,x in points:
        if min(a[y,x],d[y,x])>240:continue
        sl=np.s_[y-2:y+3,x-2:x+3]
        obs=(raw[sl]-b[sl]).ravel()
        sat=raw[sl].ravel()==65535
        e=5*np.sqrt(15**2+np.maximum(obs,0)/1.5)+.5
        u=np.delete(np.where(sat,np.inf,np.maximum(1,obs+e)),12)
        bound=upper(u,s)[0][0]
        v=obs/obs[12]
        eps=e.max()/obs[12]
        n=distance(v,s,s,True,sat)
        f=distance(v,s,s,False,sat)
        audit.append(dict(frame=row['frame'],y=y,x=x,dark1=a[y,x],dark2=d[y,x],
            neighbors=int(sat.sum()-1),lower=obs[12]-e[12],upper=bound,
            envelope=int(obs[12]-e[12]>bound),abstain=int(n>eps),lp=int(n<=eps and f>eps+1e-7)))
if audit:save('optical_ccd_white',audit)
print(len(audit),'unconfirmed saturated sites')
