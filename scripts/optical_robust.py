"""Finite-direction protection using optical symmetry and spatial uncertainty."""
from optical_bank_study import *
def rays():
    return np.unique([p['w'] for p in json.loads((P/'direction_train.json').read_text())],axis=0)
def floors(a):
    # Independent spatial extrema per pixel at common focus and phase.
    return a.min(axis=1).reshape(-1,8)
def dihedral(v):
    g=np.arange(9).reshape(3,3)
    idx=np.array([np.delete(x.ravel(),4) for k in range(4) for x in (np.rot90(g,k),np.rot90(g.T,k))])
    idx-=idx>4
    return v[:,idx].reshape(-1,8)
def test():
    w=rays()
    out=[]
    for band in ['F606W','F435W','F814W']:
        a=cube(band)
        odd=a[:,1::2].reshape(-1,8)
        even=a[:,::2]
        box=floors(even)
        base=norm(even.reshape(-1,8),w)
        m=norm(box,w)
        sym=norm(dihedral(box),w)
        u=np.vstack([z@w.T for z in np.array_split(odd,160)])
        for kind,scale in [('raw',base),('box',m),('symmetric',sym),('double',2*sym-base)]:
            if (scale<=0).any():
                print('nonpositive',kind);continue
            bound=(u/scale).min(axis=1)
            out.append(dict(filter=band,kind=kind,min=float(bound.min()),miss=int(sum(bound<1-1e-9)),n=len(odd),median_guard=np.median(base/scale)))
            print(out[-1],flush=True)
        del u
        write('robust_transfer',out)
if __name__=='__main__':test()
