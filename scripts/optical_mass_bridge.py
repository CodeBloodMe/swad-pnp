"""Matched geometries with point, integrated and measured kernels. No simulated scene is counted as a camera frame."""
from optical_mass import np,D,R2,load_grid,endpoints,save,product,coeff,AXES,axial,count
from scipy.special import ndtr
from itertools import combinations

def run():
    a=load_grid()
    s=.66688
    offsets=np.vstack([[0,0],D])
    phases=np.array(list(product(range(-2,2),repeat=2)))
    ids=np.array([(i,j) for i,j in combinations(range(16),2)
                  if sorted(abs(phases[i]-phases[j]))==[1,3]])
    shift=offsets[None,:,:]+phases[:,None,:]/4
    point=np.exp(-np.sum(shift**2,axis=2)/(2*s*s))
    integrated=np.prod(ndtr((shift+.5)/s)-ndtr((shift-.5)/s),axis=2)
    physical=np.stack([np.array([a[j,50+y+4*offsets[:,0],50+x+4*offsets[:,1]]
                    for y,x in phases]) for j in range(1,56,2)])
    out,summary=[],[]
    K=1.25  # largest matched projection is .5/s**2 = 1.1244
    C=coeff(K)[2]
    for tag,A in [('point',point[None]),('integrated',integrated[None]),('measured',physical)]:
        v=A[:,:,1:]/A[:,:,:1]
        mix=v[:,ids].mean(axis=2).reshape(-1,len(D))
        for width in ([s,.64] if tag=='point' else [s]):
            scale=np.exp(R2/(2*width**2))
            h=mix*scale
            val=endpoints(h,h,K)
            failures=count(h,h,val['upper']-1e-6)
            assert np.all((failures>3)==(val['upper']-val['paired']>1e-6))
            # A necessary lower bound for fitting both axes of a normalized two-source reference.
            gap=np.max([abs(axial(h[:,ix],K)-1)/C for ix in AXES],axis=0)
            for i in range(len(h)):
                pair=ids[i%len(ids)]
                out.append(dict(kind=tag,width=width,position=2*(i//len(ids))+1 if tag=='measured' else -1,
                        phase1=pair[0],phase2=pair[1],failed=failures[i],min_error=gap[i],
                        **{k:v[i] for k,v in val.items()}))
            rec=dict(kind=tag,width=width,n=len(h),zero=(failures==0).sum(),
                     some=((failures>=1)&(failures<=3)).sum(),many=(failures>=4).sum(),
                     min_error=np.median(gap),**{k:np.median(v-1) for k,v in val.items()})
            print(rec,flush=True)
            summary.append(rec)
            if tag=='point' and width==s:
                assert max(abs(val['paired']-1))<2e-7
                assert max(abs(val['axial']-1))<1e-11
    save('mass_bridge',out)
    save('mass_bridge_summary',summary)

if __name__=='__main__':
    run()
