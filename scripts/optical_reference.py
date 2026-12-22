"""Cross-exposure reference. Only short-image measurements enter target selection.
A star's long-exposure patch is not used to fit its prediction.
"""
from optical_field_fetch import P, rows, write, image, np, sys, hashlib, root
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from optical_response_minimax import COORD

def patches(a,y,x,off):
    return a[y[:,None]+off[:,0],x[:,None]+off[:,1]]

def ring(outer,inner):
    xy=np.mgrid[-outer:outer+1,-outer:outer+1].reshape(2,-1).T
    return xy[np.max(abs(xy),axis=1)>=inner]

def stars(a,b):
    short,m=image(a)
    long,n=image(b)
    assert short.shape==long.shape and a['start']==b['start']
    assert a['dx']==b['dx'] and a['dy']==b['dy']
    sky=np.median(short)
    rn=float(b['readnoise'])
    threshold=max(250,15*np.sqrt(abs(sky)+rn**2))
    y,x=np.where((maximum_filter(short,11)==short)&(short>sky+threshold))
    total=len(y)
    ok=(y>=10)&(y<len(short)-10)&(x>=10)&(x<short.shape[1]-10)
    x,y=x[ok],y[ok]
    s=patches(short,y,x,COORD)
    bg=np.median(patches(short,y,x,ring(7,5)),axis=1)
    scale=float(b['seconds'])/float(a['seconds'])
    z=s-bg[:,None]
    ok=(patches(m,y,x,ring(2,0))==0).all(1)&(z[:,0]>threshold)
    # Reject isolated single-site spikes, sharp trails and diffuse plateaus.
    compact=z[:,1:].sum(1)/np.maximum(z[:,0],1)
    ok&=(compact>1.25)&(compact<5.8)&(z[:,1:].max(1)>.21*z[:,0])
    ok&=((z[:,1:]>.07*z[:,:1]).sum(1)>=4)
    y,x,z,bg=y[ok],x[ok],z[ok],bg[ok]
    c=patches(long,y,x,COORD)
    dq=patches(n,y,x,COORD)
    lb=np.median(patches(long,y,x,ring(9,6)),axis=1)
    sat=((dq[:,0]&256)>0)
    clean=((dq[:,0]&~np.uint16(256))==0)&np.isfinite(c[:,0])
    # Separate by spatial blocks, with a buffer between calibration and target cores.
    ref=(x%96<39)
    test=(x%96>=50)&(x%96<85)&clean
    train=ref&clean&~sat&(c[:,0]>lb)&(c[:,0]<60000)&(dq==0).all(1)
    # The short-image gradient predicts the small exposure-specific phase shift.
    g=z[:,1:]/z[:,0,None]
    features=np.column_stack([np.ones(len(x)),g@COORD[1:,0],g@COORD[1:,1]])
    shifts=np.log(np.maximum(c[:,0]-lb,1)/(scale*z[:,0]))
    usable_reference=train.sum()>=15
    beta=np.full(3,np.nan)
    if usable_reference:
        fit=least_squares(lambda t: (features[train]@t-shifts[train]),np.zeros(3),loss='soft_l1',f_scale=.04)
        assert fit.success
        beta=fit.x
    base=scale*z[:,0]+lb
    pred=scale*z[:,0]*np.exp(features@beta)+lb
    assert not usable_reference or (pred[test]>0).all()
    # Independent of the central value: quality flags and saturation determine strata.
    good=(dq[:,1:]==0)&np.isfinite(c[:,1:])
    good[sat] &= (COORD[1:,1]!=0)
    records=[]
    for i in np.flatnonzero(test):
        t=dict(visit=a['visit'],field=a['field'],band=a['band'],x=int(x[i]),y=int(y[i])+int(a['start']),
              short=a['frame'],long=b['frame'],saturated=int(sat[i]),raw_short=z[i,0]+bg[i],sky_short=bg[i],
              sky_long=lb[i],read=rn,observed=c[i,0],dq=int(dq[i,0]),base=base[i],prediction=pred[i],
              compact=compact[i],valid=int(good[i].sum()))
        t.update({f'v{j}':u for j,u in enumerate(c[i,1:])})
        t.update({f'dq{j}':u for j,u in enumerate(dq[i,1:])})
        records.append(t)
    stats=dict(field=a['field'],visit=a['visit'],candidates=total,shape_ok=len(x),training=train.sum(),
               evaluation=test.sum(),saturated=(test&sat).sum(),no_cap=(test&~good.any(1)).sum(),
               bias=beta[0],slope_y=beta[1],slope_x=beta[2],threshold=threshold)
    print(stats,flush=True)
    return records,stats

def run(label):
    for row in rows(P/f'{label}_hashes.csv'):
        assert hashlib.sha256((root/(row['frame']+'_'+row['part']+'.bin')).read_bytes()).hexdigest()==row['sha256']
    pairs=rows(P/f'{label}_frames.csv')
    records,stats=[],[]
    for a,b in zip(pairs[::2],pairs[1::2],strict=True):
        assert a['role']=='short' and b['role']=='long' and a['visit']==b['visit']
        data,t=stars(a,b)
        records+=data
        stats.append(t)
    write(label+'_stars',records)
    write(label+'_selection',stats)
    ratios=np.array([[float(t['observed'])/float(t[s]) for s in ['base','prediction']] for t in records if not t['saturated']])
    print('unsaturated',np.nanpercentile(ratios,[1,5,50,95,99],axis=0))
if __name__=='__main__':
    run(sys.argv[1])
