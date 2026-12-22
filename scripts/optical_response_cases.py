"""Representative science cases from the two disagreement groups, sorted by center lower limit."""
from optical_response_lp import load,library,np,save,out,csv,Path
from optical_response_minimax import I,W,R2
import json

def run():
    v,t=library(np.concatenate([load(e) for e in ['SM3','SM4']]),range(-6,7))
    v=np.vstack([v,t])
    w=W[W[:,R2>2].sum(1)==0][:,I]
    shift=(-np.log(v)@w.T).max(0)+1e-10
    with (out/'optical_full_proof_wide.csv').open() as f:proofs=list(csv.DictReader(f))
    filters=np.array([[float(r['x'+str(j)]) for j in range(8)] for r in proofs if r['rule']=='dual'])
    templates=np.array([[float(r['x'+str(j)]) for j in range(8)] for r in proofs if r['rule']!='dual'])
    cases=[[],[]]
    for path in sorted(Path('data/acs/site_transfer').glob('*.npy')):
        a=np.load(path,allow_pickle=False)
        a=a[a[:,3]>0]
        z=a[:,4:]
        err=5*np.sqrt(abs(z)+25)
        q=np.maximum(z[:,0]-err[:,0],0)
        h=np.maximum(1,z[:,1:]+err[:,1:])[:,I]
        lp=(h@filters.T).min(1)
        g=np.exp((np.log(h)@w.T+shift).min(1))
        fixed=np.exp(((np.log(h)+R2[I]/(2*.66688**2))@w.T).min(1))
        for j,mask in enumerate([(q>lp)&(q<=g),(q<=lp)&(q>fixed)]):
            for i in np.flatnonzero(mask):
                cases[j].append(dict(frame=path.stem,tile=int(a[i,0]),row=int(a[i,1]),col=int(a[i,2]),
                              q=q[i],cap=(h[i]/q[i]).tolist(),geometric=g[i]/q[i],fixed=fixed[i]/q[i]))
    assert [len(c) for c in cases]==[901,864]
    selected=[]
    for j,c in enumerate(cases):
        r=sorted(c,key=lambda z:z['q'])[len(c)//2]
        h=np.array(r['cap'])
        if j==0:
            jx=(filters@h).argmin()
            r['filter']=filters[jx].tolist()
            r['certificate']=float(filters[jx]@h)
            assert min(v@filters[jx])>=1 and r['certificate']<1
        else:
            scores=(templates/h).max(1)
            jx=scores.argmin()
            r['template']=templates[jx].tolist()
            r['certificate']=float(scores[jx])
            assert scores[jx]<=1
        print(r)
        selected.append(r)
    (out/'optical_full_examples.json').write_text(json.dumps(selected,indent=2)+'\n')
if __name__=='__main__':run()
