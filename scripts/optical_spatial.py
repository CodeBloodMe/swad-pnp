"""Stress-test the spatial-node split with a phase and focus conditional box."""
from optical_caps import np,P,rows,write,load,Model,limits,controls,geometric,json
from optical_response_minimax import COORD
from itertools import product

def cube(band,eras=('SM3','SM4')):
    A=np.concatenate([load(e,band) for e in eras])
    z=np.stack([A[:,:,50+y+4*COORD[:,0],50+x+4*COORD[:,1]] for y,x in product(range(-6,7),repeat=2)],2).astype(float)
    assert z.min()>0
    return z[:,:,:,1:]/z[:,:,:,:1]

def missed(a):
    odd=a[:,1::2].reshape(-1,8)
    w=np.array([[float(r['x'+str(i)]) for i in range(8)] for r in rows(P.parent/'optical_lp_profiles_wide.csv') if r['rule']=='dual'])
    u=np.hstack([(z@w.T).min(1) for z in np.array_split(odd,300)])
    idx=np.flatnonzero(u<1-1e-9)
    assert len(idx)==200
    return odd,idx

def study():
    a=cube('F606W')
    v,ix=missed(a)
    even=a[:,::2]
    floor=even.min(1)
    model=Model(floor.reshape(-1,8))
    outs=[]
    for j in ix:
        upper,p=model.upper(v[j])
        f,position,shift=np.unravel_index(j,(len(a),45,169))
        outs.append(dict(id=j,plane=f,node=position*2+1,shift=shift,box=upper,lower=sum(p['masses'])))
    print('worst',min(t['lower'] for t in outs),'miss',sum(t['box']<1 for t in outs))
    write('box_misses',outs)
    for band in ['F606W','F435W','F814W']:
        a=cube(band)
        lo=a[:,::2].min(1)
        raw=a[:,1::2]
        print(band, 'point domination',np.sum((raw>=lo[:,None]).all(3)),raw.size//8)
if __name__=='__main__':study()
