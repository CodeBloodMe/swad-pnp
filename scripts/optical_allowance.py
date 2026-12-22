"""Certify the critical allowance at every budget on stored ACS profiles.

Screen inactive constraints by integer arithmetic. Reconstruct ALL tied
maximizers and certify uniqueness per active support with exact elimination.
"""
from optical_response_exact import Q, np, json, load, integers, out, solve, save
from math import sqrt, lcm

def tight(Z,w,r):
    den=lcm(r.denominator,*(x.denominator for x in w))
    # All products below are Python integers, not int64.
    u=[int(t*den) for t in w]
    num=int(r*den)
    assert min(w)>=0
    left,right=[],[]
    for j,row in enumerate(Z.tolist()):
        c=row[0]
        y=sum(a*b for a,b in zip(u,row[1:]))
        assert c*den<=y<=c*num
        if y==c*num:left.append(j)
        if y==c*den:right.append(j)
    return left,right

def characterize(Z,b):
    w=list(map(Q,b['filter']))
    r=Q(b['value'])
    p,q=tight(Z,w,r)
    ids=p+q
    active=[i for i,u in enumerate(w) if u>0]
    print('tight rows',len(p),len(q),'active sites',len(active),flush=True)
    def row(i):
        return [Q(int(Z[j,i+1]),int(Z[j,0]))*(1 if a<len(p) else -1) for a,j in enumerate(ids)]
    A=[[Q(1)]*len(p)+[Q(0)]*len(q)+[Q(1)]]
    A.extend(row(i)+[Q(0)] for i in active)
    z=solve(A)
    assert min(z)>=0 and sum(z[len(p):])==r
    ratio=[]
    for i in range(8):
        terms=[a*t for a,t in zip(row(i),z)]
        ratio.append(sum(terms[:len(p)])/-sum(terms[len(p):]))
    # ratio here is a_i / M_k, since the second mixture carries mass M_k.
    assert all(ratio[i]>=1 for i in range(8) if i not in b['g'])
    assert sorted(ratio)[len(b['g'])]==1
    return dict(g=b['g'],unit=p,bright=q,active=active,masses=list(map(str,z)),relative=list(map(str,ratio)))
def run():
    data=json.loads((out/'optical_response_rational.json').read_text())
    A=np.concatenate([load('SM3'),load('SM4')])
    records,detail=[],[]
    for label,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        Z=integers(A,off)
        for t in data:
            if t['model']!=label or t['kind']!='universal': continue
            k=t['k']
            r=max(Q(x['value']) for x in t['filters'])
            winners=[b for b in t['filters'] if Q(b['value'])==r]
            shapes=[characterize(Z,b) for b in winners]
            detail.append(dict(model=label,k=k,M=str(r),maximizers=shapes))
            for ell in range(k,9):
                t2=min(max([Q(1)]+sorted(map(Q,s['relative']))[:8-ell]) for s in shapes)
                assert t2>=1 and (k+ell<7 or t2==1)
                records.append(dict(model=label,k=k,ell=ell,winners=len(shapes),gamma2=str(t2),
                                    gamma=sqrt(t2),M=float(r)))
                if k==ell:print(label,k,sqrt(t2),flush=True)
    save('critical',records)
    (out/'optical_active_faces.json').write_text(json.dumps(detail,indent=1)+'\n')

if __name__=='__main__':run()
